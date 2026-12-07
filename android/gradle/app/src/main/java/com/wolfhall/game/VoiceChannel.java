package com.wolfhall.game;

import android.media.AudioFormat;
import android.media.AudioRecord;
import android.media.AudioTrack;
import android.media.MediaRecorder;
import android.media.audiofx.AcousticEchoCanceler;
import android.os.Build;

import java.io.BufferedInputStream;
import java.io.BufferedOutputStream;
import java.io.DataInputStream;
import java.io.DataOutputStream;
import java.net.InetSocketAddress;
import java.net.Socket;

/**
 * Push-to-talk voice channel: 16 kHz mono PCM over the same framed TCP
 * protocol the desktop client uses.
 */
public class VoiceChannel {

    private static final int RATE = 16000;
    private static final int FRAME_SAMPLES = 320;
    private static final int FRAME_BYTES = FRAME_SAMPLES * 2;

    public interface Listener {
        void onVoiceStatus(boolean ok, String message);
    }

    private Socket socket;
    private DataOutputStream out;
    private volatile boolean running = false;
    private volatile boolean talking = false;
    private AudioRecord record;
    private AudioTrack track;
    private AcousticEchoCanceler aec;
    private final Listener listener;

    public VoiceChannel(Listener listener) {
        this.listener = listener;
    }

    public synchronized boolean isRunning() {
        return running;
    }

    public boolean start(final String host, final int port, final String token) {
        stop();
        try {
            Socket s = new Socket();
            s.connect(new InetSocketAddress(host, port), 5000);
            s.setTcpNoDelay(true);
            DataOutputStream o = new DataOutputStream(new BufferedOutputStream(s.getOutputStream()));
            o.write(token.getBytes("UTF-8"));
            o.writeByte('\n');
            o.flush();

            int minIn = AudioRecord.getMinBufferSize(RATE, AudioFormat.CHANNEL_IN_MONO,
                    AudioFormat.ENCODING_PCM_16BIT);
            int inBuf = Math.max(minIn, FRAME_BYTES * 8);
            if (Build.VERSION.SDK_INT >= 23) {
                record = new AudioRecord.Builder()
                        .setAudioSource(MediaRecorder.AudioSource.VOICE_COMMUNICATION)
                        .setAudioFormat(new AudioFormat.Builder()
                                .setEncoding(AudioFormat.ENCODING_PCM_16BIT)
                                .setSampleRate(RATE)
                                .setChannelMask(AudioFormat.CHANNEL_IN_MONO)
                                .build())
                        .setBufferSizeInBytes(inBuf)
                        .build();
            } else {
                record = new AudioRecord(MediaRecorder.AudioSource.MIC, RATE,
                        AudioFormat.CHANNEL_IN_MONO, AudioFormat.ENCODING_PCM_16BIT, inBuf);
            }
            if (record.getState() != AudioRecord.STATE_INITIALIZED) {
                throw new IllegalStateException("mic unavailable");
            }
            if (AcousticEchoCanceler.isAvailable()) {
                aec = AcousticEchoCanceler.create(record.getAudioSessionId());
                if (aec != null) aec.setEnabled(true);
            }

            int minOut = AudioTrack.getMinBufferSize(RATE, AudioFormat.CHANNEL_OUT_MONO,
                    AudioFormat.ENCODING_PCM_16BIT);
            int outBuf = Math.max(minOut, FRAME_BYTES * 8);
            if (Build.VERSION.SDK_INT >= 23) {
                track = new AudioTrack.Builder()
                        .setAudioAttributes(new android.media.AudioAttributes.Builder()
                                .setUsage(android.media.AudioAttributes.USAGE_VOICE_COMMUNICATION)
                                .setContentType(android.media.AudioAttributes.CONTENT_TYPE_SPEECH)
                                .build())
                        .setAudioFormat(new AudioFormat.Builder()
                                .setEncoding(AudioFormat.ENCODING_PCM_16BIT)
                                .setSampleRate(RATE)
                                .setChannelMask(AudioFormat.CHANNEL_OUT_MONO)
                                .build())
                        .setBufferSizeInBytes(outBuf)
                        .setTransferMode(AudioTrack.MODE_STREAM)
                        .build();
            } else {
                track = new AudioTrack(android.media.AudioManager.STREAM_VOICE_CALL, RATE,
                        AudioFormat.CHANNEL_OUT_MONO, AudioFormat.ENCODING_PCM_16BIT, outBuf,
                        AudioTrack.MODE_STREAM);
            }
            track.play();
            record.startRecording();

            socket = s;
            out = o;
            running = true;

            Thread cap = new Thread(new Runnable() {
                @Override
                public void run() {
                    captureLoop();
                }
            }, "wolf-voice-tx");
            cap.setDaemon(true);
            cap.start();

            Thread rx = new Thread(new Runnable() {
                @Override
                public void run() {
                    receiveLoop(s);
                }
            }, "wolf-voice-rx");
            rx.setDaemon(true);
            rx.start();

            if (listener != null) listener.onVoiceStatus(true, "");
            return true;
        } catch (Throwable t) {
            stop();
            if (listener != null) listener.onVoiceStatus(false, String.valueOf(t.getMessage()));
            return false;
        }
    }

    private void captureLoop() {
        byte[] buf = new byte[FRAME_BYTES];
        while (running) {
            try {
                int n = record.read(buf, 0, FRAME_BYTES);
                if (n <= 0) continue;
                if (!talking) continue;
                DataOutputStream o = out;
                if (o == null) continue;
                synchronized (this) {
                    o.writeInt(n);
                    o.write(buf, 0, n);
                    o.flush();
                }
            } catch (Throwable t) {
                break;
            }
        }
    }

    private void receiveLoop(Socket s) {
        try {
            DataInputStream in = new DataInputStream(new BufferedInputStream(s.getInputStream()));
            while (running) {
                int len = in.readInt();
                if (len <= 0 || len > 65536) break;
                byte[] frame = new byte[len];
                in.readFully(frame);
                AudioTrack t = track;
                if (t != null) t.write(frame, 0, len);
            }
        } catch (Throwable ignored) {
        }
    }

    public void setTalking(boolean value) {
        talking = value;
    }

    public synchronized void stop() {
        running = false;
        talking = false;
        if (aec != null) {
            try { aec.release(); } catch (Throwable ignored) {}
            aec = null;
        }
        if (record != null) {
            try { record.stop(); } catch (Throwable ignored) {}
            try { record.release(); } catch (Throwable ignored) {}
            record = null;
        }
        if (track != null) {
            try { track.stop(); } catch (Throwable ignored) {}
            try { track.release(); } catch (Throwable ignored) {}
            track = null;
        }
        if (out != null) {
            try { out.close(); } catch (Throwable ignored) {}
            out = null;
        }
        if (socket != null) {
            try { socket.close(); } catch (Throwable ignored) {}
            socket = null;
        }
    }
}
