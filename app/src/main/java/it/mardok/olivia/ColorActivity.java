package it.mardok.olivia;

import android.app.Activity;
import android.content.Intent;
import android.os.Bundle;
import android.view.Gravity;
import android.view.View;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.TextView;

/** Schermata "Colora le parti". */
public class ColorActivity extends Activity {

    private TextView count, message;
    private ColorGameView game;
    private LinearLayout endRow;

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        UI.init(this);
        FrameLayout root = new FrameLayout(this);
        root.addView(UI.background(this, R.drawable.bg_crema));

        LinearLayout col = new LinearLayout(this);
        col.setOrientation(LinearLayout.VERTICAL);
        int pad = UI.dp(this, 16);
        col.setPadding(pad, UI.dp(this, 22), pad, UI.dp(this, 12));
        root.addView(col, new FrameLayout.LayoutParams(-1, -1));

        LinearLayout top = new LinearLayout(this);
        top.setGravity(Gravity.CENTER_VERTICAL);
        UI.PaperButton back = UI.button(this, "", UI.PAPER, 22);
        back.setText(Icons.label(Icons.BACK, "", false));
        back.setOnClickListener(v -> finish());
        top.addView(back, new LinearLayout.LayoutParams(UI.dp(this, 62), UI.dp(this, 56)));
        TextView title = UI.text(this, "COLORA LE PARTI", UI.display, 26, UI.INK);
        LinearLayout.LayoutParams tl = new LinearLayout.LayoutParams(0, -2, 1);
        tl.leftMargin = UI.dp(this, 12);
        top.addView(title, tl);
        UI.PaperButton badge = UI.button(this, "0/0", UI.YELLOW, 15);
        badge.setClickable(false);
        count = badge;
        top.addView(badge, new LinearLayout.LayoutParams(-2, UI.dp(this, 52)));
        col.addView(top);

        message = UI.text(this, "Trascina un secchiello sul pezzo da colorare: il disegno va colorato tutto", UI.sans, 14, UI.INK);
        message.setGravity(Gravity.CENTER);
        LinearLayout.LayoutParams ml = new LinearLayout.LayoutParams(-1, -2);
        ml.topMargin = UI.dp(this, 12);
        col.addView(message, ml);

        FrameLayout stage = new FrameLayout(this);
        game = new ColorGameView(this);
        stage.addView(game, new FrameLayout.LayoutParams(-1, -1));

        endRow = new LinearLayout(this);
        endRow.setGravity(Gravity.CENTER);
        endRow.setPadding(0, 0, 0, UI.dp(this, 18));
        UI.PaperButton again = UI.button(this, "Ricomincia", UI.PAPER, 16);
        again.setOnClickListener(v -> {
            game.reset();
            endRow.setVisibility(View.GONE);
        });
        UI.PaperButton collage = UI.button(this, "", UI.PINK, 16);
        collage.setText(Icons.label(Icons.NEXT, "Vai al collage", true));
        collage.setOnClickListener(v -> {
            startActivity(new Intent(this, CollageActivity.class));
            finish();
        });
        LinearLayout.LayoutParams a = new LinearLayout.LayoutParams(0, UI.dp(this, 60), 1);
        a.rightMargin = UI.dp(this, 7);
        LinearLayout.LayoutParams bb = new LinearLayout.LayoutParams(0, UI.dp(this, 60), 1);
        bb.leftMargin = UI.dp(this, 7);
        endRow.addView(again, a);
        endRow.addView(collage, bb);
        FrameLayout.LayoutParams el = new FrameLayout.LayoutParams(-1, -2, Gravity.BOTTOM);
        stage.addView(endRow, el);
        endRow.setVisibility(View.GONE);

        LinearLayout.LayoutParams sl = new LinearLayout.LayoutParams(-1, 0, 1);
        sl.topMargin = UI.dp(this, 4);
        col.addView(stage, sl);

        game.setListener(new ColorGameView.Listener() {
            @Override
            public void onProgress(int done, int total) {
                count.setText(done + "/" + total);
            }

            @Override
            public void onMessage(String msg) {
                message.setText(msg);
            }

            @Override
            public void onComplete() {
                endRow.setVisibility(View.VISIBLE);
                UI.fadeIn(endRow, 600);
            }
        });
        setContentView(root);
    }
}
