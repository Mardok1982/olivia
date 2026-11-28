package it.mardok.olivia;

import android.annotation.SuppressLint;
import android.app.Activity;
import android.content.ContentValues;
import android.graphics.Bitmap;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Environment;
import android.provider.MediaStore;
import android.text.Editable;
import android.text.InputType;
import android.text.TextWatcher;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.MotionEvent;
import android.view.View;
import android.view.inputmethod.InputMethodManager;
import android.widget.EditText;
import android.widget.FrameLayout;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.TextView;
import android.widget.Toast;

import java.io.File;
import java.io.FileOutputStream;
import java.io.OutputStream;

/**
 * Collage: si sceglie l'illustrazione; gli oggetti del vassoio sono quelli tolti da quella scena
 * (luna, nuvole, arcobaleno, sticker, lampada, milkshake...) e si rimettono dove si vuole.
 * Ogni oggetto si usa una volta (sparisce dal vassoio, ci torna se lo butti nel cestino).
 * Finiti gli oggetti compaiono il campo per il nome e il pulsante per scaricare l'immagine.
 */
public class CollageActivity extends Activity {


    private FrameLayout root;
    private CollageView board;
    private LinearLayout tray, finish;
    private TextView hint;
    private EditText nameField;
    private String[] order = new String[0];
    private ImageView[] thumbs = new ImageView[0];
    private final int[] boardPos = new int[2], rootPos = new int[2];
    private ImageView ghost;

