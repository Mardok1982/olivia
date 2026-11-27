package it.mardok.olivia;

import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.Matrix;
import android.graphics.Paint;
import android.graphics.RectF;
import android.view.MotionEvent;
import android.view.View;

import java.util.ArrayList;
import java.util.List;

/**
 * Tavolo del collage: la figura colorata al centro e gli adesivi sopra.
 * Un dito sposta, due dita ruotano e ingrandiscono, trascinando nel cestino si toglie.
 */
public class CollageView extends View {

    static class Item {
        Bitmap bmp;
        float x, y, scale, rot;
    }

    private final Figure fig;
    private final List<Item> items = new ArrayList<>();
    private final Paint bmpP = new Paint(Paint.ANTI_ALIAS_FLAG | Paint.FILTER_BITMAP_FLAG);
    private final Paint fill = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint frame = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint grain;
    private final RectF figRect = new RectF();
    private final RectF r = new RectF();
    private final Matrix toView = new Matrix();
    private final Matrix inv = new Matrix();
    private final float[] pt = new float[2];

    private Item active;
    private boolean external, overTrash, hideUi;
    private float lastX, lastY;
    private float startDist, startAngle, startScale, startRot;
    private int secondId = -1;

    public CollageView(Context c) {
        super(c);
        fig = Figure.get(c);
        grain = UI.grainPaint(c);
        frame.setStyle(Paint.Style.STROKE);
        frame.setStrokeWidth(UI.dpf(c, 3f));
        frame.setColor(UI.INK);
    }

    @Override
    protected void onSizeChanged(int w, int h, int ow, int oh) {
        float pad = UI.dpf(getContext(), 14);
        float s = Math.min((w - pad * 2) / fig.width, (h - pad * 2) / fig.height);
        float fw = fig.width * s, fh = fig.height * s;
        figRect.set((w - fw) / 2, (h - fh) / 2, (w + fw) / 2, (h + fh) / 2);
        toView.reset();
        toView.postScale(s, s);
        toView.postTranslate(figRect.left, figRect.top);
    }

    public void clear() {
        items.clear();
        invalidate();
    }

    public boolean isEmpty() {
        return items.isEmpty();
    }

    private float defaultScale(Bitmap b) {
        return figRect.width() * 0.3f / Math.max(b.getWidth(), b.getHeight());
    }

    private float trashR() {
        return UI.dpf(getContext(), 30);
    }

    private float trashX() {
        return getWidth() - UI.dpf(getContext(), 46);
    }

    private float trashY() {
        return getHeight() - UI.dpf(getContext(), 46);
    }

    // ------------------------------------------------------------------ adesivi trascinati dal vassoio

    public void startExternal(Bitmap b, float x, float y) {
        Item it = new Item();
        it.bmp = b;
        it.x = x;
        it.y = y;
        it.scale = defaultScale(b);
        it.rot = (float) (Math.random() * 24 - 12);
        items.add(it);
        active = it;
        external = true;
        invalidate();
    }

    public void moveExternal(float x, float y) {
        if (!external || active == null) return;
        active.x = x;
        active.y = y;
        invalidate();
    }

    public void endExternal(float x, float y) {
        if (!external || active == null) return;
        if (x < 0 || y < 0 || x > getWidth() || y > getHeight()) items.remove(active);
        active = null;
        external = false;
        invalidate();
    }

    // ------------------------------------------------------------------ disegno

    @Override
    protected void onDraw(Canvas c) {
        drawScene(c);
        if (!hideUi && active != null && !external) {
            // cestino visibile durante lo spostamento
            fill.setColor(overTrash ? UI.RED : UI.PAPER);
            c.drawCircle(trashX(), trashY(), trashR() * (overTrash ? 1.2f : 1f), fill);
            c.drawCircle(trashX(), trashY(), trashR() * (overTrash ? 1.2f : 1f), frame);
            float u = UI.dpf(getContext(), 1);
            r.set(trashX() - 11 * u, trashY() - 8 * u, trashX() + 11 * u, trashY() + 14 * u);
            c.drawRect(r, frame);
            c.drawLine(trashX() - 15 * u, trashY() - 12 * u, trashX() + 15 * u, trashY() - 12 * u, frame);
            c.drawLine(trashX() - 4 * u, trashY() - 16 * u, trashX() + 4 * u, trashY() - 16 * u, frame);
        }
    }

