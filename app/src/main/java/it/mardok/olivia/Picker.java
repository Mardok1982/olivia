package it.mardok.olivia;

import android.app.Activity;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.view.Gravity;
import android.view.View;
import android.widget.FrameLayout;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;

import java.io.IOException;
import java.io.InputStream;

/** Schermata di scelta dell'illustrazione (assets/miniature/1..N.webp). */
public final class Picker {
    private Picker() {}

    public static final int COUNT = 5;

    public interface OnPick {
        void pick(int n);
    }

    public static View create(Activity a, String title, String subtitle, OnPick onPick) {
        UI.init(a);
        FrameLayout root = new FrameLayout(a);
        root.addView(UI.background(a, R.drawable.bg_crema));

        LinearLayout col = new LinearLayout(a);
        col.setOrientation(LinearLayout.VERTICAL);
        int pad = UI.dp(a, 16);
        col.setPadding(pad, UI.dp(a, 22), pad, pad);

        LinearLayout top = new LinearLayout(a);
        top.setGravity(Gravity.CENTER_VERTICAL);
        UI.PaperButton back = UI.button(a, "", UI.PAPER, 22);
        back.setText(Icons.label(Icons.BACK, "", false));
        back.setOnClickListener(v -> a.finish());
        top.addView(back, new LinearLayout.LayoutParams(UI.dp(a, 62), UI.dp(a, 56)));
        TextView t = UI.text(a, title, UI.display, 26, UI.INK);
        LinearLayout.LayoutParams tl = new LinearLayout.LayoutParams(0, -2, 1);
        tl.leftMargin = UI.dp(a, 12);
        top.addView(t, tl);
        col.addView(top);

        UI.PaperButton sub = UI.button(a, subtitle, UI.PAPER, 15);
        sub.setTypeface(UI.sans);
        sub.setClickable(false);
        LinearLayout.LayoutParams sl = new LinearLayout.LayoutParams(-1, -2);
        sl.topMargin = UI.dp(a, 14);
        col.addView(sub, sl);

        LinearLayout row = null;
        for (int i = 1; i <= COUNT; i++) {
            if ((i - 1) % 2 == 0) {
                row = new LinearLayout(a);
                LinearLayout.LayoutParams rl = new LinearLayout.LayoutParams(-1, -2);
                rl.topMargin = UI.dp(a, 14);
                col.addView(row, rl);
            }
            final int n = i;
            FrameLayout card = new FrameLayout(a);
            UI.PaperButton bgCard = UI.button(a, "", UI.PAPER, 10);
            bgCard.setOnClickListener(v -> onPick.pick(n));
            card.addView(bgCard, new FrameLayout.LayoutParams(-1, -1));
            ImageView iv = new ImageView(a);
            iv.setImageBitmap(thumb(a, n));
            iv.setScaleType(ImageView.ScaleType.CENTER_CROP);
            iv.setClickable(false);
            FrameLayout.LayoutParams il = new FrameLayout.LayoutParams(-1, -1);
            int m = UI.dp(a, 7);
            il.setMargins(m, m, m + UI.dp(a, 5), m + UI.dp(a, 5));
            card.addView(iv, il);
            LinearLayout.LayoutParams cl = new LinearLayout.LayoutParams(0, UI.dp(a, 228), 1);
            cl.leftMargin = (i - 1) % 2 == 0 ? 0 : UI.dp(a, 7);
            cl.rightMargin = (i - 1) % 2 == 0 ? UI.dp(a, 7) : 0;
            card.setRotation(i % 2 == 0 ? 1.2f : -1.2f);
            row.addView(card, cl);
        }
        if (COUNT % 2 == 1 && row != null) {
            View filler = new View(a);
            LinearLayout.LayoutParams fl = new LinearLayout.LayoutParams(0, 1, 1);
            fl.leftMargin = UI.dp(a, 7);
            row.addView(filler, fl);
        }
        ScrollView sv = new ScrollView(a);
        sv.addView(col);
        root.addView(sv, new FrameLayout.LayoutParams(-1, -1));
        return root;
    }

    private static Bitmap thumb(Activity a, int n) {
        try (InputStream is = a.getAssets().open("miniature/" + n + ".webp")) {
            return BitmapFactory.decodeStream(is);
        } catch (IOException e) {
            return null;
        }
    }
}
