# Olivia Fan Game

Gioco per Android dedicato a Olivia Rodrigo, in stile collage illustrato: colori piatti, contorni neri, grana di carta, nuvole e petali.

## I tre giochi
- **Quiz a tempo**: ogni sessione ha 4 domande con 4 risposte (una sola giusta) e 15 secondi per rispondere. Con almeno 3 risposte esatte si vince e parte un **mini video di 10 secondi**: adesivi collage che entrano a tempo di musica, vinile che gira e il titolo di una sua canzone, con un pulsante per ascoltarla su Spotify. La banca domande ha 44 domande (11 sessioni), poi si rimescolano.
- **Colora le parti**: si sceglie una delle 5 illustrazioni; il disegno parte in bianco e nero, diviso in 20-30 zone delimitate dalle linee. Si trascina il secchiello del colore giusto su ogni zona (i colori sono presi dall'illustrazione).
- **Collage**: si sceglie una delle 5 illustrazioni; la scena parte senza i suoi oggetti, che stanno nel vassoio (luna, nuvole, stelline, sole e palma, arcobaleno e sticker della chitarra, lampada, polaroid e vinile, farfalla, milkshake, cassetta e auricolari). Si rimettono dove si vuole; finiti gli oggetti si scrive il nome (font Yellowtail) e si scarica l'immagine.

## Scaricare l'APK
Ogni push su `main` compila l'app e la pubblica qui:
https://github.com/Mardok1982/olivia/releases/download/ultima/OliviaFanGame.apk

## Grafica e suoni
Le illustrazioni in `art/src/` (e l'icona `art/src/icona.jpg`) sono fornite dal proprietario del repository. `art/prep_colora.py` prepara i disegni da colorare; `art/prep_collage.py` prepara le scene del collage ed estrae gli oggetti di ogni scena. Gli altri script in `art/` generano adesivi (`stickers.py`), sfondi e icona (`backgrounds.py`) e il jingle originale di 10 secondi (`jingle.py`). 

## Canzoni del video di vittoria
Metti i file audio (10 secondi) in `app/src/main/assets/canzoni/`, con i nomi indicati in `LEGGIMI.txt` di quella cartella (es. `drivers_license.mid`). Estensioni accettate: .mid .midi .mp3 .ogg .m4a .wav. Senza file il video usa il jingle del gioco.

Font: Anton (titoli) e Oswald (testi), SIL Open Font License; Yellowtail (nome nel collage, `fonts/firma.ttf`), Apache License 2.0. Licenze in `app/src/main/assets/fonts/`.

Gioco fatto da un fan, non ufficiale e non affiliato all'artista o alla sua etichetta.

## Web app (iPhone, Android e computer)

La cartella `web/` contiene la versione browser del gioco. A ogni push su `main` la GitHub Action
"Pubblica web app" la costruisce con `web/costruisci.py`, prendendo immagini, domande e canzoni
direttamente dall'app Android, e la pubblica su GitHub Pages:

    https://mardok1982.github.io/olivia/

Su iPhone: apri l'indirizzo in Safari → Condividi → "Aggiungi alla schermata Home".
Dopo la prima apertura funziona anche senza internet.

Le canzoni in `app/src/main/assets/canzoni/` valgono per tutte e due le versioni: i MIDI vengono
suonati in MP3, i file audio veri (mp3, m4a, ogg, wav) vengono tagliati a 10 secondi.
