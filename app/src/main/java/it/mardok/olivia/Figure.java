package it.mardok.olivia;

import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.Region;

import java.io.BufferedReader;
import java.io.IOException;
import java.io.InputStreamReader;
import java.util.ArrayList;
import java.util.List;

/**
 * Illustrazione vettoriale della ragazza, letta da assets/figure.txt (generato da art/figure.py).
 * Ogni elemento è una zona da colorare (R), una zona già colorata (F, oppure N senza contorno)
 * o una linea di dettaglio (L).
 */
public class Figure {

    public static final int REGION = 0, FIXED = 1, LINE = 2;

    public static class Item {
        public int type;
        public String id;
        public int bucket = -1;
        public int color;
        public boolean noStroke;
        public float width;
        public Path path;
        public Region region;
    }

    public final List<Item> items = new ArrayList<>();
    public int width = 1000, height = 1250;

    private final Paint fill = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint stroke = new Paint(Paint.ANTI_ALIAS_FLAG);

    private static Figure cached;

    public static Figure get(Context c) {
        if (cached == null) cached = load(c);
        return cached;
    }

    private static Figure load(Context c) {
        Figure f = new Figure();
        try (BufferedReader br = new BufferedReader(new InputStreamReader(
                c.getAssets().open("figure.txt"), "UTF-8"))) {
            String line;
            while ((line = br.readLine()) != null) {
                line = line.trim();
                if (line.isEmpty()) continue;
                if (line.startsWith("#")) {
                    String[] p = line.substring(1).trim().split("\\s+");
                    if (p.length == 2) {
                        f.width = Integer.parseInt(p[0]);
                        f.height = Integer.parseInt(p[1]);
                    }
                    continue;
                }
                String[] p = line.split("\\|");
                Item it = new Item();
                switch (p[0]) {
                    case "R":
                        it.type = REGION;
                        it.id = p[1];
                        it.bucket = Integer.parseInt(p[2]);
                        it.path = parse(p[3]);
                        break;
                    case "N":
                        it.noStroke = true;
                        // fall through
                    case "F":
                        it.type = FIXED;
                        it.color = Color.parseColor(p[1]);
                        it.path = parse(p[2]);
                        break;
                    default:
                        it.type = LINE;
                        it.width = Float.parseFloat(p[1]);
                        it.path = parse(p[2]);
                        break;
                }
                if (it.type == REGION) {
                    it.region = new Region();
                    it.region.setPath(it.path, new Region(-50, -50, f.width + 50, f.height + 50));
                }
                f.items.add(it);
            }
        } catch (IOException e) {
            throw new RuntimeException(e);
        }
        f.fill.setStyle(Paint.Style.FILL);
        f.stroke.setStyle(Paint.Style.STROKE);
        f.stroke.setStrokeJoin(Paint.Join.ROUND);
        f.stroke.setStrokeCap(Paint.Cap.ROUND);
        f.stroke.setColor(UI.INK);
        return f;
    }

    public int regionCount() {
        int n = 0;
        for (Item it : items) if (it.type == REGION) n++;
        return n;
    }

    /** Indice (in items) della zona colorabile più in alto che contiene il punto, oppure -1. */
    public int regionAt(float x, float y) {
        for (int i = items.size() - 1; i >= 0; i--) {
            Item it = items.get(i);
            if (it.type == REGION && it.region.contains((int) x, (int) y)) return i;
        }
        return -1;
    }

    /**
     * Disegna la figura in coordinate figura.
     * @param progress per ogni elemento: 1 = colorato, 0 = bianco, in mezzo = colore che si espande
     *                 da (cx, cy); null = tutto colorato.
     * @param hint     se true le zone vuote mostrano una velatura leggera del colore giusto.
     */
    public void draw(Canvas c, float[] progress, float[] cx, float[] cy, boolean hint) {
        for (int i = 0; i < items.size(); i++) {
            Item it = items.get(i);
            if (it.type == LINE) {
                stroke.setStrokeWidth(it.width);
                c.drawPath(it.path, stroke);
                continue;
            }
            if (it.type == FIXED) {
                fill.setColor(it.color);
                c.drawPath(it.path, fill);
                if (it.color != UI.INK && !it.noStroke) {
                    stroke.setStrokeWidth(5f);
                    c.drawPath(it.path, stroke);
                }
                continue;
            }
            int target = UI.BUCKETS[it.bucket];
            float p = progress == null ? 1f : progress[i];
            if (p >= 1f) {
                fill.setColor(target);
                c.drawPath(it.path, fill);
            } else {
                fill.setColor(hint ? UI.blend(Color.WHITE, target, 0.2f) : Color.WHITE);
                c.drawPath(it.path, fill);
                if (p > 0f) {
                    c.save();
                    c.clipPath(it.path);
                    fill.setColor(target);
                    float rad = p * Math.max(width, height) * 0.9f;
                    c.drawCircle(cx[i], cy[i], rad, fill);
                    c.restore();
                }
            }
            stroke.setStrokeWidth(5f);
            c.drawPath(it.path, stroke);
        }
    }

    // ------------------------------------------------------------------ parser SVG minimale (M L C Z assoluti)

    static Path parse(String d) {
        Path path = new Path();
        List<Object> toks = new ArrayList<>();
        for (String raw : d.trim().split("[\\s,]+")) {
            if (raw.isEmpty()) continue;
            char ch = raw.charAt(0);
            if (Character.isLetter(ch)) {
                toks.add(ch);
                if (raw.length() > 1) toks.add(Float.parseFloat(raw.substring(1)));
            } else {
                toks.add(Float.parseFloat(raw));
            }
        }
        int i = 0;
        char cmd = 'M';
        while (i < toks.size()) {
            Object t = toks.get(i);
            if (t instanceof Character) {
                cmd = (Character) t;
                i++;
                if (cmd == 'Z' || cmd == 'z') {
                    path.close();
                }
                continue;
            }
            switch (cmd) {
                case 'M':
                    path.moveTo(num(toks, i), num(toks, i + 1));
                    i += 2;
                    cmd = 'L';
                    break;
                case 'L':
                    path.lineTo(num(toks, i), num(toks, i + 1));
                    i += 2;
                    break;
                case 'C':
                    path.cubicTo(num(toks, i), num(toks, i + 1), num(toks, i + 2), num(toks, i + 3),
                            num(toks, i + 4), num(toks, i + 5));
                    i += 6;
                    break;
                default:
                    i++;
                    break;
            }
        }
        return path;
    }

    private static float num(List<Object> toks, int i) {
        return (Float) toks.get(i);
    }
}
