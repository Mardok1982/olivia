package it.mardok.olivia;

import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Matrix;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.Rect;
import android.graphics.RectF;
import android.os.SystemClock;
import android.view.HapticFeedbackConstants;
import android.view.MotionEvent;
import android.view.View;

import java.io.BufferedReader;
import java.io.IOException;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.util.ArrayList;
import java.util.List;
import java.util.Random;

/**
 * "Colora le parti" sull'illustrazione (assets/colora, preparata da art/prep.py).
 * Si trascina un secchiello sopra un pezzo bianco: se il colore è giusto il pezzo si riempie
 * con i colori originali del disegno, partendo dal punto in cui lo si lascia.
 */
public class ColorGameView extends View {

    public interface Listener {
        void onProgress(int done, int total);

        void onMessage(String msg);

        void onComplete();
    }

    private static final long FILL_MS = 450;

    private Bitmap current;          // disegno con i pezzi già colorati
    private Bitmap full;             // disegno originale
    private byte[] labels;           // numero del pezzo per ogni pixel
    private int imgW, imgH;
    private int[] pieceBucket;       // indice 1..n
    private Rect[] pieceBox;
    private boolean[] filled;
    public int[] bucketColors = new int[0];
    public String[] bucketNames = new String[0];
    private int nb;                  // numero di secchielli
    private int total, done;
    private Listener listener;

    // pezzo che si sta riempiendo
    private Bitmap animLayer;
    private int animPiece = -1;
    private float animX, animY;
    private long animStart;
    private final Path clip = new Path();

    private final Paint bmpP = new Paint(Paint.ANTI_ALIAS_FLAG | Paint.FILTER_BITMAP_FLAG);
    private final Paint fill = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint line = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint frame = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint label = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Matrix toImg = new Matrix(), toView = new Matrix();
    private final RectF figRect = new RectF();
    private final RectF r = new RectF();
    private final Path bucketBody = new Path();
    private final float[] pt = new float[2];

    private int dragging = -1;
    private float dragX, dragY;
    private long shakeStart = -10000;
    private long completeAt = -1;
    private final float[][] confetti = new float[40][5];

    private final String dir;
    private String message = "Trascina un secchiello sul pezzo da colorare";
    private final Paint msgP = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint chip = new Paint(Paint.ANTI_ALIAS_FLAG);

    public ColorGameView(Context c, int image) {
        super(c);
        dir = "colora/" + image + "/";
        load(c);
        msgP.setColor(UI.INK);
        msgP.setTypeface(UI.sans);
        msgP.setTextSize(UI.dpf(c, 15));
        msgP.setTextAlign(Paint.Align.CENTER);
        chip.setColor(UI.PAPER);
        line.setStyle(Paint.Style.STROKE);
        line.setStrokeJoin(Paint.Join.ROUND);
        line.setStrokeCap(Paint.Cap.ROUND);
        line.setColor(UI.INK);
        line.setStrokeWidth(UI.dpf(c, 2.5f));
        frame.setStyle(Paint.Style.STROKE);
        frame.setColor(UI.INK);
        frame.setStrokeWidth(UI.dpf(c, 3f));
        label.setColor(UI.INK);
        label.setTypeface(UI.sansBold);
        label.setTextSize(UI.dpf(c, 12));
        label.setTextAlign(Paint.Align.CENTER);
        Random rnd = new Random();
        for (float[] f : confetti) {
            f[0] = rnd.nextFloat();
            f[1] = -rnd.nextFloat() * 0.6f;
            f[2] = 0.25f + rnd.nextFloat() * 0.35f;
            f[3] = rnd.nextFloat() * 360;
            f[4] = rnd.nextInt(7);
        }
    }

    private static Bitmap asset(Context c, String name, boolean mutable) {
        BitmapFactory.Options o = new BitmapFactory.Options();
        o.inPreferredConfig = Bitmap.Config.ARGB_8888;
        o.inMutable = mutable;
        o.inScaled = false;
        try (InputStream is = c.getAssets().open(name)) {
            return BitmapFactory.decodeStream(is, null, o);
        } catch (IOException e) {
            throw new RuntimeException(e);
        }
    }

