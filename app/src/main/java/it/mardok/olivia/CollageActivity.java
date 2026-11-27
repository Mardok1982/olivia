package it.mardok.olivia;

import android.annotation.SuppressLint;
import android.app.Activity;
import android.content.ContentValues;
import android.graphics.Bitmap;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.provider.MediaStore;
import android.view.Gravity;
import android.view.MotionEvent;
import android.widget.FrameLayout;
import android.widget.HorizontalScrollView;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.TextView;
import android.widget.Toast;

import java.io.OutputStream;

/** Collage: luna e nuvole da spostare, occhiali e braccialetto da aggiungere. */
public class CollageActivity extends Activity {

    private CollageView board;
    private HorizontalScrollView tray;
    private final int[] boardPos = new int[2];

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        UI.init(this);
        FrameLayout root = new FrameLayout(this);
        root.addView(UI.background(this, R.drawable.bg_crema));

        LinearLayout col = new LinearLayout(this);
        col.setOrientation(LinearLayout.VERTICAL);
        int pad = UI.dp(this, 16);
        col.setPadding(pad, UI.dp(this, 22), pad, UI.dp(this, 14));
        root.addView(col, new FrameLayout.LayoutParams(-1, -1));

        LinearLayout top = new LinearLayout(this);
        top.setGravity(Gravity.CENTER_VERTICAL);
        UI.PaperButton back = UI.button(this, "", UI.PAPER, 22);
        back.setText(Icons.label(Icons.BACK, "", false));
        back.setOnClickListener(v -> finish());
        top.addView(back, new LinearLayout.LayoutParams(UI.dp(this, 62), UI.dp(this, 56)));
        TextView title = UI.text(this, "COLLAGE", UI.display, 26, UI.INK);
        LinearLayout.LayoutParams tl = new LinearLayout.LayoutParams(0, -2, 1);
        tl.leftMargin = UI.dp(this, 12);
        top.addView(title, tl);
        UI.PaperButton clear = UI.button(this, "Ricomincia", UI.PAPER, 14);
        clear.setOnClickListener(v -> board.reset());
        top.addView(clear, new LinearLayout.LayoutParams(-2, UI.dp(this, 52)));
        UI.PaperButton save = UI.button(this, "Salva", UI.PINK, 14);
        save.setOnClickListener(v -> save());
        LinearLayout.LayoutParams svl = new LinearLayout.LayoutParams(-2, UI.dp(this, 52));
        svl.leftMargin = UI.dp(this, 8);
        top.addView(save, svl);
        col.addView(top);

        board = new CollageView(this);
        LinearLayout.LayoutParams bl = new LinearLayout.LayoutParams(-1, 0, 1);
        bl.topMargin = UI.dp(this, 6);
        col.addView(board, bl);

        TextView hint = UI.text(this, "Sposta luna e nuvole, trascina in su occhiali e braccialetto · due dita per ruotare e ingrandire · nel cestino per togliere",
                UI.sans, 11.5f, UI.INK);
        hint.setGravity(Gravity.CENTER);
        LinearLayout.LayoutParams hl = new LinearLayout.LayoutParams(-1, -2);
        hl.topMargin = UI.dp(this, 6);
        hl.bottomMargin = UI.dp(this, 6);
        col.addView(hint, hl);

        tray = new HorizontalScrollView(this);
        tray.setHorizontalScrollBarEnabled(false);
        LinearLayout strip = new LinearLayout(this);
        strip.setGravity(Gravity.CENTER_VERTICAL);
        strip.setPadding(UI.dp(this, 6), UI.dp(this, 4), UI.dp(this, 6), UI.dp(this, 4));
        String[] order = {"occhiali", "braccialetto", "luna", "nuvola1", "nuvola2", "nuvola3"};
        for (int i = 0; i < order.length; i++) {
            CollageView.Kind kind = board.kinds.get(order[i]);
            if (kind == null) continue;
            ImageView iv = new ImageView(this);
            iv.setImageBitmap(kind.bmp);
            iv.setScaleType(ImageView.ScaleType.FIT_CENTER);
            iv.setPadding(UI.dp(this, 4), UI.dp(this, 4), UI.dp(this, 4), UI.dp(this, 4));
            iv.setRotation(i % 2 == 0 ? -6 : 6);
            attachDrag(iv, kind);
            LinearLayout.LayoutParams il = new LinearLayout.LayoutParams(UI.dp(this, 78), UI.dp(this, 78));
            il.rightMargin = UI.dp(this, 4);
            strip.addView(iv, il);
        }
        tray.addView(strip);
        UI.PaperButton trayBg = UI.button(this, "", UI.SKY, 10);
        trayBg.setClickable(false);
        FrameLayout trayFrame = new FrameLayout(this);
        trayFrame.addView(trayBg, new FrameLayout.LayoutParams(-1, -1));
        FrameLayout.LayoutParams tfl = new FrameLayout.LayoutParams(-1, -1);
        tfl.setMargins(UI.dp(this, 4), UI.dp(this, 4), UI.dp(this, 9), UI.dp(this, 9));
        trayFrame.addView(tray, tfl);
        col.addView(trayFrame, new LinearLayout.LayoutParams(-1, UI.dp(this, 104)));

