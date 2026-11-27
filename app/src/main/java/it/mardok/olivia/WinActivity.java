package it.mardok.olivia;

import android.app.Activity;
import android.content.Intent;
import android.media.MediaPlayer;
import android.net.Uri;
import android.os.Bundle;
import android.view.Gravity;
import android.widget.FrameLayout;
import android.widget.LinearLayout;

import java.util.Random;

/** Vittoria: "video" animato di 10 secondi in stile collage con il jingle e il titolo di una canzone. */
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

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        UI.init(this);
        int score = getIntent().getIntExtra("score", 4);
        int sessionNo = getIntent().getIntExtra("session", 1);
        song = SONGS[new Random().nextInt(SONGS.length)];

        FrameLayout root = new FrameLayout(this);
        video = new WinVideoView(this, song, score, sessionNo);
        root.addView(video, new FrameLayout.LayoutParams(-1, -1));

        buttons = new LinearLayout(this);
        buttons.setOrientation(LinearLayout.VERTICAL);
        int pad = UI.dp(this, 24);
        buttons.setPadding(pad, pad, pad, UI.dp(this, 40));
        buttons.setGravity(Gravity.BOTTOM);

        UI.PaperButton listen = UI.button(this, "♪  Ascolta \"" + song + "\" su Spotify", UI.YELLOW, 15);
        listen.setOnClickListener(v -> openSpotify());
        buttons.addView(listen, lp(0));
        LinearLayout row = new LinearLayout(this);
        UI.PaperButton replay = UI.button(this, "↺  Rivedi", UI.PAPER, 16);
        replay.setOnClickListener(v -> play());
        UI.PaperButton next = UI.button(this, "Prossima  →", UI.PINK, 16);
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
        player = MediaPlayer.create(this, R.raw.jingle);
        if (player != null) player.start();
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
        releasePlayer();
        video.stop();
    }
}
