package it.mardok.olivia;

import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.Rect;
import android.graphics.RectF;
import android.os.SystemClock;
import android.view.View;

import java.util.Random;

/** Mini video di 10 secondi: ritagli collage che entrano a tempo di musica, vinile che gira, titolo canzone. */
public class WinVideoView extends View {

    private static final float DURATION = 10f;
    private static final float BEAT = 60f / 132f;

    private final Bitmap bg, vinyl;
    private final Bitmap[] stickers;
    private final float[][] slots = {
            // x, y (frazioni dello schermo), rotazione, dimensione (frazione della larghezza), da dove entra
            {0.14f, 0.30f, -14, 0.26f, 0}, {0.86f, 0.28f, 12, 0.25f, 1}, {0.12f, 0.50f, 8, 0.24f, 0},
            {0.88f, 0.50f, -10, 0.24f, 1}, {0.20f, 0.06f, 10, 0.22f, 2}, {0.82f, 0.07f, -8, 0.22f, 2},
            {0.16f, 0.72f, -6, 0.26f, 3}, {0.84f, 0.74f, 9, 0.26f, 3}
    };
    private final float[][] petals = new float[22][4];
    private final String song, scoreLine;

    private final Paint bmpP = new Paint(Paint.ANTI_ALIAS_FLAG | Paint.FILTER_BITMAP_FLAG);
    private final Paint paper = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint ink = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint line = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint tape = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint title = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint small = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint petal = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint grain;
    private final RectF r = new RectF();
    private final Rect src = new Rect(), dst = new Rect();

    private long start;
    private boolean finished, stopped;
    private Runnable onFinished;

    public WinVideoView(Context c, String song, int score, int session) {
        super(c);
        this.song = song;
        this.scoreLine = "Sessione " + session + "  ·  " + score + " su 4";
        bg = BitmapFactory.decodeResource(getResources(), R.drawable.bg_rosa);
        vinyl = BitmapFactory.decodeResource(getResources(), R.drawable.st_vinile);
        Random rnd = new Random();
        int[] pool = Stickers.ALL.clone();
        for (int i = pool.length - 1; i > 0; i--) {
            int j = rnd.nextInt(i + 1);
            int t = pool[i];
            pool[i] = pool[j];
            pool[j] = t;
        }
        stickers = new Bitmap[slots.length];
        int k = 0;
        for (int i = 0; i < slots.length; i++) {
            if (pool[k] == R.drawable.st_vinile) k++;
            stickers[i] = BitmapFactory.decodeResource(getResources(), pool[k++]);
        }
        for (float[] p : petals) {
            p[0] = rnd.nextFloat();
            p[1] = rnd.nextFloat();
            p[2] = 0.05f + rnd.nextFloat() * 0.08f;
            p[3] = rnd.nextFloat() * 360f;
        }
        paper.setColor(UI.PAPER);
        ink.setColor(UI.INK);
        line.setColor(UI.INK);
        line.setStyle(Paint.Style.STROKE);
        line.setStrokeWidth(UI.dpf(c, 2.5f));
        tape.setColor(0xB3F5D45A);
        title.setColor(UI.INK);
        title.setTypeface(UI.display);
        title.setTextAlign(Paint.Align.CENTER);
        small.setColor(UI.INK);
        small.setTypeface(UI.sansBold);
        small.setTextAlign(Paint.Align.CENTER);
        petal.setColor(UI.PAPER);
        grain = UI.grainPaint(c);
    }

    public void setOnFinished(Runnable r) {
        onFinished = r;
    }

    public void restart() {
        start = SystemClock.uptimeMillis();
        finished = false;
        stopped = false;
        invalidate();
    }

    public void stop() {
        stopped = true;
    }

    private static float clamp(float v) {
        return Math.max(0f, Math.min(1f, v));
    }

    private static float easeOutBack(float x) {
        float c1 = 1.70158f, c3 = c1 + 1;
        float y = x - 1;
        return 1 + c3 * y * y * y + c1 * y * y;
    }

    private static float easeOut(float x) {
        float y = 1 - x;
        return 1 - y * y * y;
    }

