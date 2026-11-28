package it.mardok.olivia;

import android.content.Context;
import android.content.res.AssetManager;
import android.media.AudioAttributes;
import android.media.SoundPool;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.BitmapShader;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Paint;
import android.graphics.RectF;
import android.graphics.Shader;
import android.graphics.Typeface;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.View;
import android.widget.ImageView;
import android.widget.TextView;

/** Colori, font e componenti grafici condivisi (stile collage illustrato). */
public final class UI {
    private UI() {}

    public static final int PINK = 0xFFEE7F95;
    public static final int SKY = 0xFF5BB8DE;
    public static final int BROWN = 0xFF4A3A2E;
    public static final int PEACH = 0xFFF4B489;
    public static final int CREAM = 0xFFF6EDD3;
    public static final int PAPER = 0xFFFFFDF5;
    public static final int INK = 0xFF1D1A17;
    public static final int YELLOW = 0xFFF5D45A;
    public static final int LILAC = 0xFFB79CF0;
    public static final int MINT = 0xFF9FDCA8;
    public static final int RED = 0xFFF26B6B;

    /** I quattro secchielli del gioco "Colora le parti". */
    public static final int[] BUCKETS = {PINK, SKY, BROWN, PEACH};
    public static final String[] BUCKET_NAMES = {"Rosa", "Azzurro", "Marrone", "Pesca"};

    /** Anton: titoli e testi grandi (font "bastoni"). */
    public static Typeface display, sans, sansBold;

    private static SoundPool sounds;
    private static int clickId;
    private static boolean clickReady;

    /** Suono breve dei pulsanti (res/raw/click.ogg). */
    public static void click() {
        if (sounds != null && clickReady) sounds.play(clickId, 0.6f, 0.6f, 1, 0, 1f);
    }

    public static void init(Context c) {
        if (sounds == null) {
            AudioAttributes aa = new AudioAttributes.Builder()
                    .setUsage(AudioAttributes.USAGE_GAME)
                    .setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION)
                    .build();
            sounds = new SoundPool.Builder().setMaxStreams(3).setAudioAttributes(aa).build();
            sounds.setOnLoadCompleteListener((sp, id, status) -> { if (id == clickId && status == 0) clickReady = true; });
            clickId = sounds.load(c.getApplicationContext(), R.raw.click, 1);
        }
        if (display != null) return;
        AssetManager am = c.getAssets();
        display = Typeface.createFromAsset(am, "fonts/Anton-Regular.ttf");
        sans = Typeface.createFromAsset(am, "fonts/Oswald-Medium.ttf");
        sansBold = Typeface.createFromAsset(am, "fonts/Oswald-SemiBold.ttf");
    }

    public static int dp(Context c, float v) {
        return Math.round(v * c.getResources().getDisplayMetrics().density);
    }

    public static float dpf(Context c, float v) {
        return v * c.getResources().getDisplayMetrics().density;
    }

    public static TextView text(Context c, String s, Typeface tf, float sp, int color) {
        TextView t = new TextView(c);
        t.setText(s);
        t.setTypeface(tf);
        t.setTextSize(TypedValue.COMPLEX_UNIT_SP, sp);
        t.setTextColor(color);
        t.setIncludeFontPadding(false);
        return t;
    }

    public static ImageView background(Context c, int resId) {
        ImageView iv = new ImageView(c);
        iv.setImageResource(resId);
        iv.setScaleType(ImageView.ScaleType.CENTER_CROP);
        return iv;
    }

    /** Pennello con la grana di carta da sovrapporre ai disegni. */
    public static Paint grainPaint(Context c) {
        Bitmap g = BitmapFactory.decodeResource(c.getResources(), R.drawable.grana);
        Paint p = new Paint(Paint.ANTI_ALIAS_FLAG);
        p.setShader(new BitmapShader(g, Shader.TileMode.REPEAT, Shader.TileMode.REPEAT));
        return p;
    }

    public static int blend(int a, int b, float t) {
        int r = (int) (Color.red(a) + (Color.red(b) - Color.red(a)) * t);
        int g = (int) (Color.green(a) + (Color.green(b) - Color.green(a)) * t);
        int bl = (int) (Color.blue(a) + (Color.blue(b) - Color.blue(a)) * t);
        return Color.rgb(r, g, bl);
    }

    public static PaperButton button(Context c, String label, int fill, float sp) {
        PaperButton b = new PaperButton(c);
        b.setText(label);
        b.setFill(fill);
        b.setTypeface(sansBold);
        b.setTextSize(TypedValue.COMPLEX_UNIT_SP, sp);
        b.setTextColor(INK);
        b.setGravity(Gravity.CENTER);
        return b;
    }

    /**
     * Bottone/cartoncino stile collage: carta colorata con bordo nero e ombra piena spostata.
     * Quando è premuto "affonda" sull'ombra.
     */
    public static class PaperButton extends TextView {
        private final Paint fillP = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Paint lineP = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Paint shadowP = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final RectF r = new RectF();
        private final float off, radius;

        public PaperButton(Context c) {
            super(c);
            off = dpf(c, 5);
            radius = dpf(c, 16);
            fillP.setColor(PAPER);
            lineP.setStyle(Paint.Style.STROKE);
            lineP.setStrokeWidth(dpf(c, 2.5f));
            lineP.setColor(INK);
            shadowP.setColor(INK);
            setBackground(null);
            int ph = dp(c, 18), pv = dp(c, 14);
            setPadding(ph, pv, ph + (int) off, pv + (int) off);
            setClickable(true);
            setIncludeFontPadding(false);
        }

        public void setFill(int color) {
            fillP.setColor(color);
            invalidate();
        }

        @Override
        public boolean performClick() {
            if (hasOnClickListeners()) click();
            return super.performClick();
        }

        @Override
        public void setPressed(boolean pressed) {
            super.setPressed(pressed);
            invalidate();
        }

        @Override
        protected void onDraw(Canvas canvas) {
            float w = getWidth(), h = getHeight();
            float half = lineP.getStrokeWidth() / 2;
            float press = isPressed() ? off * 0.7f : 0f;
            r.set(off + half, off + half, w - half, h - half);
            canvas.drawRoundRect(r, radius, radius, shadowP);
            r.set(half + press, half + press, w - off - half + press, h - off - half + press);
            canvas.drawRoundRect(r, radius, radius, fillP);
            canvas.drawRoundRect(r, radius, radius, lineP);
            canvas.save();
            canvas.translate(press, press);
            super.onDraw(canvas);
            canvas.restore();
        }
    }

    public static void fadeIn(View v, long delay) {
        v.setAlpha(0f);
        v.setTranslationY(dpf(v.getContext(), 16));
        v.animate().alpha(1f).translationY(0f).setStartDelay(delay).setDuration(380).start();
    }
}
