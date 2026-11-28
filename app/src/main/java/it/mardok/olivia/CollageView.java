package it.mardok.olivia;

import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Canvas;
import android.graphics.Matrix;
import android.graphics.Paint;
import android.graphics.RectF;
import android.view.MotionEvent;
import android.view.View;

import java.io.BufferedReader;
import java.io.IOException;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * Collage sull'illustrazione (assets/collage, preparata da art/prep.py).
 * Luna e nuvole stanno DIETRO la ragazza, occhiali e braccialetto DAVANTI.
 * Un dito sposta, due dita ruotano e ingrandiscono, trascinando nel cestino si toglie (e torna nel vassoio).
 * In alto si può scrivere un nome con un font tipo firma.
 */
public class CollageView extends View {

    /** Un oggetto del vassoio. */
    public static class Kind {
        public String name;
        public Bitmap bmp;
        public boolean front;
        float startX, startY;
        boolean startPlaced;
    }

    static class Item {
        Kind kind;
        float x, y, scale = 1f, rot;   // coordinate dell'immagine
    }

    public final Map<String, Kind> kinds = new LinkedHashMap<>();
    private final List<Item> items = new ArrayList<>();
    private final Bitmap sky, girl;
    private final int imgW, imgH;

    private final Paint bmpP = new Paint(Paint.ANTI_ALIAS_FLAG | Paint.FILTER_BITMAP_FLAG);
    private final Paint fill = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint frame = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final RectF figRect = new RectF();
    private final RectF r = new RectF();
    private final Matrix toView = new Matrix(), toImg = new Matrix(), inv = new Matrix();
    private final float[] pt = new float[2];
    private float viewScale = 1f;

    private Item active;
    private boolean overTrash;
    private float lastX, lastY;
    private float startDist, startAngle, startScale, startRot;
    private int secondId = -1;

    public CollageView(Context c, int image) {
        super(c);
        sky = asset(c, "collage/" + image + "/sfondo.webp");
        girl = asset(c, "collage/" + image + "/figura.webp");
        imgW = sky.getWidth();
        imgH = sky.getHeight();
        try (BufferedReader br = new BufferedReader(new InputStreamReader(
                c.getAssets().open("collage/" + image + "/oggetti.txt"), "UTF-8"))) {
            String ln;
            while ((ln = br.readLine()) != null) {
                if (ln.startsWith("#") || ln.trim().isEmpty()) continue;
                String[] p = ln.trim().split("\\|");
                Kind k = new Kind();
                k.name = p[0];
                k.startX = Float.parseFloat(p[1]);
                k.startY = Float.parseFloat(p[2]);
                k.front = p[3].equals("1");
                k.startPlaced = p[4].equals("1");
                k.bmp = asset(c, "collage/" + image + "/" + k.name + ".webp");
                kinds.put(k.name, k);
            }
        } catch (IOException e) {
            throw new RuntimeException(e);
        }
        frame.setStyle(Paint.Style.STROKE);
        frame.setStrokeWidth(UI.dpf(c, 3f));
        frame.setColor(UI.INK);
        reset();
    }

    static Bitmap asset(Context c, String name) {
        BitmapFactory.Options o = new BitmapFactory.Options();
        o.inPreferredConfig = Bitmap.Config.ARGB_8888;
        o.inScaled = false;
        try (InputStream is = c.getAssets().open(name)) {
            return BitmapFactory.decodeStream(is, null, o);
        } catch (IOException e) {
            throw new RuntimeException(e);
        }
    }

    /** Torna alla scena di partenza: solo cielo e ragazza, tutti gli oggetti nel vassoio. */
    public void reset() {
        items.clear();
        for (Kind k : kinds.values()) {
            if (!k.startPlaced) continue;
            Item it = new Item();
            it.kind = k;
            it.x = k.startX;
            it.y = k.startY;
            items.add(it);
        }
        invalidate();
        changed();
    }

    @Override
    protected void onSizeChanged(int w, int h, int ow, int oh) {
        float pad = UI.dpf(getContext(), 12);
        float s = Math.min((w - pad * 2) / imgW, (h - pad * 2) / imgH);
        viewScale = s;
        float fw = imgW * s, fh = imgH * s;
        figRect.set((w - fw) / 2, (h - fh) / 2, (w + fw) / 2, (h + fh) / 2);
        toView.reset();
        toView.postScale(s, s);
        toView.postTranslate(figRect.left, figRect.top);
        toView.invert(toImg);
    }

