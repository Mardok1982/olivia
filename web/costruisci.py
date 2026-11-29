"""Costruisce la versione web del gioco (web app installabile) in web/_site.

Prende tutto dall'app Android, così c'è una sola copia di immagini, domande e canzoni:
  app/src/main/assets      disegni, collage, miniature, domande, font, canzoni
  app/src/main/res         sfondi e adesivi, suoni dei tasti e del jingle
  art/src/icona.jpg        icona
Le canzoni MIDI vengono suonate con un piccolo sintetizzatore e salvate in MP3 da 10 secondi;
i file audio veri (mp3, m4a, ogg, wav...) vengono solo tagliati a 10 secondi.

Uso:  python3 web/costruisci.py [indirizzo]      (servono numpy, pillow, mido e ffmpeg)
      l'indirizzo è quello dove verrà pubblicata la web app (serve al profilo per iPhone);
      senza, si usa quello di GitHub Pages.
"""
import glob, hashlib, json, os, plistlib, re, shutil, subprocess, sys, uuid, wave
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'web', 'src')
OUT = os.path.join(ROOT, 'web', '_site')
ASSETS = os.path.join(ROOT, 'app', 'src', 'main', 'assets')
RES = os.path.join(ROOT, 'app', 'src', 'main', 'res')
SR = 44100


# ------------------------------------------------------------------ pagina unica
def page():
    html = open(os.path.join(SRC, 'index.html')).read()
    css = open(os.path.join(SRC, 'stile.css')).read()
    html = html.replace('<link rel="stylesheet" href="stile.css">', '<style>\n' + css + '</style>')
    html = re.sub(r'<script src="([a-z]+\.js)"></script>',
                  lambda m: '<script>\n' + open(os.path.join(SRC, m.group(1))).read() + '</script>', html)
    open(os.path.join(OUT, 'index.html'), 'w').write(html)


# ------------------------------------------------------------------ immagini, testi, font
def assets():
    for d in ('colora', 'collage', 'miniature'):
        shutil.copytree(os.path.join(ASSETS, d), os.path.join(OUT, d))
    shutil.copy(os.path.join(ASSETS, 'domande.txt'), OUT)
    os.makedirs(os.path.join(OUT, 'fonts'))
    for f in ('Anton-Regular.ttf', 'Oswald-Medium.ttf', 'Oswald-SemiBold.ttf', 'firma.ttf',
              'OFL-Anton.txt', 'OFL-Oswald.txt', 'LICENSE-Yellowtail.txt'):
        shutil.copy(os.path.join(ASSETS, 'fonts', f), os.path.join(OUT, 'fonts'))
    shutil.copytree(os.path.join(RES, 'drawable-nodpi'), os.path.join(OUT, 'img'))
    # le mappe dei pezzi devono restare valori esatti: niente profili colore nel PNG
    for p in glob.glob(os.path.join(OUT, 'colora', '*', 'label.png')):
        Image.open(p).convert('RGB').save(p)


