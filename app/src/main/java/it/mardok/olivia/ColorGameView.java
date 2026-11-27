package it.mardok.olivia;

import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Matrix;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.RectF;
import android.os.SystemClock;
import android.view.HapticFeedbackConstants;
import android.view.MotionEvent;
import android.view.View;

import java.util.Random;

/**
 * "Colora le parti": la figura in alto, quattro secchielli in basso.
 * Si trascina un secchiello sopra una zona: se il colore è quello giusto la zona si riempie.
 */
public class ColorGameView extends View {

    public interface Listener {
        void onProgress(int done, int total);

        void onMessage(String msg);

        void onComplete();
    }

    private final Figure fig;
    private final float[] progress, cx, cy;
    private final long[] fillStart;
    private final int total;
    private int done;
    private Listener listener;

    private final Paint grain;
    private final Paint fill = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint line = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint frame = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint label = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Matrix toFig = new Matrix(), toView = new Matrix();
    private final RectF figRect = new RectF();
    private final RectF r = new RectF();
    private final Path bucketBody = new Path();
    private final float[] pt = new float[2];

    private int dragging = -1;
    private float dragX, dragY;
    private long shakeStart = -10000;
    private long completeAt = -1;
    private final float[][] confetti = new float[40][5];

    public ColorGameView(Context c) {
        super(c);
        fig = Figure.get(c);
        int n = fig.items.size();
        progress = new float[n];
        cx = new float[n];
        cy = new float[n];
        fillStart = new long[n];
        total = fig.regionCount();
        grain = UI.grainPaint(c);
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
            f[4] = rnd.nextInt(4);
        }
    }

    public void setListener(Listener l) {
        listener = l;
        if (l != null) l.onProgress(done, total);
    }

    public void reset() {
        for (int i = 0; i < progress.length; i++) progress[i] = 0;
        done = 0;
        completeAt = -1;
        if (listener != null) listener.onProgress(0, total);
        invalidate();
    }

    private float bucketArea() {
        return UI.dpf(getContext(), 120);
    }

    @Override
    protected void onSizeChanged(int w, int h, int ow, int oh) {
        float pad = UI.dpf(getContext(), 18);
        float availW = w - pad * 2, availH = h - bucketArea() - pad * 2;
        float s = Math.min(availW / fig.width, availH / fig.height);
        float fw = fig.width * s, fh = fig.height * s;
        figRect.set((w - fw) / 2, pad + (availH - fh) / 2, (w + fw) / 2, pad + (availH + fh) / 2);
        toView.reset();
        toView.postScale(s, s);
        toView.postTranslate(figRect.left, figRect.top);
        toView.invert(toFig);
    }

    private float bucketX(int i) {
        float step = getWidth() / 4f;
        return step * (i + 0.5f);
    }

    private float bucketY() {
        return getHeight() - bucketArea() / 2f - UI.dpf(getContext(), 6);
    }

    @Override
    protected void onDraw(Canvas c) {
        long now = SystemClock.uptimeMillis();
        boolean animating = false;

        // figura (con tremolio se il colore è sbagliato)
        float shake = 0;
        long sd = now - shakeStart;
        if (sd < 350) {
            shake = (float) Math.sin(sd / 22.0) * UI.dpf(getContext(), 7) * (1 - sd / 350f);
            animating = true;
        }
        for (int i = 0; i < progress.length; i++) {
            if (progress[i] > 0 && progress[i] < 1) {
                progress[i] = Math.min(1f, (now - fillStart[i]) / 420f);
                animating = true;
            }
        }
        c.save();
        c.translate(shake, 0);
        // ombra piena del "cartoncino"
        float off = UI.dpf(getContext(), 7);
        fill.setColor(UI.INK);
        c.drawRect(figRect.left + off, figRect.top + off, figRect.right + off, figRect.bottom + off, fill);
        c.save();
        c.clipRect(figRect);
        c.concat(toView);
        fig.draw(c, progress, cx, cy, true);
        c.restore();
        c.drawRect(figRect, grain);
        c.drawRect(figRect, frame);
        c.restore();

        // secchielli
        for (int i = 0; i < 4; i++) {
            if (i == dragging) {
                drawBucket(c, bucketX(i), bucketY(), i, 0.35f);
            } else {
                drawBucket(c, bucketX(i), bucketY(), i, 1f);
            }
            c.drawText(UI.BUCKET_NAMES[i].toUpperCase(), bucketX(i), getHeight() - UI.dpf(getContext(), 4), label);
        }

        // secchiello trascinato + goccia nel punto di rilascio
        if (dragging >= 0) {
            fill.setColor(UI.BUCKETS[dragging]);
            float dr = UI.dpf(getContext(), 11);
            c.drawCircle(dragX, dragY, dr, fill);
            c.drawCircle(dragX, dragY, dr, line);
            drawBucket(c, dragX + UI.dpf(getContext(), 26), dragY - UI.dpf(getContext(), 62), dragging, 1f);
        }

        // coriandoli finali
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
                fill.setColor(UI.BUCKETS[(int) f[4]]);
                float a = UI.dpf(getContext(), 7);
                r.set(-a, -a * 1.6f, a, a * 1.6f);
                c.drawOval(r, fill);
                c.drawOval(r, line);
                c.restore();
            }
        }
        if (animating) postInvalidateOnAnimation();
    }

    private void drawBucket(Canvas c, float x, float y, int i, float alpha) {
        float u = UI.dpf(getContext(), 1);
        int a = (int) (alpha * 255);
        c.save();
        c.translate(x, y);
        // manico
        line.setAlpha(a);
        r.set(-26 * u, -50 * u, 26 * u, 2 * u);
        c.drawArc(r, 180, 180, false, line);
        // corpo
        bucketBody.reset();
        bucketBody.moveTo(-30 * u, -22 * u);
        bucketBody.lineTo(30 * u, -22 * u);
        bucketBody.lineTo(23 * u, 32 * u);
        bucketBody.lineTo(-23 * u, 32 * u);
        bucketBody.close();
        fill.setColor(UI.PAPER);
        fill.setAlpha(a);
        c.drawPath(bucketBody, fill);
        // vernice che cola
        fill.setColor(UI.BUCKETS[i]);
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
        if (y < getHeight() - bucketArea() - UI.dpf(getContext(), 10)) return -1;
        int i = (int) (x / (getWidth() / 4f));
        return Math.max(0, Math.min(3, i));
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

    private void drop(int bucket, float x, float y) {
        if (!figRect.contains(x, y)) return;
        pt[0] = x;
        pt[1] = y;
        toFig.mapPoints(pt);
        int idx = fig.regionAt(pt[0], pt[1]);
        if (idx < 0) return;
        if (progress[idx] > 0) {
            if (listener != null) listener.onMessage("Questo pezzo è già colorato ✓");
            return;
        }
        Figure.Item it = fig.items.get(idx);
        if (it.bucket != bucket) {
            shakeStart = SystemClock.uptimeMillis();
            performHapticFeedback(HapticFeedbackConstants.LONG_PRESS);
            if (listener != null) listener.onMessage("Mmh, qui ci vuole un altro colore!");
            invalidate();
            return;
        }
        cx[idx] = pt[0];
        cy[idx] = pt[1];
        fillStart[idx] = SystemClock.uptimeMillis();
        progress[idx] = 0.001f;
        done++;
        performHapticFeedback(HapticFeedbackConstants.VIRTUAL_KEY);
        if (listener != null) {
            listener.onProgress(done, total);
            listener.onMessage(done == total ? "Capolavoro!" : "Perfetto!");
        }
        if (done == total) {
            completeAt = SystemClock.uptimeMillis() + 300;
            if (listener != null) listener.onComplete();
        }
        invalidate();
    }
}
