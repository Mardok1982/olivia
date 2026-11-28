# Olivia Fan Game

Gioco per Android dedicato a Olivia Rodrigo, in stile collage illustrato: colori piatti, contorni neri, grana di carta, nuvole e petali.

## I tre giochi
- **Quiz a tempo**: ogni sessione ha 4 domande con 4 risposte (una sola giusta) e 15 secondi per rispondere. Con almeno 3 risposte esatte si vince e parte un **mini video di 10 secondi**: adesivi collage che entrano a tempo di musica, vinile che gira e il titolo di una sua canzone, con un pulsante per ascoltarla su Spotify. La banca domande ha 44 domande (11 sessioni), poi si rimescolano.
- **Colora le parti**: si sceglie una delle 5 illustrazioni; il disegno parte in bianco e nero, diviso in 10-15 pezzi grandi. Si trascina il secchiello del colore giusto su ogni pezzo (i colori dei secchielli sono presi dall'illustrazione).
- **Collage**: si sceglie una delle 5 illustrazioni (senza nuvole né luna); dal vassoio si trascinano luna, nuvole e cuore (vanno dietro la ragazza), occhiali e corona di fiori (davanti). Finiti gli oggetti si scrive il nome (font Yellowtail) e si scarica l'immagine.

## Scaricare l'APK
Ogni push su `main` compila l'app e la pubblica qui:
https://github.com/Mardok1982/olivia/releases/download/ultima/OliviaFanGame.apk

## Grafica e suoni
Le illustrazioni in `art/src/` (e l'icona `art/src/icona.jpg`) sono fornite dal proprietario del repository. `art/prep.py` (prima immagine) e `art/prep_colora.py` (le altre) preparano i disegni da colorare; `art/prep_collage.py` prepara le scene del collage e gli oggetti comuni. Gli altri script in `art/` generano adesivi (`stickers.py`), sfondi e icona (`backgrounds.py`) e il jingle originale di 10 secondi (`jingle.py`). 

## Canzoni del video di vittoria
Metti i file audio (10 secondi) in `app/src/main/assets/canzoni/`, con i nomi indicati in `LEGGIMI.txt` di quella cartella (es. `drivers_license.mid`). Estensioni accettate: .mid .midi .mp3 .ogg .m4a .wav. Senza file il video usa il jingle del gioco.

Font: Anton (titoli) e Oswald (testi), SIL Open Font License; Yellowtail (nome nel collage, `fonts/firma.ttf`), Apache License 2.0. Licenze in `app/src/main/assets/fonts/`.

Gioco fatto da un fan, non ufficiale e non affiliato all'artista o alla sua etichetta.
