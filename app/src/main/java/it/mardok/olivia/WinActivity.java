package it.mardok.olivia;

import android.app.Activity;
import android.content.Intent;
import android.content.res.AssetFileDescriptor;
import android.media.MediaPlayer;
import android.net.Uri;
import android.os.Bundle;
import android.view.Gravity;
import android.widget.FrameLayout;
import android.widget.LinearLayout;

import java.util.ArrayList;
import java.util.List;
import java.util.Random;

/**
 * Vittoria: "video" animato di 10 secondi in stile collage con il titolo di una canzone.
 * Se in assets/canzoni c'è il file della canzone (nome = titolo in minuscolo, spazi e simboli sostituiti
 * da _, estensione .mid .midi .mp3 .ogg .m4a o .wav) suona quello per 10 secondi, altrimenti il jingle.
 */
public class WinActivity extends Activity {

    static final String[] SONGS = {
            "drivers license", "good 4 u", "deja vu", "traitor", "brutal", "happier",
            "vampire", "bad idea right?", "get him back!", "obsessed", "can't catch me now",
            "drop dead", "the cure", "begged", "ballad of a homeschooled girl", "favorite crime"
    };

    private WinVideoView video;
    private MediaPlayer player;
    private LinearLayout buttons;
    private String song;
    private String songFile;
    private final android.os.Handler handler = new android.os.Handler(android.os.Looper.getMainLooper());
    private final Runnable stopMusic = () -> {
        if (player != null && player.isPlaying()) player.pause();
    };

    static final String[] EXT = {".mid", ".midi", ".mp3", ".ogg", ".m4a", ".wav"};

    /** "can't catch me now" -> "cant_catch_me_now" */
    static String slug(String title) {
        String s = title.toLowerCase().replace("'", "").replace("’", "");
        s = s.replaceAll("[^a-z0-9]+", "_");
        return s.replaceAll("^_+|_+$", "");
    }

    /** Sceglie la canzone: tra quelle che hanno un file audio, se ce ne sono. */
    private void pickSong() {
        List<String[]> withFile = new ArrayList<>();
        try {
            String[] files = getAssets().list("canzoni");
            if (files != null) {
                for (String t : SONGS) {
                    for (String f : files) {
                        for (String e : EXT) {
                            if (f.equalsIgnoreCase(slug(t) + e)) withFile.add(new String[]{t, f});
                        }
                    }
                }
            }
        } catch (java.io.IOException ignored) {
        }
        Random r = new Random();
        if (!withFile.isEmpty()) {
            String[] pick = withFile.get(r.nextInt(withFile.size()));
            song = pick[0];
            songFile = "canzoni/" + pick[1];
        } else {
            song = SONGS[r.nextInt(SONGS.length)];
            songFile = null;
        }
    }

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        UI.init(this);
        int score = getIntent().getIntExtra("score", 4);
        int sessionNo = getIntent().getIntExtra("session", 1);
        pickSong();

        FrameLayout root = new FrameLayout(this);
        video = new WinVideoView(this, song, score, sessionNo);
        root.addView(video, new FrameLayout.LayoutParams(-1, -1));

        buttons = new LinearLayout(this);
        buttons.setOrientation(LinearLayout.VERTICAL);
        int pad = UI.dp(this, 24);
        buttons.setPadding(pad, pad, pad, UI.dp(this, 40));
        buttons.setGravity(Gravity.BOTTOM);

        UI.PaperButton listen = UI.button(this, "", UI.YELLOW, 16);
        listen.setText(Icons.label(Icons.NOTE, "Ascolta \"" + song + "\" su Spotify", false));
        listen.setOnClickListener(v -> openSpotify());
        buttons.addView(listen, lp(0));
        LinearLayout row = new LinearLayout(this);
        UI.PaperButton replay = UI.button(this, "", UI.PAPER, 17);
        replay.setText(Icons.label(Icons.REPLAY, "Rivedi", false));
        replay.setOnClickListener(v -> play());
        UI.PaperButton next = UI.button(this, "", UI.PINK, 17);
        next.setText(Icons.label(Icons.NEXT, "Prossima", true));
        next.setOnClickListener(v -> {
            setResult(RESULT_OK);
            finish();
        });
        LinearLayout.LayoutParams l1 = new LinearLayout.LayoutParams(0, UI.dp(this, 62), 1);
        l1.rightMargin = UI.dp(this, 7);
        LinearLayout.LayoutParams l2 = new LinearLayout.LayoutParams(0, UI.dp(this, 62), 1);
        l2.leftMargin = UI.dp(this, 7);
        row.addView(replay, l1);
        row.addView(next, l2);
        buttons.addView(row, lp(UI.dp(this, 12)));
        UI.PaperButton menu = UI.button(this, "Menu", UI.CREAM, 15);
        menu.setOnClickListener(v -> {
            setResult(RESULT_CANCELED);
            finish();
        });
        buttons.addView(menu, lp(UI.dp(this, 12)));
        root.addView(buttons, new FrameLayout.LayoutParams(-1, -1));
        buttons.setVisibility(LinearLayout.INVISIBLE);

        video.setOnFinished(() -> {
            buttons.setVisibility(LinearLayout.VISIBLE);
            for (int i = 0; i < buttons.getChildCount(); i++) UI.fadeIn(buttons.getChildAt(i), i * 120L);
        });
        setContentView(root);
        setResult(RESULT_CANCELED);
        play();
    }

    private LinearLayout.LayoutParams lp(int top) {
        LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(-1, UI.dp(this, 62));
        p.topMargin = top;
        return p;
    }

    private void play() {
        buttons.setVisibility(LinearLayout.INVISIBLE);
        video.restart();
        releasePlayer();
        handler.removeCallbacks(stopMusic);
        player = null;
        if (songFile != null) {
            try (AssetFileDescriptor afd = getAssets().openFd(songFile)) {
                MediaPlayer mp = new MediaPlayer();
                mp.setDataSource(afd.getFileDescriptor(), afd.getStartOffset(), afd.getLength());
                mp.prepare();
                player = mp;
            } catch (Exception e) {
                player = null;
            }
        }
        if (player == null) player = MediaPlayer.create(this, R.raw.jingle);
        if (player != null) {
            player.start();
            handler.postDelayed(stopMusic, 10_000);
        }
    }

    private void openSpotify() {
        Uri uri = Uri.parse("https://open.spotify.com/search/" + Uri.encode("Olivia Rodrigo " + song));
        try {
            startActivity(new Intent(Intent.ACTION_VIEW, uri));
        } catch (Exception ignored) {
        }
    }

    private void releasePlayer() {
        if (player != null) {
            player.release();
            player = null;
        }
    }

    @Override
    protected void onPause() {
        super.onPause();
        if (player != null && player.isPlaying()) player.pause();
    }

    @Override
    protected void onDestroy() {
        super.onDestroy();
        handler.removeCallbacks(stopMusic);
        releasePlayer();
        video.stop();
    }
}