    private void load(Context c) {
        List<int[]> pieces = new ArrayList<>();
        List<Integer> cols = new ArrayList<>();
        List<String> names = new ArrayList<>();
        try (BufferedReader br = new BufferedReader(new InputStreamReader(
                c.getAssets().open(dir + "pezzi.txt"), "UTF-8"))) {
            String ln;
            while ((ln = br.readLine()) != null) {
                String[] p = ln.trim().split("\\|");
                if (p[0].equals("C")) {
                    cols.add(Color.parseColor(p[1]));
                    names.add(p[2]);
                } else if (p[0].equals("P")) {
                    pieces.add(new int[]{Integer.parseInt(p[1]), Integer.parseInt(p[2])});
                }
            }
        } catch (IOException e) {
            throw new RuntimeException(e);
        }
        nb = cols.size();
        bucketColors = new int[nb];
        bucketNames = new String[nb];
        for (int i = 0; i < nb; i++) {
            bucketColors[i] = cols.get(i);
            bucketNames[i] = names.get(i);
        }
        total = pieces.size();
        pieceBucket = new int[total + 1];
        for (int[] p : pieces) pieceBucket[p[0]] = p[1];

        full = asset(c, dir + "full.webp", false);
        current = asset(c, dir + "base.webp", true);
        imgW = full.getWidth();
        imgH = full.getHeight();
        Bitmap lb = asset(c, dir + "label.png", false);
        int[] px = new int[imgW * imgH];
        lb.getPixels(px, 0, imgW, 0, 0, imgW, imgH);
        lb.recycle();
        labels = new byte[px.length];
        int[] minX = new int[total + 1], minY = new int[total + 1], maxX = new int[total + 1], maxY = new int[total + 1];
        for (int i = 0; i <= total; i++) {
            minX[i] = minY[i] = Integer.MAX_VALUE;
            maxX[i] = maxY[i] = -1;
        }
        for (int y = 0, i = 0; y < imgH; y++) {
            for (int x = 0; x < imgW; x++, i++) {
                int id = (px[i] >> 16) & 0xFF;
                if (id > total) id = 0;
                labels[i] = (byte) id;
                if (id > 0) {
                    if (x < minX[id]) minX[id] = x;
                    if (x > maxX[id]) maxX[id] = x;
                    if (y < minY[id]) minY[id] = y;
                    if (y > maxY[id]) maxY[id] = y;
                }
            }
        }
        pieceBox = new Rect[total + 1];
        for (int i = 1; i <= total; i++) {
            pieceBox[i] = maxX[i] < 0 ? new Rect(0, 0, 1, 1) : new Rect(minX[i], minY[i], maxX[i] + 1, maxY[i] + 1);
        }
        filled = new boolean[total + 1];
    }

    public void setListener(Listener l) {
        listener = l;
        if (l != null) l.onProgress(done, total);
    }

    private void say(String m) {
        setMessage(m);
    }

    /** Messaggio d'aiuto, scritto sotto il disegno. */
    public void setMessage(String m) {
        message = m;
        invalidate();
    }

    private float msgArea() {
        return UI.dpf(getContext(), 40);
    }

    public void reset() {
        current = asset(getContext(), dir + "base.webp", true);
        filled = new boolean[total + 1];
        done = 0;
        completeAt = -1;
        animPiece = -1;
        if (listener != null) listener.onProgress(0, total);
        invalidate();
    }

    private static final int PER_ROW = 4;

    private int rows() {
        return (nb + PER_ROW - 1) / PER_ROW;
    }

    private float rowH() {
        return UI.dpf(getContext(), 92);
    }

    private float bucketArea() {
        return rowH() * rows() + UI.dpf(getContext(), 8);
    }