def icons():
    d = os.path.join(OUT, 'icone'); os.makedirs(d)
    im = Image.open(os.path.join(ROOT, 'art', 'src', 'icona.jpg')).convert('RGB')
    s = min(im.size)
    im = im.crop(((im.width - s) // 2, (im.height - s) // 2, (im.width + s) // 2, (im.height + s) // 2))
    for n in (180, 192, 512):
        im.resize((n, n), Image.LANCZOS).save(os.path.join(d, f'icona-{n}.png'))


def manifest():
    m = {
        'name': 'Olivia · Fan Game', 'short_name': 'Olivia',
        'description': 'Quiz a tempo, colora le parti e collage: gioco fatto da un fan.',
        'lang': 'it', 'start_url': './', 'scope': './', 'display': 'standalone', 'orientation': 'portrait',
        'background_color': '#5BB8DE', 'theme_color': '#5BB8DE',
        'icons': [{'src': f'icone/icona-{n}.png', 'sizes': f'{n}x{n}', 'type': 'image/png', 'purpose': 'any'}
                  for n in (192, 512)]
    }
    json.dump(m, open(os.path.join(OUT, 'manifest.json'), 'w'), ensure_ascii=False, indent=1)


# ------------------------------------------------------------------ profilo per iPhone
def ios_profile(url):
    """olivia.mobileconfig: aperto sull'iPhone mette l'icona del gioco nella schermata Home."""
    icon = open(os.path.join(OUT, 'icone', 'icona-180.png'), 'rb').read()
    ns = uuid.UUID('6f1c9a52-0d3b-4e1a-9f0e-0a5e1d2c3b4a')
    clip = {
        'PayloadType': 'com.apple.webClip.managed', 'PayloadVersion': 1,
        'PayloadIdentifier': 'it.mardok.olivia.webclip', 'PayloadUUID': str(uuid.uuid5(ns, 'clip ' + url)).upper(),
        'PayloadDisplayName': 'Olivia', 'Label': 'Olivia', 'URL': url, 'Icon': icon,
        'IsRemovable': True, 'FullScreen': True, 'Precomposed': True,
    }
    prof = {
        'PayloadType': 'Configuration', 'PayloadVersion': 1,
        'PayloadIdentifier': 'it.mardok.olivia', 'PayloadUUID': str(uuid.uuid5(ns, 'profilo ' + url)).upper(),
        'PayloadDisplayName': 'Olivia · Fan Game',
        'PayloadDescription': "Aggiunge l'icona del gioco Olivia alla schermata Home. Per toglierla basta cancellare l'icona.",
        'PayloadOrganization': 'Olivia Fan Game', 'PayloadRemovalDisallowed': False,
        'PayloadContent': [clip],
    }
    with open(os.path.join(OUT, 'olivia.mobileconfig'), 'wb') as f:
        plistlib.dump(prof, f)


# ------------------------------------------------------------------ audio
rng = np.random.default_rng(7)


def hz(n): return 440.0 * 2 ** ((n - 69) / 12)


def adsr(n, a, d, s, r, dur):
    t = np.arange(n) / SR
    e = np.where(t < a, t / a, np.where(t < a + d, 1 - (1 - s) * (t - a) / d, s))
    return e * (1 - np.clip((t - dur) / r, 0, 1))


def voice(ch, note, vel, dur):
    """Strumenti semplici: canale 0 melodia, 1 basso, 2 accordi, 9 batteria."""
    f = hz(note); v = vel / 127
    if ch == 9:
        n = int(SR * 0.35); t = np.arange(n) / SR
        if note in (35, 36):
            ph = 2 * np.pi * np.cumsum(50 + 90 * np.exp(-t * 30)) / SR
            return np.sin(ph) * np.exp(-t * 9) * v * 0.9
        if note in (38, 40):
            return (rng.normal(0, 1, n) * 0.5 * np.exp(-t * 18) + np.sin(2 * np.pi * 190 * t) * 0.3 * np.exp(-t * 25)) * v * 0.6
        if note == 49:
            n = int(SR * 1.2); t = np.arange(n) / SR
            x = rng.normal(0, 1, n); x = x - np.convolve(x, np.ones(3) / 3, 'same')
            return x * np.exp(-t * 3) * v * 0.35
        x = rng.normal(0, 1, n); x = x - np.convolve(x, np.ones(4) / 4, 'same')
        return x * np.exp(-t * 60) * v * 0.3
    rel = 0.12
    n = int(SR * (dur + rel)); t = np.arange(n) / SR
    if ch == 1:
        w = np.sin(2 * np.pi * f * t) + 0.3 * np.sin(4 * np.pi * f * t)
        return w * adsr(n, 0.005, 0.2, 0.6, rel, dur) * v * 0.55
    if ch == 2:
        w = sum(np.sin(2 * np.pi * f * k * t) / k ** 1.5 for k in (1, 2, 3, 4))
        return w * adsr(n, 0.01, 0.25, 0.35, rel, dur) * v * 0.22
    ph = 2 * np.pi * np.cumsum(f * (1 + 0.004 * np.sin(2 * np.pi * 5.5 * t))) / SR
    w = sum(np.sin(k * ph) / k for k in (1, 2, 3, 4, 5, 6))
    return w * adsr(n, 0.01, 0.1, 0.7, rel, dur) * v * 0.28


def render_midi(path):
    import mido
    buf = np.zeros(int(SR * 11.5)); t = 0.0; on = {}
    for msg in mido.MidiFile(path):
        t += msg.time
        if msg.type == 'note_on' and msg.velocity > 0:
            on[(msg.channel, msg.note)] = (t, msg.velocity)
        elif msg.type in ('note_off', 'note_on') and (msg.channel, msg.note) in on:
            t0, vel = on.pop((msg.channel, msg.note))
            w = voice(msg.channel, msg.note, vel, max(0.05, t - t0)); i = int(t0 * SR)
            if i < len(buf):
                seg = w[:len(buf) - i]; buf[i:i + len(seg)] += seg
    buf = buf[:SR * 10]
    fade = int(SR * 0.4); buf[-fade:] *= np.linspace(1, 0, fade)
    return np.tanh(buf / max(1e-6, np.abs(buf).max()) * 1.2) * 0.85


def ffmpeg(src, dst, *extra):
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', src, *extra, '-c:a', 'libmp3lame', '-b:a', '128k', dst], check=True)


def audio():
    d = os.path.join(OUT, 'audio'); os.makedirs(d)
    songs = {}
    for p in sorted(glob.glob(os.path.join(ASSETS, 'canzoni', '*'))):
        name, ext = os.path.splitext(os.path.basename(p))
        if ext.lower() in ('.txt', '') or name.startswith('.'):
            continue
        if ext.lower() in ('.mid', '.midi'):
            if songs.get(name, '') and songs[name] != 'mid':
                continue  # c'è già un file audio vero con lo stesso nome
            wav = os.path.join('/tmp', name + '.wav')
            with wave.open(wav, 'wb') as w:
                w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
                w.writeframes((render_midi(p) * 32767).astype(np.int16).tobytes())
            ffmpeg(wav, os.path.join(d, name + '.mp3')); songs[name] = 'mid'
        else:
            ffmpeg(p, os.path.join(d, name + '.mp3'), '-t', '10', '-af', 'afade=t=out:st=9.6:d=0.4'); songs[name] = 'audio'
    for f in ('click', 'jingle'):
        ffmpeg(os.path.join(RES, 'raw', f + '.ogg'), os.path.join(d, f + '.mp3'))
    print('canzoni:', len(songs))


# ------------------------------------------------------------------ funzionamento senza internet
def service_worker():
    files = sorted(os.path.relpath(p, OUT) for p in glob.glob(os.path.join(OUT, '**', '*'), recursive=True)
                   if os.path.isfile(p) and not p.endswith('sw.js'))
    h = hashlib.sha1()
    for f in files:
        h.update(f.encode()); h.update(open(os.path.join(OUT, f), 'rb').read())
    version = h.hexdigest()[:10]
    sw = open(os.path.join(SRC, 'sw.js')).read()
    sw = sw.replace('__VERSIONE__', version).replace('__FILE__', json.dumps(['./'] + files, indent=0))
    open(os.path.join(OUT, 'sw.js'), 'w').write(sw)
    print('file in cache:', len(files), 'versione', version)


if __name__ == '__main__':
    shutil.rmtree(OUT, ignore_errors=True); os.makedirs(OUT)
    url = sys.argv[1] if len(sys.argv) > 1 else 'https://mardok1982.github.io/olivia/'
    if not url.endswith('/'):
        url += '/'
    page(); assets(); icons(); manifest(); ios_profile(url); audio(); service_worker()
    open(os.path.join(OUT, '.nojekyll'), 'w').close()
    # per i siti su Apache: il profilo va servito col tipo giusto, se no Safari non lo installa
    open(os.path.join(OUT, '.htaccess'), 'w').write(
        'AddType application/x-apple-aspen-config .mobileconfig\n'
        'AddType application/manifest+json .json\n'
        '<Files "sw.js">\n  Header set Cache-Control "no-cache"\n</Files>\n')
    print('pronto in', OUT)
