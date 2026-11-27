package it.mardok.olivia;

import android.app.Activity;
import android.content.Intent;
import android.os.Bundle;
import android.view.Gravity;
import android.widget.FrameLayout;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.TextView;

/** Menu principale in stile collage. */
public class MainActivity extends Activity {

    private TextView progress;

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        UI.init(this);
        FrameLayout root = new FrameLayout(this);
        root.addView(UI.background(this, R.drawable.bg_cielo));

        // adesivi decorativi
        int[] decoIds = {R.drawable.st_margherita, R.drawable.st_farfalla, R.drawable.st_vinile,
                R.drawable.st_fiocco, R.drawable.st_stella};
        float[][] deco = {
                {0, 0.02f, 0.03f, -12, 96}, {1, 0.70f, 0.04f, 14, 92}, {2, 0.74f, 0.84f, 0, 104},
                {3, 0.03f, 0.86f, 10, 88}, {4, 0.80f, 0.27f, 18, 56}
        };
        for (float[] d : deco) {
            ImageView iv = new ImageView(this);
            iv.setImageResource(decoIds[(int) d[0]]);
            iv.setRotation(d[3]);
            int size = UI.dp(this, d[4]);
            FrameLayout.LayoutParams lp = new FrameLayout.LayoutParams(size, size);
            root.addView(iv, lp);
            final float fx = d[1], fy = d[2];
            root.post(() -> {
                iv.setX(fx * root.getWidth());
                iv.setY(fy * root.getHeight());
            });
        }

        LinearLayout col = new LinearLayout(this);
        col.setOrientation(LinearLayout.VERTICAL);
        col.setGravity(Gravity.CENTER);
        int pad = UI.dp(this, 32);
        col.setPadding(pad, pad, pad, pad);
        root.addView(col, new FrameLayout.LayoutParams(-1, -1));

        // striscia di cartone strappato dietro al titolo
        FrameLayout titleBox = new FrameLayout(this);
        ImageView scrap = new ImageView(this);
        scrap.setImageResource(R.drawable.strappo);
        scrap.setScaleType(ImageView.ScaleType.FIT_XY);
        scrap.setRotation(4f);
        FrameLayout.LayoutParams scl = new FrameLayout.LayoutParams(UI.dp(this, 300), UI.dp(this, 96), Gravity.CENTER);
        titleBox.addView(scrap, scl);
        UI.PaperButton titleCard = UI.button(this, "OLIVIA", UI.CREAM, 60);
        titleCard.setTypeface(UI.display);
        titleCard.setClickable(false);
        titleCard.setRotation(-3f);
        titleCard.setPadding(UI.dp(this, 34), UI.dp(this, 16), UI.dp(this, 39), UI.dp(this, 21));
        titleBox.addView(titleCard, new FrameLayout.LayoutParams(-2, -2, Gravity.CENTER));
        col.addView(titleBox, new LinearLayout.LayoutParams(-2, UI.dp(this, 140)));

        TextView sub = UI.text(this, "FAN GAME  ·  QUIZ  ·  COLORI  ·  COLLAGE", UI.sansBold, 12, UI.INK);
        sub.setLetterSpacing(0.08f);
        LinearLayout.LayoutParams sl = new LinearLayout.LayoutParams(-2, -2);
        sl.topMargin = UI.dp(this, 22);
        col.addView(sub, sl);

        String[][] menu = {
                {"Quiz a tempo", "4 domande, 15 secondi l'una"},
                {"Colora le parti", "trascina i secchielli"},
                {"Collage", "luna, nuvole e accessori"}
        };
        int[] colors = {UI.PINK, UI.PAPER, UI.YELLOW};
        Class<?>[] targets = {QuizActivity.class, ColorActivity.class, CollageActivity.class};
        float[] rots = {1.5f, -1.2f, 1f};
        for (int i = 0; i < 3; i++) {
            String head = menu[i][0].toUpperCase();
            android.text.SpannableString label = new android.text.SpannableString(head + "\n" + menu[i][1]);
            label.setSpan(new android.text.style.RelativeSizeSpan(0.62f), head.length() + 1, label.length(), 0);
            UI.PaperButton btn = UI.button(this, "", colors[i], 21);
            btn.setText(label);
            btn.setLineSpacing(UI.dpf(this, 2), 1f);
            btn.setRotation(rots[i]);
            final Class<?> target = targets[i];
            btn.setOnClickListener(v -> startActivity(new Intent(this, target)));
            LinearLayout.LayoutParams bl = new LinearLayout.LayoutParams(-1, UI.dp(this, 86));
            bl.topMargin = UI.dp(this, i == 0 ? 34 : 16);
            col.addView(btn, bl);
            UI.fadeIn(btn, 150 + i * 120L);
        }

        progress = UI.text(this, "", UI.sans, 13, UI.INK);
        LinearLayout.LayoutParams pl = new LinearLayout.LayoutParams(-2, -2);
        pl.topMargin = UI.dp(this, 24);
        col.addView(progress, pl);

        TextView note = UI.text(this, "Gioco fatto da un fan, non ufficiale", UI.sans, 11, 0xAA1D1A17);
        LinearLayout.LayoutParams nl = new LinearLayout.LayoutParams(-2, -2);
        nl.topMargin = UI.dp(this, 6);
        col.addView(note, nl);

        setContentView(root);
    }

    @Override
    protected void onResume() {
        super.onResume();
        int won = new Questions(this).wonSessions();
        progress.setText(won == 0 ? "Vinci una sessione per sbloccare il primo video!"
                : "Sessioni vinte: " + won);
    }
}
