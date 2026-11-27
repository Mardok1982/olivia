package it.mardok.olivia;

import android.app.Activity;
import android.content.Context;
import android.content.Intent;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.RectF;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.os.SystemClock;
import android.view.Gravity;
import android.view.View;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.TextView;

import java.util.List;

/** Quiz a tempo: sessioni da 4 domande, 4 risposte di cui una giusta. Si vince con almeno 3 risposte esatte. */
public class QuizActivity extends Activity {

    private static final int REQ_WIN = 7;
    private static final int TO_WIN = 3;

    private Questions bank;
    private List<Questions.Q> session;
    private int index, score;
    private boolean locked;
    private long questionStart;

    private TextView sessionLabel, questionText, counter;
    private TimerBar timer;
    private Dots dots;
    private final UI.PaperButton[] answers = new UI.PaperButton[4];
    private LinearLayout content;
    private FrameLayout root;
    private View endPanel;

    private final Handler handler = new Handler(Looper.getMainLooper());
    private final Runnable tick = new Runnable() {
        @Override
        public void run() {
            if (locked) return;
            float left = Questions.SECONDS - (SystemClock.uptimeMillis() - questionStart) / 1000f;
            timer.set(left / Questions.SECONDS, (int) Math.ceil(Math.max(0, left)));
            if (left <= 0) {
                choose(-1);
            } else {
                handler.postDelayed(this, 50);
            }
        }
    };

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        UI.init(this);
        bank = new Questions(this);

        root = new FrameLayout(this);
        root.addView(UI.background(this, R.drawable.bg_cielo));

        content = new LinearLayout(this);
        content.setOrientation(LinearLayout.VERTICAL);
        int pad = UI.dp(this, 22);
        content.setPadding(pad, UI.dp(this, 26), pad, pad);
        root.addView(content, new FrameLayout.LayoutParams(-1, -1));

        LinearLayout top = new LinearLayout(this);
        top.setGravity(Gravity.CENTER_VERTICAL);
        UI.PaperButton back = UI.button(this, "", UI.PAPER, 22);
        back.setText(Icons.label(Icons.BACK, "", false));
        back.setOnClickListener(v -> finish());
        top.addView(back, new LinearLayout.LayoutParams(UI.dp(this, 62), UI.dp(this, 56)));
        sessionLabel = UI.text(this, "", UI.display, 28, UI.INK);
        LinearLayout.LayoutParams slp = new LinearLayout.LayoutParams(0, -2, 1);
        slp.leftMargin = UI.dp(this, 14);
        top.addView(sessionLabel, slp);
        dots = new Dots(this);
        top.addView(dots, new LinearLayout.LayoutParams(UI.dp(this, 104), UI.dp(this, 28)));
        content.addView(top);

        timer = new TimerBar(this);
        LinearLayout.LayoutParams tlp = new LinearLayout.LayoutParams(-1, UI.dp(this, 34));
        tlp.topMargin = UI.dp(this, 18);
        content.addView(timer, tlp);

        counter = UI.text(this, "", UI.sansBold, 13, UI.INK);
        LinearLayout.LayoutParams clp = new LinearLayout.LayoutParams(-2, -2);
        clp.topMargin = UI.dp(this, 18);
        clp.leftMargin = UI.dp(this, 6);
        content.addView(counter, clp);

        UI.PaperButton card = UI.button(this, "", UI.CREAM, 21);
        card.setTypeface(UI.sans);
        card.setClickable(false);
        card.setMinHeight(UI.dp(this, 150));
        card.setLineSpacing(0, 1.1f);
        card.setPadding(UI.dp(this, 22), UI.dp(this, 22), UI.dp(this, 27), UI.dp(this, 27));
        card.setRotation(-1.2f);
        questionText = card;
        LinearLayout.LayoutParams qlp = new LinearLayout.LayoutParams(-1, -2);
        qlp.topMargin = UI.dp(this, 8);
        content.addView(card, qlp);

        View spacer = new View(this);
        content.addView(spacer, new LinearLayout.LayoutParams(1, 0, 1));