    @Override
    protected void onDraw(Canvas c) {
        float w = getWidth(), h = getHeight();
        float t = Math.min(DURATION, (SystemClock.uptimeMillis() - start) / 1000f);
        float beat = (float) Math.pow(1 - ((t % BEAT) / BEAT), 3);

        // sfondo (center crop)
        float s = Math.max(w / bg.getWidth(), h / bg.getHeight());
        int sw = (int) (w / s), sh = (int) (h / s);
        src.set((bg.getWidth() - sw) / 2, (bg.getHeight() - sh) / 2, (bg.getWidth() + sw) / 2, (bg.getHeight() + sh) / 2);
        dst.set(0, 0, (int) w, (int) h);
        c.drawBitmap(bg, src, dst, bmpP);

        // petali che cadono
        for (float[] p : petals) {
            float y = ((p[1] + t * p[2]) % 1.1f) * h - h * 0.05f;
            float x = p[0] * w + (float) Math.sin(t * 1.5f + p[3]) * w * 0.03f;
            c.save();
            c.translate(x, y);
            c.rotate(p[3] + t * 60);
            r.set(-w * 0.012f, -w * 0.02f, w * 0.012f, w * 0.02f);
            c.drawOval(r, petal);
            c.drawOval(r, line);
            c.restore();
        }

        // vinile che gira
        float vt = clamp((t - 1.0f) / 0.8f);
        if (vt > 0) {
            float size = w * 0.5f * easeOutBack(vt) * (1 + 0.025f * beat);
            drawBitmap(c, vinyl, w * 0.5f, h * 0.37f, size, t * 140f);
        }

        // adesivi che entrano a tempo
        for (int i = 0; i < slots.length; i++) {
            float[] sl = slots[i];
            float st = clamp((t - 0.3f - i * BEAT * 0.5f) / 0.7f);
            if (st <= 0) continue;
            float e = easeOutBack(st);
            float tx = sl[0] * w, ty = sl[1] * h;
            float fx = tx, fy = ty;
            int from = (int) sl[4];
            if (from == 0) fx = -w * 0.3f;
            else if (from == 1) fx = w * 1.3f;
            else if (from == 2) fy = -h * 0.2f;
            else fy = h * 1.2f;
            float x = fx + (tx - fx) * e, y = fy + (ty - fy) * e;
            float rot = sl[2] + (float) Math.sin(t * 2.2f + i) * 5f;
            float size = w * sl[3] * (1 + 0.06f * beat);
            drawBitmap(c, stickers[i], x, y, size, rot);
        }

        // cartoncino "Hai vinto!"
        float ht = clamp(t / 0.7f);
        if (ht > 0) {
            c.save();
            c.translate(w * 0.5f, h * 0.15f);
            c.rotate(-4f);
            float sc = easeOutBack(ht);
            c.scale(sc, sc);
            title.setTextSize(w * 0.13f);
            small.setTextSize(w * 0.036f);
            float cw = w * 0.66f, ch = w * 0.27f;
            card(c, cw, ch, UI.CREAM);
            c.drawText("HAI VINTO!", 0, ch * 0.08f, title);
            c.drawText(scoreLine.toUpperCase(), 0, ch * 0.34f, small);
            c.restore();
        }

        // la canzone, battuta a macchina
        float ct = clamp((t - 2.4f) / 0.6f);
        if (ct > 0) {
            c.save();
            c.translate(w * 0.5f, h * 0.6f + (1 - easeOut(ct)) * h * 0.3f);
            c.rotate(2.5f);
            float cw = w * 0.84f, ch = w * 0.3f;
            card(c, cw, ch, UI.PAPER);
            small.setTextSize(w * 0.034f);
            c.drawText("LA TUA CANZONE DI OLIVIA", 0, -ch * 0.18f, small);
            int n = (int) Math.min(song.length(), Math.max(0, (t - 2.9f) / 0.07f));
            String shown = song.substring(0, n);
            if (n < song.length() && ((int) (t * 4)) % 2 == 0) shown += "|";
            title.setTextSize(fitSize(song, cw * 0.88f, w * 0.1f));
            // icona nota centrata sulla riga + titolo; la posizione non si sposta mentre si scrive
            float ts = title.getTextSize(), icon = ts * 0.95f, gap = ts * 0.22f;
            float startX = -(icon + gap + title.measureText(song)) / 2f;
            float base = ch * 0.24f;
            Paint.FontMetrics fm = title.getFontMetrics();
            Icons.draw(c, Icons.NOTE, startX + icon / 2f, base + fm.ascent * 0.72f / 2f, icon, UI.INK);
            title.setTextAlign(Paint.Align.LEFT);
            c.drawText(shown, startX + icon + gap, base, title);
            title.setTextAlign(Paint.Align.CENTER);
            c.restore();
        }

        // grana di carta su tutto
        c.drawRect(0, 0, w, h, grain);

        // barra di avanzamento del video
        float bh = UI.dpf(getContext(), 5);
        c.drawRect(0, h - bh, w, h, paper);
        c.drawRect(0, h - bh, w * (t / DURATION), h, ink);

        if (t >= DURATION) {
            if (!finished) {
                finished = true;
                if (onFinished != null) onFinished.run();
            }
        } else if (!stopped) {
            postInvalidateOnAnimation();
        }
    }

    private float fitSize(String s, float maxW, float size) {
        title.setTextSize(size);
        float tw = title.measureText(s) + size * 1.17f;
        return tw > maxW ? size * maxW / tw : size;
    }

    /** Cartoncino centrato in (0,0) con ombra piena, bordo nero e due pezzi di nastro adesivo. */
    private void card(Canvas c, float cw, float ch, int color) {
        float off = UI.dpf(getContext(), 6), rad = UI.dpf(getContext(), 14);
        r.set(-cw / 2 + off, -ch / 2 + off, cw / 2 + off, ch / 2 + off);
        c.drawRoundRect(r, rad, rad, ink);
        paper.setColor(color);
        r.set(-cw / 2, -ch / 2, cw / 2, ch / 2);
        c.drawRoundRect(r, rad, rad, paper);
        paper.setColor(UI.PAPER);
        c.drawRoundRect(r, rad, rad, line);
        float tw = cw * 0.16f, th = ch * 0.16f;
        c.save();
        c.translate(-cw / 2 + tw * 0.4f, -ch / 2);
        c.rotate(-35);
        c.drawRect(-tw / 2, -th / 2, tw / 2, th / 2, tape);
        c.restore();
        c.save();
        c.translate(cw / 2 - tw * 0.4f, -ch / 2);
        c.rotate(35);
        c.drawRect(-tw / 2, -th / 2, tw / 2, th / 2, tape);
        c.restore();
    }

    private void drawBitmap(Canvas c, Bitmap b, float cx, float cy, float size, float rot) {
        float sc = size / Math.max(b.getWidth(), b.getHeight());
        c.save();
        c.translate(cx, cy);
        c.rotate(rot);
        c.scale(sc, sc);
        c.drawBitmap(b, -b.getWidth() / 2f, -b.getHeight() / 2f, bmpP);
        c.restore();
    }
}
