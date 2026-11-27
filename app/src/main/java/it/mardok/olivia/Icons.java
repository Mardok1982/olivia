package it.mardok.olivia;

import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.RectF;
import android.text.SpannableStringBuilder;
import android.text.Spanned;
import android.text.style.ReplacementSpan;

/**
 * Icone disegnate a mano (niente simboli del font): sempre centrate sulla riga del testo
 * e un po' più grandi delle lettere.
 */
public final class Icons {
    private Icons() {}

    public static final int BACK = 0, NEXT = 1, NOTE = 2, REPLAY = 3;

    /** Disegna l'icona dentro un quadrato di lato size con centro (cx, cy). */
    public static void draw(Canvas c, int type, float cx, float cy, float size, int color) {
        Paint p = new Paint(Paint.ANTI_ALIAS_FLAG);
        p.setColor(color);
        p.setStyle(Paint.Style.STROKE);
        p.setStrokeCap(Paint.Cap.ROUND);
        p.setStrokeJoin(Paint.Join.ROUND);
        p.setStrokeWidth(size * 0.13f);
        float h = size / 2f;
        Path path = new Path();
        switch (type) {
            case BACK:
            case NEXT: {
                float d = type == BACK ? -1 : 1;
                path.moveTo(cx - d * h * 0.8f, cy);
                path.lineTo(cx + d * h * 0.8f, cy);
                path.moveTo(cx + d * h * 0.15f, cy - h * 0.62f);
                path.lineTo(cx + d * h * 0.8f, cy);
                path.lineTo(cx + d * h * 0.15f, cy + h * 0.62f);
                c.drawPath(path, p);
                break;
            }
            case NOTE: {
                // croma: testa piena, gambo e bandierina
                Paint f = new Paint(p);
                f.setStyle(Paint.Style.FILL);
                RectF head = new RectF(cx - h * 0.78f, cy + h * 0.28f, cx - h * 0.02f, cy + h * 0.86f);
                c.save();
                c.rotate(-20, head.centerX(), head.centerY());
                c.drawOval(head, f);
                c.restore();
                float sx = cx - h * 0.08f;
                path.moveTo(sx, cy + h * 0.5f);
                path.lineTo(sx, cy - h * 0.86f);
                path.cubicTo(sx + h * 0.3f, cy - h * 0.5f, sx + h * 0.85f, cy - h * 0.45f, sx + h * 0.6f, cy + h * 0.05f);
                c.drawPath(path, p);
                break;
            }
            case REPLAY: {
                RectF arc = new RectF(cx - h * 0.72f, cy - h * 0.72f, cx + h * 0.72f, cy + h * 0.72f);
                c.drawArc(arc, -60, 290, false, p);
                // punta della freccia all'inizio dell'arco (in alto a destra)
                double a = Math.toRadians(-60);
                float ax = cx + (float) Math.cos(a) * h * 0.72f, ay = cy + (float) Math.sin(a) * h * 0.72f;
                path.moveTo(ax - h * 0.55f, ay - h * 0.12f);
                path.lineTo(ax, ay);
                path.lineTo(ax + h * 0.05f, ay - h * 0.55f);
                c.drawPath(path, p);
                break;
            }
        }
    }

    /** Span che disegna l'icona centrata verticalmente sulla riga. */
    public static class IconSpan extends ReplacementSpan {
        private final int type;
        private final float scale;

        public IconSpan(int type, float scale) {
            this.type = type;
            this.scale = scale;
        }

        @Override
        public int getSize(Paint paint, CharSequence text, int start, int end, Paint.FontMetricsInt fm) {
            return Math.round(paint.getTextSize() * scale);
        }

        @Override
        public void draw(Canvas canvas, CharSequence text, int start, int end, float x, int top, int y,
                         int bottom, Paint paint) {
            float size = paint.getTextSize() * scale;
            // centro della riga = metà tra la parte alta delle maiuscole e la linea di base
            Paint.FontMetrics m = paint.getFontMetrics();
            float capMid = y + (m.ascent * 0.72f) / 2f;
            Icons.draw(canvas, type, x + size / 2f, capMid, size * 0.92f, paint.getColor());
        }
    }

    /** Testo con un'icona prima (o dopo) separata da uno spazio. */
    public static CharSequence label(int type, String text, boolean after) {
        SpannableStringBuilder b = new SpannableStringBuilder();
        if (after) {
            b.append(text).append("  ");
            int s = b.length();
            b.append("●");
            b.setSpan(new IconSpan(type, 1.2f), s, b.length(), Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
        } else {
            b.append("●");
            b.setSpan(new IconSpan(type, 1.2f), 0, 1, Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
            if (!text.isEmpty()) b.append("  ").append(text);
        }
        return b;
    }
}