        for (int i = 0; i < 4; i++) {
            final int k = i;
            UI.PaperButton a = UI.button(this, "", UI.PAPER, 17);
            a.setTypeface(UI.sans);
            a.setRotation(i % 2 == 0 ? -0.8f : 0.8f);
            a.setMinHeight(UI.dp(this, 62));
            a.setOnClickListener(v -> choose(k));
            LinearLayout.LayoutParams alp = new LinearLayout.LayoutParams(-1, -2);
            alp.topMargin = UI.dp(this, 12);
            content.addView(a, alp);
            answers[i] = a;
        }
        setContentView(root);
        startSession();
    }

    private void startSession() {
        session = bank.currentSession(SystemClock.uptimeMillis());
        index = 0;
        score = 0;
        sessionLabel.setText("SESSIONE " + bank.sessionNumber());
        dots.reset();
        if (endPanel != null) {
            root.removeView(endPanel);
            endPanel = null;
        }
        content.setVisibility(View.VISIBLE);
        showQuestion();
    }

    private void showQuestion() {
        Questions.Q q = session.get(index);
        counter.setText("DOMANDA " + (index + 1) + " DI " + Questions.PER_SESSION);
        questionText.setText(q.text);
        UI.fadeIn(questionText, 0);
        for (int i = 0; i < 4; i++) {
            answers[i].setText(q.answers[i]);
            answers[i].setFill(UI.PAPER);
            answers[i].setEnabled(true);
            UI.fadeIn(answers[i], 80 + i * 70L);
        }
        locked = false;
        questionStart = SystemClock.uptimeMillis();
        handler.removeCallbacks(tick);
        handler.post(tick);
    }

    private void choose(int k) {
        if (locked) return;
        locked = true;
        handler.removeCallbacks(tick);
        Questions.Q q = session.get(index);
        boolean ok = k == q.correct;
        if (ok) score++;
        answers[q.correct].setFill(UI.MINT);
        if (k >= 0 && !ok) {
            answers[k].setFill(UI.RED);
            answers[k].animate().translationX(UI.dpf(this, 8)).setDuration(60)
                    .withEndAction(() -> answers[k].animate().translationX(0).setDuration(120).start()).start();
        }
        if (k < 0) timer.set(0, 0);
        for (UI.PaperButton a : answers) a.setEnabled(false);
        dots.mark(index, ok);
        handler.postDelayed(() -> {
            index++;
            if (index < session.size()) showQuestion();
            else endSession();
        }, 1300);
    }

    private void endSession() {
        if (score >= TO_WIN) {
            int number = bank.sessionNumber();
            bank.markWon();
            Intent i = new Intent(this, WinActivity.class);
            i.putExtra("score", score);
            i.putExtra("session", number);
            startActivityForResult(i, REQ_WIN);
            return;
        }
        content.setVisibility(View.INVISIBLE);
        LinearLayout panel = new LinearLayout(this);
        panel.setOrientation(LinearLayout.VERTICAL);
        panel.setGravity(Gravity.CENTER);
        int pad = UI.dp(this, 30);
        panel.setPadding(pad, pad, pad, pad);

        UI.PaperButton card = UI.button(this, "PECCATO!\n" + score + " SU 4", UI.CREAM, 34);
        card.setTypeface(UI.display);
        card.setClickable(false);
        card.setRotation(-2f);
        card.setPadding(UI.dp(this, 30), UI.dp(this, 26), UI.dp(this, 35), UI.dp(this, 31));
        panel.addView(card, new LinearLayout.LayoutParams(-1, -2));
        TextView sub = UI.text(this, "Per vincere il video servono almeno " + TO_WIN + " risposte giuste.",
                UI.sans, 15, UI.INK);
        sub.setGravity(Gravity.CENTER);
        LinearLayout.LayoutParams sp = new LinearLayout.LayoutParams(-1, -2);
        sp.topMargin = UI.dp(this, 20);
        panel.addView(sub, sp);

        UI.PaperButton retry = UI.button(this, "Riprova la sessione", UI.PINK, 17);
        retry.setOnClickListener(v -> startSession());
        LinearLayout.LayoutParams rp = new LinearLayout.LayoutParams(-1, UI.dp(this, 64));
        rp.topMargin = UI.dp(this, 26);
        panel.addView(retry, rp);
        UI.PaperButton menu = UI.button(this, "Torna al menu", UI.PAPER, 17);
        menu.setOnClickListener(v -> finish());
        LinearLayout.LayoutParams mp = new LinearLayout.LayoutParams(-1, UI.dp(this, 64));
        mp.topMargin = UI.dp(this, 14);
        panel.addView(menu, mp);

        endPanel = panel;
        root.addView(panel, new FrameLayout.LayoutParams(-1, -1));
        UI.fadeIn(card, 0);
        UI.fadeIn(retry, 150);
        UI.fadeIn(menu, 250);
    }

    @Override
    protected void onActivityResult(int req, int res, Intent data) {
        super.onActivityResult(req, res, data);
        if (req == REQ_WIN) {
            if (res == RESULT_OK) startSession();
            else finish();
        }
    }

    @Override
    protected void onPause() {
        super.onPause();
        handler.removeCallbacks(tick);
    }

    @Override
    protected void onResume() {
        super.onResume();
        if (session != null && !locked && endPanel == null) {
            handler.removeCallbacks(tick);
            handler.post(tick);
        }
    }

    // ------------------------------------------------------------------ barra del tempo

    static class TimerBar extends View {
        private final Paint track = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Paint bar = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Paint line = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Paint txt = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final RectF r = new RectF();
        private float frac = 1f;
        private int secs = Questions.SECONDS;

        TimerBar(Context c) {
            super(c);
            track.setColor(UI.PAPER);
            line.setStyle(Paint.Style.STROKE);
            line.setStrokeWidth(UI.dpf(c, 2.5f));
            line.setColor(UI.INK);
            txt.setColor(UI.INK);
            txt.setTypeface(UI.sansBold);
            txt.setTextSize(UI.dpf(c, 15));
            txt.setTextAlign(Paint.Align.CENTER);
        }

        void set(float f, int s) {
            frac = Math.max(0, Math.min(1, f));
            secs = s;
            invalidate();
        }

        @Override
        protected void onDraw(Canvas c) {
            float h = getHeight(), w = getWidth(), half = line.getStrokeWidth() / 2;
            float label = h * 1.6f;
            float rad = h / 2;
            r.set(half, half, w - label - half, h - half);
            c.drawRoundRect(r, rad, rad, track);
            bar.setColor(frac > 0.33f ? UI.PINK : UI.RED);
            float right = half + (w - label - half * 2) * frac;
            if (right > half + 2) {
                c.save();
                c.clipRect(half, 0, right, h);
                c.drawRoundRect(r, rad, rad, bar);
                c.restore();
            }
            c.drawRoundRect(r, rad, rad, line);
            r.set(w - label + UI.dpf(getContext(), 6), half, w - half, h - half);
            c.drawOval(r, track);
            c.drawOval(r, line);
            c.drawText(String.valueOf(secs), r.centerX(), r.centerY() - (txt.ascent() + txt.descent()) / 2, txt);
        }
    }

    // ------------------------------------------------------------------ pallini delle 4 risposte

    static class Dots extends View {
        private final Paint fill = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Paint line = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final int[] state = new int[Questions.PER_SESSION];

        Dots(Context c) {
            super(c);
            line.setStyle(Paint.Style.STROKE);
            line.setStrokeWidth(UI.dpf(c, 2.2f));
            line.setColor(UI.INK);
        }

        void reset() {
            for (int i = 0; i < state.length; i++) state[i] = 0;
            invalidate();
        }

        void mark(int i, boolean ok) {
            state[i] = ok ? 1 : 2;
            invalidate();
        }

        @Override
        protected void onDraw(Canvas c) {
            float step = getWidth() / (float) state.length;
            float r = Math.min(step, getHeight()) * 0.36f;
            for (int i = 0; i < state.length; i++) {
                float cx = step * (i + 0.5f), cy = getHeight() / 2f;
                fill.setColor(state[i] == 0 ? UI.PAPER : state[i] == 1 ? UI.MINT : UI.RED);
                c.drawCircle(cx, cy, r, fill);
                c.drawCircle(cx, cy, r, line);
            }
        }
    }
}
