package it.mardok.olivia;

import android.app.Activity;
import android.os.Bundle;
import android.view.Gravity;
import android.view.View;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.TextView;

/** "Colora le parti": prima si sceglie l'illustrazione, poi si colora. */
public class ColorActivity extends Activity {

    private TextView count;
    private ColorGameView game;
    private LinearLayout endRow;
    private boolean playing;

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        UI.init(this);
        showPicker();
    }

    private void showPicker() {
        playing = false;
        setContentView(Picker.create(this, "COLORA LE PARTI", "Scegli il disegno da colorare", this::startGame));
    }

    @Override
    public void onBackPressed() {
        if (playing) showPicker();
        else super.onBackPressed();
    }

    private void startGame(int image) {
        playing = true;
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
        back.setOnClickListener(v -> showPicker());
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

        FrameLayout stage = new FrameLayout(this);
        game = new ColorGameView(this, image);
        stage.addView(game, new FrameLayout.LayoutParams(-1, -1));

        endRow = new LinearLayout(this);
        endRow.setGravity(Gravity.CENTER);
        endRow.setPadding(0, 0, 0, UI.dp(this, 18));
        UI.PaperButton again = UI.button(this, "Ricomincia", UI.PAPER, 16);
        again.setOnClickListener(v -> {
            game.reset();
            game.setMessage("Trascina un secchiello sul pezzo da colorare");
            endRow.setVisibility(View.GONE);
        });
        UI.PaperButton other = UI.button(this, "", UI.PINK, 16);
        other.setText(Icons.label(Icons.NEXT, "Altro disegno", true));
        other.setOnClickListener(v -> showPicker());
        LinearLayout.LayoutParams a = new LinearLayout.LayoutParams(0, UI.dp(this, 60), 1);
        a.rightMargin = UI.dp(this, 7);
        LinearLayout.LayoutParams bb = new LinearLayout.LayoutParams(0, UI.dp(this, 60), 1);
        bb.leftMargin = UI.dp(this, 7);
        endRow.addView(again, a);
        endRow.addView(other, bb);
        stage.addView(endRow, new FrameLayout.LayoutParams(-1, -2, Gravity.BOTTOM));
        endRow.setVisibility(View.GONE);

        LinearLayout.LayoutParams sl = new LinearLayout.LayoutParams(-1, 0, 1);
        sl.topMargin = UI.dp(this, 8);
        col.addView(stage, sl);

        game.setListener(new ColorGameView.Listener() {
            @Override
            public void onProgress(int done, int total) {
                count.setText(done + "/" + total);
            }

            @Override
            public void onMessage(String msg) {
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