    @Override
    protected void onSizeChanged(int w, int h, int ow, int oh) {
        float pad = UI.dpf(getContext(), 14);
        float availW = w - pad * 2, availH = h - bucketArea() - msgArea() - pad * 2;
        float s = Math.min(availW / imgW, availH / imgH);
        float fw = imgW * s, fh = imgH * s;
        figRect.set((w - fw) / 2, pad + (availH - fh) / 2, (w + fw) / 2, pad + (availH + fh) / 2);
        toView.reset();
        toView.postScale(s, s);
        toView.postTranslate(figRect.left, figRect.top);
        toView.invert(toImg);
    }

    private int rowOf(int i) {
        return i / PER_ROW;
    }

    private int inRow(int r) {
        return Math.min(PER_ROW, nb - r * PER_ROW);
    }

    private float bucketX(int i) {
        int r = rowOf(i), n = inRow(r);
        float step = getWidth() / (float) PER_ROW;
        float start = (getWidth() - step * n) / 2f;
        return start + step * (i - r * PER_ROW + 0.5f);
    }

    /** Centro del secchiello (la scritta va sotto). */
    private float bucketY(int i) {
        float top = getHeight() - bucketArea();
        return top + rowH() * rowOf(i) + rowH() * 0.42f;
    }

    @Override
    protected void onDraw(Canvas c) {
        long now = SystemClock.uptimeMillis();
        boolean animating = false;
        float shake = 0;
        long sd = now - shakeStart;
        if (sd < 350) {
            shake = (float) Math.sin(sd / 22.0) * UI.dpf(getContext(), 7) * (1 - sd / 350f);
            animating = true;
        }

        c.save();
        c.translate(shake, 0);
        float off = UI.dpf(getContext(), 7);
        fill.setColor(UI.INK);
        c.drawRect(figRect.left + off, figRect.top + off, figRect.right + off, figRect.bottom + off, fill);
        c.save();
        c.concat(toView);
        c.drawBitmap(current, 0, 0, bmpP);
        if (animPiece > 0 && animLayer != null) {
            float p = Math.min(1f, (now - animStart) / (float) FILL_MS);
            Rect b = pieceBox[animPiece];
            float maxR = (float) Math.hypot(Math.max(animX - b.left, b.right - animX), Math.max(animY - b.top, b.bottom - animY));
            clip.reset();
            clip.addCircle(animX, animY, Math.max(1f, maxR * p), Path.Direction.CW);
            c.save();
            c.clipPath(clip);
            c.drawBitmap(animLayer, b.left, b.top, bmpP);
            c.restore();
            if (p >= 1f) commitAnim();
            else animating = true;
        }
        c.restore();
        c.drawRect(figRect, frame);
        c.restore();

        // messaggio su un cartoncino, appena sotto il bordo del disegno
        if (message != null && !message.isEmpty()) {
            float size = UI.dpf(getContext(), 15);
            msgP.setTextSize(size);
            float maxW = getWidth() - UI.dpf(getContext(), 24);
            while (msgP.measureText(message) > maxW - UI.dpf(getContext(), 24) && size > UI.dpf(getContext(), 11)) {
                size -= 1;
                msgP.setTextSize(size);
            }
            float tw = msgP.measureText(message) + UI.dpf(getContext(), 24);
            float cy = figRect.bottom + UI.dpf(getContext(), 8) + msgArea() / 2f;
            float hh = UI.dpf(getContext(), 15);
            r.set(getWidth() / 2f - tw / 2, cy - hh, getWidth() / 2f + tw / 2, cy + hh);
            c.drawRoundRect(r, hh, hh, chip);
            c.drawRoundRect(r, hh, hh, line);
            Paint.FontMetrics fm = msgP.getFontMetrics();
            c.drawText(message, getWidth() / 2f, cy - (fm.ascent + fm.descent) / 2f, msgP);
        }

        for (int i = 0; i < nb; i++) {
            drawBucket(c, bucketX(i), bucketY(i), i, i == dragging ? 0.35f : 1f, 0.78f);
            c.drawText(bucketNames[i].toUpperCase(), bucketX(i), bucketY(i) + UI.dpf(getContext(), 42), label);
        }

        if (dragging >= 0) {
            fill.setColor(bucketColors[dragging]);
            float dr = UI.dpf(getContext(), 11);
            c.drawCircle(dragX, dragY, dr, fill);
            c.drawCircle(dragX, dragY, dr, line);
            drawBucket(c, dragX + UI.dpf(getContext(), 26), dragY - UI.dpf(getContext(), 62), dragging, 1f, 1f);
        }

        if (completeAt > 0) {
            float t = (now - completeAt) / 1000f;
            for (float[] f : confetti) {
                float y = (f[1] + t * f[2]) * getHeight();
                if (y > getHeight() + 40) continue;
                animating = true;
                float x = f[0] * getWidth() + (float) Math.sin(t * 3 + f[3]) * UI.dpf(getContext(), 14);
                c.save();
                c.translate(x, y);
                c.rotate(f[3] + t * 200);
                fill.setColor(bucketColors[(int) f[4] % Math.max(1, nb)]);
                float a = UI.dpf(getContext(), 7);
                r.set(-a, -a * 1.6f, a, a * 1.6f);
                c.drawOval(r, fill);
                c.drawOval(r, line);
                c.restore();
            }
        }
        if (animating) postInvalidateOnAnimation();
    }