    private void toImage(float vx, float vy) {
        pt[0] = vx;
        pt[1] = vy;
        toImg.mapPoints(pt);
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

    // ------------------------------------------------------------------ oggetti posati dal vassoio

    private Runnable onChange;
    private String name = "";
    private android.graphics.Typeface signFont;
    private final Paint nameP = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint nameShadow = new Paint(Paint.ANTI_ALIAS_FLAG);

    public void setOnChange(Runnable r) {
        onChange = r;
    }

    private void changed() {
        if (onChange != null) onChange.run();
    }

    /** Scala da coordinate dell'immagine a pixel dello schermo. */
    public float displayScale() {
        return viewScale;
    }

    public boolean isPlaced(String kindName) {
        for (Item it : items) if (it.kind.name.equals(kindName)) return true;
        return false;
    }

    /** Posa un oggetto nel punto (vx, vy) della view. */
    public void addAt(Kind k, float vx, float vy) {
        Item it = new Item();
        it.kind = k;
        toImage(vx, vy);
        it.x = Math.max(0, Math.min(imgW, pt[0]));
        it.y = Math.max(0, Math.min(imgH, pt[1]));
        items.add(it);
        invalidate();
        changed();
    }

    public void setName(String n) {
        name = n == null ? "" : n.trim();
        invalidate();
    }

    /** Il nome in alto, con il font tipo firma (assets/fonts/firma.ttf). */
    private void drawName(Canvas c) {
        if (name.isEmpty()) return;
        if (signFont == null) {
            signFont = android.graphics.Typeface.createFromAsset(getContext().getAssets(), "fonts/firma.ttf");
            nameP.setTypeface(signFont);
            nameP.setColor(UI.INK);
            nameP.setTextAlign(Paint.Align.CENTER);
            nameShadow.setTypeface(signFont);
            nameShadow.setColor(UI.PAPER);
            nameShadow.setTextAlign(Paint.Align.CENTER);
        }
        float size = imgH * 0.1f;
        nameP.setTextSize(size);
        float tw = nameP.measureText(name);
        if (tw > imgW * 0.8f) size *= imgW * 0.8f / tw;
        nameP.setTextSize(size);
        nameShadow.setTextSize(size);
        float y = imgH * 0.115f;
        c.drawText(name, imgW / 2f + size * 0.03f, y + size * 0.04f, nameShadow);
        c.drawText(name, imgW / 2f, y, nameP);
    }

    // ------------------------------------------------------------------ disegno

    @Override
    protected void onDraw(Canvas c) {
        float off = UI.dpf(getContext(), 7);
        fill.setColor(UI.INK);
        c.drawRect(figRect.left + off, figRect.top + off, figRect.right + off, figRect.bottom + off, fill);
        drawScene(c);
        c.drawRect(figRect, frame);
        if (active != null) {
            float rr = trashR() * (overTrash ? 1.2f : 1f);
            fill.setColor(overTrash ? UI.RED : UI.PAPER);
            c.drawCircle(trashX(), trashY(), rr, fill);
            c.drawCircle(trashX(), trashY(), rr, frame);
            float u = UI.dpf(getContext(), 1);
            r.set(trashX() - 11 * u, trashY() - 8 * u, trashX() + 11 * u, trashY() + 14 * u);
            c.drawRect(r, frame);
            c.drawLine(trashX() - 15 * u, trashY() - 12 * u, trashX() + 15 * u, trashY() - 12 * u, frame);
            c.drawLine(trashX() - 4 * u, trashY() - 16 * u, trashX() + 4 * u, trashY() - 16 * u, frame);
        }
    }

    private void drawScene(Canvas c) {
        c.save();
        c.clipRect(figRect);
        c.concat(toView);
        c.drawBitmap(sky, 0, 0, bmpP);
        for (Item it : items) if (!it.kind.front) drawItem(c, it);
        c.drawBitmap(girl, 0, 0, bmpP);
        for (Item it : items) if (it.kind.front) drawItem(c, it);
        drawName(c);
        c.restore();
    }

    private void drawItem(Canvas c, Item it) {
        Bitmap b = it.kind.bmp;
        c.save();
        c.translate(it.x, it.y);
        c.rotate(it.rot);
        c.scale(it.scale, it.scale);
        c.drawBitmap(b, -b.getWidth() / 2f, -b.getHeight() / 2f, bmpP);
        c.restore();
    }

    /** Immagine del collage alla risoluzione dell'illustrazione. */
    public Bitmap snapshot() {
        Bitmap b = Bitmap.createBitmap(imgW, imgH, Bitmap.Config.ARGB_8888);
        Canvas c = new Canvas(b);
        c.drawBitmap(sky, 0, 0, bmpP);
        for (Item it : items) if (!it.kind.front) drawItem(c, it);
        c.drawBitmap(girl, 0, 0, bmpP);
        for (Item it : items) if (it.kind.front) drawItem(c, it);
        drawName(c);
        return b;
    }

    // ------------------------------------------------------------------ tocco

    private boolean hitItem(Item it, float x, float y) {
        Bitmap b = it.kind.bmp;
        inv.reset();
        inv.postTranslate(-it.x, -it.y);
        inv.postRotate(-it.rot);
        inv.postScale(1 / it.scale, 1 / it.scale);
        float[] q = {x, y};
        inv.mapPoints(q);
        float hw = b.getWidth() / 2f, hh = b.getHeight() / 2f;
        if (q[0] <= -hw || q[0] >= hw || q[1] <= -hh || q[1] >= hh) return false;
        int px = (int) (q[0] + hw), py = (int) (q[1] + hh);
        return px >= 0 && py >= 0 && px < b.getWidth() && py < b.getHeight() && (b.getPixel(px, py) >>> 24) > 30;
    }

    private Item hit(float vx, float vy) {
        toImage(vx, vy);
        float x = pt[0], y = pt[1];
        for (int i = items.size() - 1; i >= 0; i--) {
            Item it = items.get(i);
            if (it.kind.front && hitItem(it, x, y)) return it;
        }
        int gx = (int) x, gy = (int) y;
        if (gx >= 0 && gy >= 0 && gx < imgW && gy < imgH && (girl.getPixel(gx, gy) >>> 24) > 128) return null;
        for (int i = items.size() - 1; i >= 0; i--) {
            Item it = items.get(i);
            if (!it.kind.front && hitItem(it, x, y)) return it;
        }
        return null;
    }

    @Override
    public boolean onTouchEvent(MotionEvent e) {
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
                    active.scale = Math.max(0.15f, Math.min(5f, startScale * dist(e) / startDist));
                    active.rot = startRot + angle(e) - startAngle;
                } else {
                    active.x += (e.getX() - lastX) / viewScale;
                    active.y += (e.getY() - lastY) / viewScale;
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
                boolean removed = active != null && overTrash;
                if (removed) items.remove(active);
                active = null;
                if (removed) changed();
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
