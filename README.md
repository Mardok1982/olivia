# Olivia Fan Game

Gioco per Android dedicato a Olivia Rodrigo, in stile collage illustrato: colori piatti, contorni neri, grana di carta, nuvole e petali.

## I tre giochi
- **Quiz a tempo**: ogni sessione ha 4 domande con 4 risposte (una sola giusta) e 15 secondi per rispondere. Con almeno 3 risposte esatte si vince e parte un **mini video di 10 secondi**: adesivi collage che entrano a tempo di musica, vinile che gira e il titolo di una sua canzone, con un pulsante per ascoltarla su Spotify. La banca domande ha 44 domande (11 sessioni), poi si rimescolano.
- **Colora le parti**: trascina uno dei 4 secchielli (rosa, azzurro, marrone, pesca) sul pezzo dell'illustrazione da colorare. Se il colore è giusto il pezzo si riempie, altrimenti l'immagine trema. 12 pezzi in tutto.
- **Collage**: trascina verso l'alto gli adesivi dal vassoio (fiori, scarpe, stivali, occhiali a cuore, fiocco, chitarra, vinile…) e posali sulla figura. Due dita per ruotare e ingrandire, trascina nel cestino per togliere, "Salva" per metterlo in galleria (Android 10+).

## Scaricare l'APK
Ogni push su `main` compila l'app e la pubblica qui:
https://github.com/Mardok1982/olivia-game/releases/download/ultima/OliviaFanGame.apk

## Grafica e suoni
Tutto è generato dagli script in `art/` (Python): `figure.py` (illustrazione e zone colorabili), `stickers.py` (adesivi), `backgrounds.py` (sfondi e icona), `jingle.py` (jingle originale di 10 secondi). L'illustrazione è un personaggio originale nello stile dell'immagine di riferimento, non un ritratto della cantante. Nessun brano o testo di Olivia Rodrigo è incluso: il video di vittoria mostra solo il titolo della canzone e rimanda a Spotify.

Font: DM Serif Display e Poppins (SIL Open Font License, vedi `app/src/main/assets/fonts/OFL.txt`).

Gioco fatto da un fan, non ufficiale e non affiliato all'artista o alla sua etichetta.