    /** Prepara il livello col pezzo colorato (solo i suoi pixel, presi dall'originale). */
    private void startAnim(int id, float x, float y) {
        if (animPiece > 0) commitAnim();
        Rect b = pieceBox[id];
        int w = b.width(), h = b.height();
        int[] src = new int[w * h];
        full.getPixels(src, 0, w, b.left, b.top, w, h);
        for (int yy = 0; yy < h; yy++) {
            int row = (b.top + yy) * imgW + b.left;
            for (int xx = 0; xx < w; xx++) {
                if ((labels[row + xx] & 0xFF) != id) src[yy * w + xx] = 0;
            }
        }
        animLayer = Bitmap.createBitmap(src, w, h, Bitmap.Config.ARGB_8888);
        animPiece = id;
        animX = x;
        animY = y;
        animStart = SystemClock.uptimeMillis();
    }

    /** Copia definitivamente il pezzo nel disegno corrente. */
    private void commitAnim() {
        if (animPiece <= 0) return;
        int id = animPiece;
        Rect b = pieceBox[id];
        int w = b.width(), h = b.height();
        int[] src = new int[w * h], dst = new int[w * h];
        full.getPixels(src, 0, w, b.left, b.top, w, h);
        current.getPixels(dst, 0, w, b.left, b.top, w, h);
        for (int yy = 0; yy < h; yy++) {
            int row = (b.top + yy) * imgW + b.left;
            for (int xx = 0; xx < w; xx++) {
                if ((labels[row + xx] & 0xFF) == id) dst[yy * w + xx] = src[yy * w + xx];
            }
        }
        current.setPixels(dst, 0, w, b.left, b.top, w, h);
        animPiece = -1;
        if (animLayer != null) {
            animLayer.recycle();
            animLayer = null;
        }
    }

    private void drawBucket(Canvas c, float x, float y, int i, float alpha, float scale) {
        float u = UI.dpf(getContext(), 1) * scale;
        int a = (int) (alpha * 255);
        c.save();
        c.translate(x, y);
        line.setAlpha(a);
        r.set(-26 * u, -50 * u, 26 * u, 2 * u);
        c.drawArc(r, 180, 180, false, line);
        bucketBody.reset();
        bucketBody.moveTo(-30 * u, -22 * u);
        bucketBody.lineTo(30 * u, -22 * u);
        bucketBody.lineTo(23 * u, 32 * u);
        bucketBody.lineTo(-23 * u, 32 * u);
        bucketBody.close();
        fill.setColor(UI.PAPER);
        fill.setAlpha(a);
        c.drawPath(bucketBody, fill);
        fill.setColor(bucketColors[i]);
        fill.setAlpha(a);
        c.save();
        c.clipPath(bucketBody);
        c.drawRect(-32 * u, -24 * u, 32 * u, -8 * u, fill);
        c.drawCircle(-12 * u, -6 * u, 7 * u, fill);
        c.drawCircle(10 * u, -4 * u, 9 * u, fill);
        c.restore();
        c.drawPath(bucketBody, line);
        r.set(-30 * u, -28 * u, 30 * u, -16 * u);
        c.drawOval(r, fill);
        c.drawOval(r, line);
        line.setAlpha(255);
        fill.setAlpha(255);
        c.restore();
    }