    private void drawScene(Canvas c) {
        float off = UI.dpf(getContext(), 7);
        fill.setColor(UI.INK);
        c.drawRect(figRect.left + off, figRect.top + off, figRect.right + off, figRect.bottom + off, fill);
        c.save();
        c.clipRect(figRect);
        c.concat(toView);
        fig.draw(c, null, null, null, false);
        c.restore();
        c.drawRect(figRect, grain);
        c.drawRect(figRect, frame);
        for (Item it : items) {
            c.save();
            c.translate(it.x, it.y);
            c.rotate(it.rot);
            c.scale(it.scale, it.scale);
            c.drawBitmap(it.bmp, -it.bmp.getWidth() / 2f, -it.bmp.getHeight() / 2f, bmpP);
            c.restore();
        }
    }

    /** Immagine del collage (solo il cartoncino con la figura e gli adesivi). */
    public Bitmap snapshot() {
        Bitmap b = Bitmap.createBitmap(getWidth(), getHeight(), Bitmap.Config.ARGB_8888);
        Canvas c = new Canvas(b);
        c.drawColor(UI.CREAM);
        hideUi = true;
        drawScene(c);
        hideUi = false;
        return b;
    }

    // ------------------------------------------------------------------ tocco

    private Item hit(float x, float y) {
        for (int i = items.size() - 1; i >= 0; i--) {
            Item it = items.get(i);
            inv.reset();
            inv.postTranslate(-it.x, -it.y);
            inv.postRotate(-it.rot);
            inv.postScale(1 / it.scale, 1 / it.scale);
            pt[0] = x;
            pt[1] = y;
            inv.mapPoints(pt);
            float hw = it.bmp.getWidth() / 2f, hh = it.bmp.getHeight() / 2f;
            if (pt[0] > -hw && pt[0] < hw && pt[1] > -hh && pt[1] < hh) {
                int px = (int) (pt[0] + hw), py = (int) (pt[1] + hh);
                if (px >= 0 && py >= 0 && px < it.bmp.getWidth() && py < it.bmp.getHeight()
                        && (it.bmp.getPixel(px, py) >>> 24) > 30) {
                    return it;
                }
            }
        }
        return null;
    }

    @Override
    public boolean onTouchEvent(MotionEvent e) {
        if (external) return true;
        switch (e.getActionMasked()) {
            case MotionEvent.ACTION_DOWN:
                active = hit(e.getX(), e.getY());
                if (active == null) return false;
                items.remove(active);
                items.add(active);
                lastX = e.getX();
                lastY = e.getY();
                overTrash = false;
                getParent().requestDisallowInterceptTouchEvent(true);
                invalidate();
                return true;
            case MotionEvent.ACTION_POINTER_DOWN:
                if (active != null && e.getPointerCount() == 2) {
                    secondId = e.getPointerId(e.getActionIndex());
                    startDist = dist(e);
                    startAngle = angle(e);
                    startScale = active.scale;
                    startRot = active.rot;
                }
                return true;
            case MotionEvent.ACTION_MOVE:
                if (active == null) return true;
                if (e.getPointerCount() >= 2 && secondId != -1 && startDist > 0) {
                    active.scale = Math.max(0.05f, Math.min(4f, startScale * dist(e) / startDist));
                    active.rot = startRot + angle(e) - startAngle;
                } else {
                    active.x += e.getX() - lastX;
                    active.y += e.getY() - lastY;
                    lastX = e.getX();
                    lastY = e.getY();
                    float dx = e.getX() - trashX(), dy = e.getY() - trashY();
                    overTrash = dx * dx + dy * dy < trashR() * trashR() * 2.2f;
                }
                invalidate();
                return true;
            case MotionEvent.ACTION_POINTER_UP:
                secondId = -1;
                int keep = e.getActionIndex() == 0 ? 1 : 0;
                lastX = e.getX(keep);
                lastY = e.getY(keep);
                return true;
            case MotionEvent.ACTION_UP:
            case MotionEvent.ACTION_CANCEL:
                if (active != null && overTrash) items.remove(active);
                active = null;
                overTrash = false;
                secondId = -1;
                invalidate();
                return true;
        }
        return super.onTouchEvent(e);
    }

    private static float dist(MotionEvent e) {
        float dx = e.getX(0) - e.getX(1), dy = e.getY(0) - e.getY(1);
        return (float) Math.sqrt(dx * dx + dy * dy);
    }

    private static float angle(MotionEvent e) {
        return (float) Math.toDegrees(Math.atan2(e.getY(1) - e.getY(0), e.getX(1) - e.getX(0)));
    }
}