        setContentView(root);
    }

    /**
     * Sul vassoio lo scorrimento orizzontale resta libero; appena il dito si muove verso l'alto
     * l'adesivo si stacca e segue il dito sul tavolo.
     */
    @SuppressLint("ClickableViewAccessibility")
    private void attachDrag(ImageView iv, CollageView.Kind kind) {
        final float[] down = new float[2];
        final boolean[] dragging = {false};
        iv.setOnTouchListener((v, e) -> {
            switch (e.getActionMasked()) {
                case MotionEvent.ACTION_DOWN:
                    down[0] = e.getRawX();
                    down[1] = e.getRawY();
                    dragging[0] = false;
                    return true;
                case MotionEvent.ACTION_MOVE: {
                    float dx = e.getRawX() - down[0], dy = e.getRawY() - down[1];
                    if (!dragging[0]) {
                        if (dy < -UI.dpf(this, 12) && Math.abs(dy) > Math.abs(dx)) {
                            dragging[0] = true;
                            tray.requestDisallowInterceptTouchEvent(true);
                            board.getLocationOnScreen(boardPos);
                            board.startExternal(kind, e.getRawX() - boardPos[0], e.getRawY() - boardPos[1]);
                            v.animate().scaleX(0.8f).scaleY(0.8f).setDuration(120).start();
                        } else if (Math.abs(dx) > UI.dpf(this, 10)) {
                            return false;
                        }
                    } else {
                        board.moveExternal(e.getRawX() - boardPos[0], e.getRawY() - boardPos[1]);
                    }
                    return true;
                }
                case MotionEvent.ACTION_UP:
                case MotionEvent.ACTION_CANCEL:
                    if (dragging[0]) {
                        float x = e.getRawX() - boardPos[0], y = e.getRawY() - boardPos[1];
                        if (e.getActionMasked() == MotionEvent.ACTION_CANCEL) y = Float.MAX_VALUE;
                        board.endExternal(x, y);
                        v.animate().scaleX(1f).scaleY(1f).setDuration(120).start();
                    } else if (e.getActionMasked() == MotionEvent.ACTION_UP) {
                        // un semplice tocco: l'adesivo atterra al centro della figura
                        board.getLocationOnScreen(boardPos);
                        board.startExternal(kind, board.getWidth() / 2f, board.getHeight() / 2f);
                        board.endExternal(board.getWidth() / 2f, board.getHeight() / 2f);
                    }
                    dragging[0] = false;
                    return true;
            }
            return false;
        });
    }

    private void save() {
        if (Build.VERSION.SDK_INT < 29) {
            Toast.makeText(this, "Il salvataggio in galleria richiede Android 10 o successivo", Toast.LENGTH_LONG).show();
            return;
        }
        Bitmap bmp = board.snapshot();
        ContentValues cv = new ContentValues();
        cv.put(MediaStore.Images.Media.DISPLAY_NAME, "collage_" + System.currentTimeMillis() + ".png");
        cv.put(MediaStore.Images.Media.MIME_TYPE, "image/png");
        cv.put(MediaStore.Images.Media.RELATIVE_PATH, "Pictures/OliviaFanGame");
        try {
            Uri uri = getContentResolver().insert(MediaStore.Images.Media.EXTERNAL_CONTENT_URI, cv);
            if (uri == null) throw new IllegalStateException();
            try (OutputStream os = getContentResolver().openOutputStream(uri)) {
                bmp.compress(Bitmap.CompressFormat.PNG, 100, os);
            }
            Toast.makeText(this, "Collage salvato nella galleria", Toast.LENGTH_SHORT).show();
        } catch (Exception ex) {
            Toast.makeText(this, "Non sono riuscito a salvare il collage", Toast.LENGTH_SHORT).show();
        }
    }

    @Override
    public void onWindowFocusChanged(boolean hasFocus) {
        super.onWindowFocusChanged(hasFocus);
        if (hasFocus) board.getLocationOnScreen(boardPos);
    }
}