    private int bucketAt(float x, float y) {
        float top = getHeight() - bucketArea();
        if (y < top - UI.dpf(getContext(), 6)) return -1;
        int r = Math.max(0, Math.min(rows() - 1, (int) ((y - top) / rowH())));
        int best = -1;
        float bestD = Float.MAX_VALUE;
        for (int i = r * PER_ROW; i < r * PER_ROW + inRow(r); i++) {
            float d = Math.abs(bucketX(i) - x);
            if (d < bestD) {
                bestD = d;
                best = i;
            }
        }
        return bestD < getWidth() / (float) PER_ROW * 0.6f ? best : -1;
    }

    @Override
    public boolean onTouchEvent(MotionEvent e) {
        switch (e.getActionMasked()) {
            case MotionEvent.ACTION_DOWN:
                dragging = bucketAt(e.getX(), e.getY());
                if (dragging < 0) return false;
                dragX = e.getX();
                dragY = e.getY();
                getParent().requestDisallowInterceptTouchEvent(true);
                invalidate();
                return true;
            case MotionEvent.ACTION_MOVE:
                dragX = e.getX();
                dragY = e.getY();
                invalidate();
                return true;
            case MotionEvent.ACTION_UP:
                if (dragging >= 0) drop(dragging, e.getX(), e.getY());
                dragging = -1;
                invalidate();
                return true;
            case MotionEvent.ACTION_CANCEL:
                dragging = -1;
                invalidate();
                return true;
        }
        return super.onTouchEvent(e);
    }

    /** Pezzo sotto il punto; se si cade su una linea nera cerca il pezzo più vicino entro pochi pixel. */
    private int pieceAt(int x, int y) {
        int rad = Math.max(3, (int) (imgW * 0.012f));
        int best = 0;
        int bestD = Integer.MAX_VALUE;
        for (int dy = -rad; dy <= rad; dy++) {
            for (int dx = -rad; dx <= rad; dx++) {
                int xx = x + dx, yy = y + dy;
                if (xx < 0 || yy < 0 || xx >= imgW || yy >= imgH) continue;
                int id = labels[yy * imgW + xx] & 0xFF;
                int d = dx * dx + dy * dy;
                if (id > 0 && d < bestD) {
                    bestD = d;
                    best = id;
                }
            }
        }
        return best;
    }

    private void drop(int bucket, float x, float y) {
        if (!figRect.contains(x, y)) return;
        pt[0] = x;
        pt[1] = y;
        toImg.mapPoints(pt);
        int id = pieceAt((int) pt[0], (int) pt[1]);
        if (id <= 0) {
            say("Lascia il colore su un pezzo del disegno");
            return;
        }
        if (filled[id]) {
            say("Questo pezzo è già colorato");
            return;
        }
        if (pieceBucket[id] != bucket) {
            shakeStart = SystemClock.uptimeMillis();
            performHapticFeedback(HapticFeedbackConstants.LONG_PRESS);
            say("Mmh, qui ci vuole un altro colore!");
            invalidate();
            return;
        }
        filled[id] = true;
        startAnim(id, pt[0], pt[1]);
        done++;
        performHapticFeedback(HapticFeedbackConstants.VIRTUAL_KEY);
        say(done == total ? "Capolavoro! Il disegno è completo" : "Perfetto! Pezzi colorati: " + done + " su " + total);
        if (listener != null) {
            listener.onProgress(done, total);

        }
        if (done == total) {
            completeAt = SystemClock.uptimeMillis() + 300;
            if (listener != null) listener.onComplete();
        }
        invalidate();
    }
}
