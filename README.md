# Olivia Fan Game

Gioco per Android dedicato a Olivia Rodrigo, in stile collage illustrato: colori piatti, contorni neri, grana di carta, nuvole e petali.

## I tre giochi
- **Quiz a tempo**: ogni sessione ha 4 domande con 4 risposte (una sola giusta) e 15 secondi per rispondere. Con almeno 3 risposte esatte si vince e parte un **mini video di 10 secondi**: adesivi collage che entrano a tempo di musica, vinile che gira e il titolo di una sua canzone, con un pulsante per ascoltarla su Spotify. La banca domande ha 44 domande (11 sessioni), poi si rimescolano.
- **Colora le parti**: il disegno parte tutto in bianco e nero, diviso in 15 pezzi grandi (cielo, capelli e pantaloni in due parti, pelle in tre, labbra, luna, top, nuvole, cuore). Trascina uno dei 7 secchielli sul pezzo: se il colore è giusto il pezzo si riempie con i colori originali, altrimenti l'immagine trema.
- **Collage**: la scena parte con il cielo vuoto e la ragazza; dal vassoio si trascinano luna, nuvole (dietro la ragazza), occhiali e braccialetto (davanti). Ogni oggetto si usa una volta; finiti gli oggetti si scrive il proprio nome (in alto, font Yellowtail) e si scarica l'immagine in galleria.

## Scaricare l'APK
Ogni push su `main` compila l'app e la pubblica qui:
https://github.com/Mardok1982/olivia/releases/download/ultima/OliviaFanGame.apk

## Grafica e suoni
L'illustrazione (`art/src/illustrazione.png`) è stata fornita dal proprietario del repository. `art/prep.py` la divide in pezzi da colorare e prepara i livelli del collage (cielo, ragazza ritagliata, luna, nuvole, occhiali e braccialetto). Gli altri script in `art/` generano adesivi (`stickers.py`), sfondi e icona (`backgrounds.py`) e il jingle originale di 10 secondi (`jingle.py`). 

## Canzoni del video di vittoria
Metti i file audio (10 secondi) in `app/src/main/assets/canzoni/`, con i nomi indicati in `LEGGIMI.txt` di quella cartella (es. `drivers_license.mid`). Estensioni accettate: .mid .midi .mp3 .ogg .m4a .wav. Senza file il video usa il jingle del gioco.

Font: Anton (titoli) e Oswald (testi), SIL Open Font License; Yellowtail (nome nel collage, `fonts/firma.ttf`), Apache License 2.0. Licenze in `app/src/main/assets/fonts/`.

Gioco fatto da un fan, non ufficiale e non affiliato all'artista o alla sua etichetta.
