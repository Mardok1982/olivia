package it.mardok.olivia;

import android.content.Context;
import android.content.SharedPreferences;

import java.io.BufferedReader;
import java.io.IOException;
import java.io.InputStreamReader;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Random;

/** Banca domande (assets/domande.txt) e avanzamento delle sessioni da 4 domande. */
public class Questions {

    public static final int PER_SESSION = 4;
    public static final int SECONDS = 15;

    public static class Q {
        public String text;
        public String[] answers = new String[4];
        public int correct;
    }

    private final List<String[]> raw = new ArrayList<>();
    private final SharedPreferences prefs;

    public Questions(Context c) {
        prefs = c.getSharedPreferences("quiz", Context.MODE_PRIVATE);
        try (BufferedReader br = new BufferedReader(new InputStreamReader(
                c.getAssets().open("domande.txt"), "UTF-8"))) {
            String line;
            while ((line = br.readLine()) != null) {
                line = line.trim();
                if (line.isEmpty() || line.startsWith("#")) continue;
                String[] p = line.split("\\|");
                if (p.length == 5) raw.add(p);
            }
        } catch (IOException e) {
            throw new RuntimeException(e);
        }
    }

    public int sessionsPerCycle() {
        return raw.size() / PER_SESSION;
    }

    /** Numero (da 1) della sessione da giocare, contando tutte le sessioni vinte. */
    public int sessionNumber() {
        return prefs.getInt("won", 0) + 1;
    }

    public int wonSessions() {
        return prefs.getInt("won", 0);
    }

    /** Le 4 domande della sessione corrente, con le risposte mescolate. */
    public List<Q> currentSession(long answerSeed) {
        int won = prefs.getInt("won", 0);
        int per = sessionsPerCycle();
        int cycle = won / per;
        int pos = won % per;
        List<Integer> order = new ArrayList<>();
        for (int i = 0; i < raw.size(); i++) order.add(i);
        Collections.shuffle(order, new Random(1000L + cycle));
        Random r = new Random(answerSeed);
        List<Q> out = new ArrayList<>();
        for (int k = 0; k < PER_SESSION; k++) {
            String[] p = raw.get(order.get(pos * PER_SESSION + k));
            Q q = new Q();
            q.text = p[0];
            List<Integer> idx = new ArrayList<>();
            for (int i = 1; i <= 4; i++) idx.add(i);
            Collections.shuffle(idx, r);
            for (int i = 0; i < 4; i++) {
                q.answers[i] = p[idx.get(i)];
                if (idx.get(i) == 1) q.correct = i;
            }
            out.add(q);
        }
        return out;
    }

    public void markWon() {
        prefs.edit().putInt("won", prefs.getInt("won", 0) + 1).apply();
    }
}
