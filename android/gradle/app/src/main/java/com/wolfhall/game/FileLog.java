package com.wolfhall.game;

import android.content.Context;
import android.util.Log;

import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.text.SimpleDateFormat;
import java.util.Arrays;
import java.util.Comparator;
import java.util.Date;
import java.util.Locale;

/**
 * One plain-text log per app run, kept to the last {@link #KEEP} runs.
 *
 * <p>Both sides write here: Java through {@link #write} and Python through
 * {@code wolfgame.applog} (it receives the path on startup), so a single file
 * shows the whole story when something goes wrong in a room.
 */
final class FileLog {

    private static final String TAG = "WolfHallLog";
    static final int KEEP = 3;

    private static File dir;
    private static File current;

    private FileLog() {}

    static synchronized File open(Context context) {
        try {
            dir = new File(context.getFilesDir(), "logs");
            if (!dir.exists() && !dir.mkdirs()) {
                Log.w(TAG, "cannot create " + dir);
                return null;
            }
            prune();
            String stamp = new SimpleDateFormat("yyyyMMdd-HHmmss", Locale.US).format(new Date());
            current = new File(dir, "wolfhall-" + stamp + ".log");
            write("APP", "---- session start ----");
            return current;
        } catch (Throwable t) {
            Log.w(TAG, "open failed: " + t);
            return null;
        }
    }

    static synchronized void write(String tag, String message) {
        if (current == null) return;
        String line = new SimpleDateFormat("HH:mm:ss.SSS", Locale.US).format(new Date())
                + " " + tag + " " + message + "\n";
        try (FileOutputStream out = new FileOutputStream(current, true)) {
            out.write(line.getBytes("UTF-8"));
        } catch (IOException ignored) {
            // logging must never break the app
        }
    }

    static synchronized File current() {
        return current;
    }

    static synchronized File[] recent() {
        if (dir == null) return new File[0];
        File[] files = dir.listFiles((d, name) -> name.endsWith(".log"));
        if (files == null) return new File[0];
        Arrays.sort(files, Comparator.comparingLong(File::lastModified).reversed());
        return files;
    }

    private static void prune() {
        File[] files = recent();
        for (int i = KEEP; i < files.length; i++) {
            //noinspection ResultOfMethodCallIgnored
            files[i].delete();
        }
    }
}