    private boolean playing;

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        UI.init(this);
        showPicker();
    }

    private void showPicker() {
        playing = false;
        endGhost();
        setContentView(Picker.create(this, "COLLAGE", "Scegli l'immagine per il tuo collage", this::startGame));
    }

    @Override
    public void onBackPressed() {
        if (playing) showPicker();
        else super.onBackPressed();
    }

    private void startGame(int image) {
        playing = true;
        root = new FrameLayout(this);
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
        back.setOnClickListener(v -> showPicker());
        top.addView(back, new LinearLayout.LayoutParams(UI.dp(this, 62), UI.dp(this, 56)));
        TextView title = UI.text(this, "COLLAGE", UI.display, 26, UI.INK);
        LinearLayout.LayoutParams tl = new LinearLayout.LayoutParams(0, -2, 1);
        tl.leftMargin = UI.dp(this, 12);
        top.addView(title, tl);
        UI.PaperButton clear = UI.button(this, "Ricomincia", UI.PAPER, 15);
        clear.setOnClickListener(v -> {
            board.reset();
            nameField.setText("");
        });
        top.addView(clear, new LinearLayout.LayoutParams(-2, UI.dp(this, 52)));
        col.addView(top);

        board = new CollageView(this, image);
        LinearLayout.LayoutParams bl = new LinearLayout.LayoutParams(-1, 0, 1);
        bl.topMargin = UI.dp(this, 6);
        col.addView(board, bl);

        // spiegazione su un cartoncino, subito sotto il bordo dell'immagine
        UI.PaperButton hintCard = UI.button(this, "", UI.PAPER, 15);
        hintCard.setTypeface(UI.sans);
        hintCard.setClickable(false);
        hintCard.setPadding(UI.dp(this, 14), UI.dp(this, 8), UI.dp(this, 19), UI.dp(this, 13));
        hint = hintCard;
        LinearLayout.LayoutParams hl = new LinearLayout.LayoutParams(-1, -2);
        hl.topMargin = UI.dp(this, 6);
        hl.bottomMargin = UI.dp(this, 8);
        col.addView(hint, hl);

        // vassoio: una fila fissa (niente scorrimento, così il trascinamento non viene interrotto)
        FrameLayout bottom = new FrameLayout(this);
        UI.PaperButton trayBg = UI.button(this, "", UI.SKY, 10);
        trayBg.setClickable(false);
        bottom.addView(trayBg, new FrameLayout.LayoutParams(-1, -1));
        tray = new LinearLayout(this);
        tray.setGravity(Gravity.CENTER_VERTICAL);
        tray.setPadding(UI.dp(this, 8), UI.dp(this, 6), UI.dp(this, 13), UI.dp(this, 11));
        order = board.kinds.keySet().toArray(new String[0]);
        thumbs = new ImageView[order.length];
        for (int i = 0; i < order.length; i++) {
            CollageView.Kind kind = board.kinds.get(order[i]);
            ImageView iv = new ImageView(this);
            if (kind != null) {
                iv.setImageBitmap(kind.bmp);
                attachDrag(iv, kind);
            }
            iv.setScaleType(ImageView.ScaleType.FIT_CENTER);
            int ip = UI.dp(this, 3);
            iv.setPadding(ip, ip, ip, ip);
            tray.addView(iv, new LinearLayout.LayoutParams(0, -1, 1));
            thumbs[i] = iv;
        }
        bottom.addView(tray, new FrameLayout.LayoutParams(-1, -1));

        // fine: nome + scarica
        finish = new LinearLayout(this);
        finish.setGravity(Gravity.CENTER_VERTICAL);
        nameField = new EditText(this);
        nameField.setHint("Scrivi il tuo nome");
        nameField.setTypeface(UI.sans);
        nameField.setTextSize(TypedValue.COMPLEX_UNIT_SP, 17);
        nameField.setTextColor(UI.INK);
        nameField.setHintTextColor(0x881D1A17);
        nameField.setSingleLine(true);
        nameField.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_FLAG_CAP_WORDS);
        nameField.setBackground(null);
        nameField.setPadding(UI.dp(this, 14), 0, UI.dp(this, 8), 0);
        nameField.addTextChangedListener(new TextWatcher() {
            @Override
            public void beforeTextChanged(CharSequence s, int a, int c, int d) {
            }

            @Override
            public void onTextChanged(CharSequence s, int a, int c, int d) {
                board.setName(s.toString());
            }

            @Override
            public void afterTextChanged(Editable s) {
            }
        });
        FrameLayout nameBox = new FrameLayout(this);
        UI.PaperButton nameBg = UI.button(this, "", UI.PAPER, 10);
        nameBg.setClickable(false);
        nameBox.addView(nameBg, new FrameLayout.LayoutParams(-1, -1));
        FrameLayout.LayoutParams nfl = new FrameLayout.LayoutParams(-1, -1);
        nfl.rightMargin = UI.dp(this, 5);
        nfl.bottomMargin = UI.dp(this, 5);
        nameBox.addView(nameField, nfl);
        LinearLayout.LayoutParams nbl = new LinearLayout.LayoutParams(0, -1, 1);
        nbl.rightMargin = UI.dp(this, 10);
        finish.addView(nameBox, nbl);
        UI.PaperButton download = UI.button(this, "Scarica l'immagine", UI.PINK, 16);
        download.setOnClickListener(v -> save());
        finish.addView(download, new LinearLayout.LayoutParams(-2, -1));
        bottom.addView(finish, new FrameLayout.LayoutParams(-1, -1));

        col.addView(bottom, new LinearLayout.LayoutParams(-1, UI.dp(this, 92)));

        board.setOnChange(this::refreshTray);
        setContentView(root);
        refreshTray();
    }

    /** Nasconde dal vassoio gli oggetti già sulla scena; finiti gli oggetti mostra nome e download. */
    private void refreshTray() {
        int left = 0;
        for (int i = 0; i < order.length; i++) {
            boolean placed = board.isPlaced(order[i]);
            thumbs[i].setVisibility(placed ? View.INVISIBLE : View.VISIBLE);
            if (!placed) left++;
        }
        boolean done = left == 0;
        tray.setVisibility(done ? View.GONE : View.VISIBLE);
        finish.setVisibility(done ? View.VISIBLE : View.GONE);
        if (done) {
            hint.setText("Scrivi il tuo nome e scarica il collage. Puoi ancora spostare gli oggetti.");
        } else {
            hint.setText("Trascina gli oggetti sulla scena. Con due dita li ruoti e ingrandisci, nel cestino li togli.");
        }
    }

    /** L'oggetto si stacca dal vassoio appena il dito si muove e lo segue fino al rilascio. */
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
                    v.getParent().requestDisallowInterceptTouchEvent(true);
                    return true;
                case MotionEvent.ACTION_MOVE:
                    if (!dragging[0]) {
                        float dx = e.getRawX() - down[0], dy = e.getRawY() - down[1];
                        if (dx * dx + dy * dy > UI.dpf(this, 6) * UI.dpf(this, 6)) {
                            dragging[0] = true;
                            startGhost(kind, e.getRawX(), e.getRawY());
                            v.setAlpha(0.3f);
                        }
                    } else {
                        moveGhost(e.getRawX(), e.getRawY());
                    }
                    return true;
                case MotionEvent.ACTION_UP:
                    board.getLocationOnScreen(boardPos);
                    if (dragging[0]) {
                        float x = e.getRawX() - boardPos[0], y = e.getRawY() - boardPos[1];
                        if (x >= 0 && y >= 0 && x <= board.getWidth() && y <= board.getHeight()) {
                            board.addAt(kind, x, y);
                        }
                    } else {
                        // tocco semplice: l'oggetto va in mezzo alla scena
                        board.addAt(kind, board.getWidth() / 2f, board.getHeight() / 2f);
                    }
                    endGhost();
                    v.setAlpha(1f);
                    dragging[0] = false;
                    return true;
                case MotionEvent.ACTION_CANCEL:
                    endGhost();
                    v.setAlpha(1f);
                    dragging[0] = false;
                    return true;
            }
            return false;
        });
    }

    private void startGhost(CollageView.Kind kind, float rawX, float rawY) {
        endGhost();
        ghost = new ImageView(this);
        ghost.setImageBitmap(kind.bmp);
        ghost.setScaleType(ImageView.ScaleType.FIT_XY);
        float s = board.displayScale();
        int w = Math.max(UI.dp(this, 40), Math.round(kind.bmp.getWidth() * s));
        int h = Math.max(UI.dp(this, 40) * kind.bmp.getHeight() / Math.max(1, kind.bmp.getWidth()),
                Math.round(kind.bmp.getHeight() * s));
        root.addView(ghost, new FrameLayout.LayoutParams(w, h));
        ghost.setAlpha(0.85f);
        moveGhost(rawX, rawY);
    }

    private void moveGhost(float rawX, float rawY) {
        if (ghost == null) return;
        root.getLocationOnScreen(rootPos);
        FrameLayout.LayoutParams lp = (FrameLayout.LayoutParams) ghost.getLayoutParams();
        ghost.setX(rawX - rootPos[0] - lp.width / 2f);
        ghost.setY(rawY - rootPos[1] - lp.height / 2f);
    }

    private void endGhost() {
        if (ghost != null) {
            root.removeView(ghost);
            ghost = null;
        }
    }

    private void save() {
        InputMethodManager imm = (InputMethodManager) getSystemService(INPUT_METHOD_SERVICE);
        if (imm != null) imm.hideSoftInputFromWindow(nameField.getWindowToken(), 0);
        Bitmap bmp = board.snapshot();
        String file = "collage_olivia_" + System.currentTimeMillis() + ".png";
        try {
            if (Build.VERSION.SDK_INT >= 29) {
                ContentValues cv = new ContentValues();
                cv.put(MediaStore.Images.Media.DISPLAY_NAME, file);
                cv.put(MediaStore.Images.Media.MIME_TYPE, "image/png");
                cv.put(MediaStore.Images.Media.RELATIVE_PATH, "Pictures/OliviaFanGame");
                Uri uri = getContentResolver().insert(MediaStore.Images.Media.EXTERNAL_CONTENT_URI, cv);
                if (uri == null) throw new IllegalStateException();
                try (OutputStream os = getContentResolver().openOutputStream(uri)) {
                    bmp.compress(Bitmap.CompressFormat.PNG, 100, os);
                }
                Toast.makeText(this, "Immagine salvata in Galleria › OliviaFanGame", Toast.LENGTH_LONG).show();
            } else {
                File dir = getExternalFilesDir(Environment.DIRECTORY_PICTURES);
                File out = new File(dir, file);
                try (OutputStream os = new FileOutputStream(out)) {
                    bmp.compress(Bitmap.CompressFormat.PNG, 100, os);
                }
                Toast.makeText(this, "Immagine salvata in " + out.getAbsolutePath(), Toast.LENGTH_LONG).show();
            }
        } catch (Exception ex) {
            Toast.makeText(this, "Non sono riuscito a salvare l'immagine", Toast.LENGTH_SHORT).show();
        }
    }
}
