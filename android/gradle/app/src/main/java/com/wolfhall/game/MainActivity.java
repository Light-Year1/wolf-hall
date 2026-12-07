package com.wolfhall.game;

import android.Manifest;
import android.app.Activity;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.os.PowerManager;
import android.net.wifi.WifiManager;
import android.speech.RecognitionListener;
import android.speech.RecognizerIntent;
import android.speech.SpeechRecognizer;
import android.util.Log;
import android.view.WindowManager;
import android.webkit.JavascriptInterface;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.Toast;

import com.chaquo.python.PyObject;
import com.chaquo.python.Python;
import com.chaquo.python.android.AndroidPlatform;

import org.json.JSONObject;

import java.io.BufferedReader;
import java.io.BufferedWriter;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.InputStreamReader;
import java.io.OutputStreamWriter;
import java.io.PrintWriter;
import java.io.StringWriter;
import java.net.Inet4Address;
import java.net.InetAddress;
import java.net.InetSocketAddress;
import java.net.InterfaceAddress;
import java.net.NetworkInterface;
import java.net.Socket;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Locale;

public class MainActivity extends Activity {

    private static final int MIC_REQUEST = 77;
    private static final int VOICE_REQUEST = 78;

    private WebView web;
    private final Handler ui = new Handler(Looper.getMainLooper());
    private Socket socket;
    private BufferedWriter writer;
    private volatile boolean netOpen = false;
    private SpeechRecognizer recognizer;
    private VoiceChannel voice;
    private String pendingVoiceHost = null;
    private int pendingVoicePort = 0;
    private String pendingVoiceToken = null;
    private String currentScreen = "splash";
    private String pendingLocale = "zh-CN";
    private volatile boolean hosting = false;
    private volatile boolean pythonReady = false;
    private volatile String startupError = "";
    private java.io.File logFile;
    private volatile boolean hostResultSent = false;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        installCrashHandler();

        getWindow().setStatusBarColor(0xFF12101A);
        getWindow().setNavigationBarColor(0xFF12101A);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);

        logFile = FileLog.open(this);
        try {
            if (!Python.isStarted()) {
                Python.start(new AndroidPlatform(getApplicationContext()));
            }
            pythonReady = true;
            if (logFile != null) {
                Python.getInstance().getModule("wolfgame.applog")
                        .callAttr("set_path", logFile.getAbsolutePath());
            }
        } catch (Throwable err) {
            pythonReady = false;
            startupError = "Python 初始化失败 / Python start failed: " + describe(err);
        }

        if (!buildWebView()) {
            showFallback();
        }
    }

    // ------------------------------------------------------- startup safety
    private boolean buildWebView() {
        try {
            web = new WebView(this);
            web.setBackgroundColor(0xFF12101A);
            setContentView(web);

            WebSettings s = web.getSettings();
            s.setJavaScriptEnabled(true);
            s.setDomStorageEnabled(true);
            s.setAllowFileAccess(true);
            s.setAllowContentAccess(true);
            s.setMediaPlaybackRequiresUserGesture(false);
            s.setCacheMode(WebSettings.LOAD_NO_CACHE);
            s.setTextZoom(100);
            s.setSupportZoom(false);
            s.setBuiltInZoomControls(false);
            s.setDisplayZoomControls(false);
            if (Build.VERSION.SDK_INT >= 26) {
                s.setSafeBrowsingEnabled(false);
            }

            web.setWebViewClient(new WebViewClient());
            web.addJavascriptInterface(new Bridge(), "WH");
            web.loadUrl("file:///android_asset/index.html");
            return true;
        } catch (Throwable err) {
            startupError = "WebView 启动失败 / WebView failed: " + describe(err);
            web = null;
            return false;
        }
    }

    /** Plain-text screen shown when WebView (or Python) could not start. */
    private void showFallback() {
        StringBuilder text = new StringBuilder();
        text.append("狼人酒馆 Wolf Hall · 启动失败\n\n");
        text.append(startupError == null || startupError.isEmpty()
                ? "未知错误 / unknown error" : startupError);
        text.append("\n\nPython: ").append(pythonReady ? "ok" : "failed");
        text.append("\n系统版本: ").append(Build.VERSION.RELEASE)
                .append(" (API ").append(Build.VERSION.SDK_INT).append(")");
        text.append("\n机型: ").append(Build.MANUFACTURER).append(' ').append(Build.MODEL);
        String crash = readCrash();
        if (!crash.isEmpty()) {
            text.append("\n\n崩溃日志:\n").append(crash);
        }
        text.append("\n\n请把这段文字发给开发者。");

        ScrollView scroll = new ScrollView(this);
        scroll.setBackgroundColor(0xFF12101A);
        TextView tv = new TextView(this);
        tv.setTextColor(0xFFF0ECF7);
        tv.setTextSize(13);
        tv.setPadding(48, 96, 48, 48);
        tv.setText(text.toString());
        scroll.addView(tv);
        setContentView(scroll);
    }

    private void installCrashHandler() {
        final Thread.UncaughtExceptionHandler previous = Thread.getDefaultUncaughtExceptionHandler();
        Thread.setDefaultUncaughtExceptionHandler(new Thread.UncaughtExceptionHandler() {
            @Override
            public void uncaughtException(Thread t, Throwable e) {
                writeCrash(e);
                if (previous != null) {
                    previous.uncaughtException(t, e);
                }
            }
        });
    }

    private String describe(Throwable err) {
        if (err == null) return "null";
        String msg = err.getMessage();
        return err.getClass().getSimpleName() + (msg == null ? "" : (": " + msg));
    }

    private File crashFile() {
        return new File(getFilesDir(), "crash.log");
    }

    private void writeCrash(Throwable err) {
        try {
            StringWriter sw = new StringWriter();
            err.printStackTrace(new PrintWriter(sw));
            FileOutputStream out = new FileOutputStream(crashFile());
            out.write(sw.toString().getBytes(StandardCharsets.UTF_8));
            out.close();
        } catch (Throwable ignored) {
        }
    }

    private String readCrash() {
        try {
            File file = crashFile();
            if (!file.exists()) return "";
            byte[] data = new byte[(int) Math.min(file.length(), 3000)];
            FileInputStream in = new FileInputStream(file);
            int read = in.read(data);
            in.close();
            return read > 0 ? new String(data, 0, read, StandardCharsets.UTF_8) : "";
        } catch (Throwable ignored) {
            return "";
        }
    }

    @Override
    public void onBackPressed() {
        if ("menu".equals(currentScreen) || "splash".equals(currentScreen)) {
            super.onBackPressed();
        } else {
            runJs("window.WH_back && window.WH_back()");
        }
    }

    @Override
    protected void onDestroy() {
        stopHostInternal();
        stopSpeech();
        stopVoice();
        closeSocket();
        super.onDestroy();
    }

    private void runJs(final String code) {
        ui.post(new Runnable() {
            @Override
            public void run() {
                if (web != null) {
                    web.evaluateJavascript(code, null);
                }
            }
        });
    }

    private void toast(final String text) {
        ui.post(new Runnable() {
            @Override
            public void run() {
                Toast.makeText(MainActivity.this, text, Toast.LENGTH_SHORT).show();
            }
        });
    }

    // ------------------------------------------------------------------
    // Hosting (Python server on the phone)
    // ------------------------------------------------------------------
    private String localIp() {
        String fallback = "127.0.0.1";
        String best = null;
        try {
            List<NetworkInterface> interfaces = Collections.list(NetworkInterface.getNetworkInterfaces());
            for (NetworkInterface ni : interfaces) {
                if (!ni.isUp() || ni.isLoopback()) continue;
                String name = ni.getName() == null ? "" : ni.getName().toLowerCase(Locale.ROOT);
                if (name.startsWith("tun") || name.startsWith("rmnet") || name.startsWith("dummy")) continue;
                for (InterfaceAddress ia : ni.getInterfaceAddresses()) {
                    InetAddress addr = ia.getAddress();
                    if (!(addr instanceof Inet4Address) || addr.isLoopbackAddress()) continue;
                    String host = addr.getHostAddress();
                    if (host == null || host.startsWith("169.254.")) continue;
                    if (name.startsWith("wlan") || name.startsWith("ap") || name.startsWith("eth") || name.startsWith("wifi")) {
                        return host;
                    }
                    if (best == null) best = host;
                }
            }
        } catch (Throwable ignored) {
        }
        return best != null ? best : fallback;
    }

    private void startHostInternal(final int players, final int wolves, final int gods,
                                   final boolean portMapping, final int fixedPort) {
        if (!pythonReady) {
            runJs("window.WH.onHostResult(" + JSONObject.quote(
                    "{\"ok\":false,\"error\":\"python unavailable\"}") + ")");
            return;
        }
        acquireNetLocks();
        new Thread(new Runnable() {
            @Override
            public void run() {
                String out;
                try {
                    String ip = localIp();
                    PyObject res = Python.getInstance()
                            .getModule("wolfhall_host")
                            .callAttr("start", players, wolves, gods, ip, portMapping, fixedPort);
                    out = res.toString();
                    JSONObject obj = new JSONObject(out);
                    hosting = obj.optBoolean("ok", false);
                } catch (Throwable t) {
                    out = "{\"ok\":false,\"error\":" + JSONObject.quote(String.valueOf(t.getMessage())) + "}";
                    hosting = false;
                }
                final String payload = out;
                runJs("window.WH.onHostResult(" + JSONObject.quote(payload) + ")");
            }
        }, "wolf-host").start();
    }

    private void stopHostInternal() {
        hosting = false;
        stopMeshInternal();
        releaseNetLocks();
        try {
            Python.getInstance().getModule("wolfhall_host").callAttr("stop");
        } catch (Throwable ignored) {
        }
    }

    // ------------------------------------------------------------------
    // Voice chat (push to talk)
    // ------------------------------------------------------------------
    private void startVoiceChannel(final String host, final int port, final String token) {
        if (Build.VERSION.SDK_INT >= 23
                && checkSelfPermission(Manifest.permission.RECORD_AUDIO) != PackageManager.PERMISSION_GRANTED) {
            pendingVoiceHost = host;
            pendingVoicePort = port;
            pendingVoiceToken = token;
            requestPermissions(new String[]{Manifest.permission.RECORD_AUDIO}, VOICE_REQUEST);
            return;
        }
        stopVoice();
        voice = new VoiceChannel(new VoiceChannel.Listener() {
            @Override
            public void onVoiceStatus(final boolean ok, final String message) {
                runJs("window.WH.onVoice(" + ok + "," +
                        JSONObject.quote(message == null ? "" : message) + ")");
            }
        });
        final VoiceChannel channel = voice;
        new Thread(new Runnable() {
            @Override
            public void run() {
                channel.start(host, port, token);
            }
        }, "wolf-voice-start").start();
    }

    private void stopVoice() {
        if (voice != null) {
            voice.stop();
            voice = null;
        }
    }

    // ------------------------------------------------------------------
    // Speech input
    // ------------------------------------------------------------------
    private void startSpeech(String locale) {
        pendingLocale = (locale == null || locale.isEmpty()) ? "zh-CN" : locale;
        if (Build.VERSION.SDK_INT >= 23
                && checkSelfPermission(Manifest.permission.RECORD_AUDIO) != PackageManager.PERMISSION_GRANTED) {
            requestPermissions(new String[]{Manifest.permission.RECORD_AUDIO}, MIC_REQUEST);
            return;
        }
        if (!SpeechRecognizer.isRecognitionAvailable(this)) {
            runJs("window.WH.onSpeech(false, '', 'unavailable')");
            return;
        }
        stopSpeech();
        recognizer = SpeechRecognizer.createSpeechRecognizer(this);
        recognizer.setRecognitionListener(new RecognitionListener() {
            @Override public void onReadyForSpeech(Bundle params) {}
            @Override public void onBeginningOfSpeech() {}
            @Override public void onRmsChanged(float rmsdB) {}
            @Override public void onBufferReceived(byte[] buffer) {}
            @Override public void onEndOfSpeech() {}
            @Override public void onError(int error) {
                runJs("window.WH.onSpeech(false, '', '" + error + "')");
            }
            @Override public void onResults(Bundle results) {
                ArrayList<String> list = results.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION);
                String text = "";
                if (list != null && !list.isEmpty()) {
                    StringBuilder sb = new StringBuilder();
                    for (int i = 0; i < Math.min(2, list.size()); i++) {
                        if (i > 0) sb.append(" ");
                        sb.append(list.get(i));
                    }
                    text = sb.toString();
                }
                runJs("window.WH.onSpeech(true, " + JSONObject.quote(text) + ", '')");
            }
            @Override public void onPartialResults(Bundle partialResults) {}
            @Override public void onEvent(int eventType, Bundle params) {}
        });
        Intent intent = new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH);
        intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM);
        intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE, pendingLocale);
        intent.putExtra(RecognizerIntent.EXTRA_MAX_RESULTS, 3);
        intent.putExtra(RecognizerIntent.EXTRA_PARTIAL_RESULTS, false);
        intent.putExtra(RecognizerIntent.EXTRA_CALLING_PACKAGE, getPackageName());
        try {
            recognizer.startListening(intent);
            runJs("window.WH.onSpeechStart && window.WH.onSpeechStart()");
        } catch (Exception e) {
            runJs("window.WH.onSpeech(false, '', 'error')");
        }
    }

    private void stopSpeech() {
        if (recognizer != null) {
            try {
                recognizer.cancel();
                recognizer.destroy();
            } catch (Exception ignored) {
            }
            recognizer = null;
        }
    }

    @Override
    public void onRequestPermissionsResult(int requestCode, String[] permissions, int[] grantResults) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults);
        if (requestCode == MIC_REQUEST) {
            if (grantResults.length > 0 && grantResults[0] == PackageManager.PERMISSION_GRANTED) {
                startSpeech(pendingLocale);
            } else {
                runJs("window.WH.onSpeech(false, '', 'denied')");
            }
        } else if (requestCode == VOICE_REQUEST) {
            if (grantResults.length > 0 && grantResults[0] == PackageManager.PERMISSION_GRANTED
                    && pendingVoiceHost != null) {
                String host = pendingVoiceHost;
                int port = pendingVoicePort;
                String token = pendingVoiceToken;
                pendingVoiceHost = null;
                startVoiceChannel(host, port, token);
            } else {
                runJs("window.WH.onVoice(false,'permission')");
            }
        }
    }

    // ------------------------------------------------------------------
    // Network bridge
    // ------------------------------------------------------------------
    private void openSocket(final String host, final int port, final String hello) {
        closeSocket();
        new Thread(new Runnable() {
            @Override
            public void run() {
                try {
                    Socket s = new Socket();
                    s.connect(new InetSocketAddress(host, port), 7000);
                    s.setTcpNoDelay(true);
                    s.setSoTimeout(0);
                    BufferedReader in = new BufferedReader(
                            new InputStreamReader(s.getInputStream(), StandardCharsets.UTF_8));
                    BufferedWriter out = new BufferedWriter(
                            new OutputStreamWriter(s.getOutputStream(), StandardCharsets.UTF_8));
                    synchronized (MainActivity.this) {
                        socket = s;
                        writer = out;
                        netOpen = true;
                    }
                    sendLine(hello);
                    runJs("window.WH.onLink('open','')");
                    String line;
                    while ((line = in.readLine()) != null) {
                        runJs("window.WH.onNet(" + JSONObject.quote(line) + ")");
                    }
                    finishClose("eof");
                } catch (Exception e) {
                    finishClose(e.getMessage() == null ? "error" : e.getMessage());
                }
            }
        }, "wolf-net").start();
    }

    private synchronized void sendLine(String line) {
        if (writer == null) return;
        try {
            writer.write(line);
            writer.write("\n");
            writer.flush();
        } catch (Exception ignored) {
        }
    }

    private void finishClose(String reason) {
        boolean wasOpen;
        synchronized (this) {
            wasOpen = netOpen || socket != null;
            netOpen = false;
            closeSocketLocked();
        }
        if (wasOpen) {
            runJs("window.WH.onLink('closed'," + JSONObject.quote(reason == null ? "" : reason) + ")");
        }
    }

    private synchronized void closeSocketLocked() {
        try {
            if (writer != null) writer.close();
        } catch (Exception ignored) {
        }
        try {
            if (socket != null) socket.close();
        } catch (Exception ignored) {
        }
        writer = null;
        socket = null;
        netOpen = false;
    }

    private synchronized void closeSocket() {
        closeSocketLocked();
    }

    // ------------------------------------------------------------------
    // Keep the tunnel alive while the app is in the background
    // ------------------------------------------------------------------
    /**
     * Android freezes/sleeps a backgrounded app and can drop its sockets; a
     * hosting phone that the player puts down to type the code on the PC must
     * keep its EasyTier instance running, so hold a partial wake lock and a
     * high-performance Wi-Fi lock while a room is open.
     */
    private void acquireNetLocks() {
        try {
            if (wakeLock == null) {
                PowerManager pm = (PowerManager) getSystemService(POWER_SERVICE);
                wakeLock = pm.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "wolfhall:room");
                wakeLock.setReferenceCounted(false);
            }
            if (!wakeLock.isHeld()) {
                wakeLock.acquire();
            }
        } catch (Throwable t) {
            Log.w("WolfMesh", "wake lock failed: " + MeshBridge.describe(t));
        }
        try {
            if (wifiLock == null) {
                WifiManager wm =
                        (WifiManager) getApplicationContext().getSystemService(WIFI_SERVICE);
                wifiLock = wm.createWifiLock(WifiManager.WIFI_MODE_FULL_HIGH_PERF, "wolfhall:mesh");
                wifiLock.setReferenceCounted(false);
            }
            if (!wifiLock.isHeld()) {
                wifiLock.acquire();
            }
        } catch (Throwable t) {
            Log.w("WolfMesh", "wifi lock failed: " + MeshBridge.describe(t));
        }
    }

    private void releaseNetLocks() {
        try {
            if (wakeLock != null && wakeLock.isHeld()) {
                wakeLock.release();
            }
        } catch (Throwable ignored) {
            // nothing to do
        }
        try {
            if (wifiLock != null && wifiLock.isHeld()) {
                wifiLock.release();
            }
        } catch (Throwable ignored) {
            // nothing to do
        }
    }

    // ------------------------------------------------------------------
    // Mesh (P2P) hosting and joining, backed by libwolfmesh.so
    // ------------------------------------------------------------------
    private volatile boolean meshOn = false;
    private PowerManager.WakeLock wakeLock;
    private WifiManager.WifiLock wifiLock;

    private void sendHostResult(String payload) {
        hostResultSent = true;
        FileLog.write("HOST", "result: " + payload);
        runJs("window.WH.onHostResult(" + JSONObject.quote(payload) + ")");
    }

    /** The room must open even if the relay never answers: fall back to LAN. */
    private void armHostWatchdog(final long millis) {
        new Thread(new Runnable() {
            @Override
            public void run() {
                try {
                    Thread.sleep(millis);
                } catch (InterruptedException e) {
                    return;
                }
                if (hostResultSent) return;
                FileLog.write("HOST", "watchdog: no host result after " + millis + " ms, falling back");
                String payload = "{\"ok\":false,\"error\":\"relay timeout\"}";
                try {
                    payload = Python.getInstance().getModule("wolfhall_host")
                            .callAttr("fallback_lan").toString();
                } catch (Throwable t) {
                    FileLog.write("HOST", "fallback_lan failed: " + MeshBridge.describe(t));
                }
                try {
                    JSONObject obj = new JSONObject(payload);
                    obj.put("mesh", false).put("mesh_error", "relay timeout");
                    payload = obj.toString();
                } catch (Throwable ignored) {
                    // keep whatever Python returned
                }
                sendHostResult(payload);
            }
        }, "wolf-host-watchdog").start();
    }

    private void startHostMeshInternal(final int players, final int wolves, final int gods,
                                       final String node, final boolean portMapping, final int fixedPort) {
        if (!pythonReady) {
            sendHostResult("{\"ok\":false,\"error\":\"python unavailable\"}");
            return;
        }
        hostResultSent = false;
        armHostWatchdog(22000L);
        FileLog.write("HOST", "startHostMesh players=" + players + " broker=" + (node == null ? "" : node));
        new Thread(new Runnable() {
            @Override
            public void run() {
                String payload = null;
                String instance = "wolfhall-host";
                acquireNetLocks();
                try {
                    String ip = localIp();
                    long t0 = System.currentTimeMillis();
                    payload = Python.getInstance().getModule("wolfhall_host")
                            .callAttr("start", players, wolves, gods, ip, portMapping, fixedPort)
                            .toString();
                    FileLog.write("HOST", "python room start in " + (System.currentTimeMillis() - t0)
                            + " ms: " + payload);
                    JSONObject room = new JSONObject(payload);
                    if (!room.optBoolean("ok", false)) {
                        sendHostResult(payload);
                        return;
                    }
                    int port = room.optInt("port", 0);
                    int voice = room.optInt("voice_port", 0);
                    String planJson = Python.getInstance().getModule("wolfgame.mobile_mesh")
                            .callAttr("start_relay", port, voice, brokerParam(node)).toString();
                    JSONObject plan = new JSONObject(planJson);
                    if (!plan.optBoolean("ok", false)) {
                        throw new IllegalStateException(plan.optString("error", "relay failed"));
                    }
                    String code = plan.getString("code");
                    // Keep the LAN code until the tunnel is up: a guest dialling
                    // the forward early gets a socket that accepts and then stays
                    // silent, which looks like an endless "connecting to host".
                    try {
                        Python.getInstance().getModule("wolfhall_host")
                                .callAttr("set_key", plan.optString("key", ""));
                    } catch (Throwable t) {
                        Log.w("WolfMesh", "room key not set: " + MeshBridge.describe(t));
                    }
                    room.put("mesh", true)
                            .put("mesh_key", plan.optString("key", ""))
                            .put("mesh_code", code)
                            .put("mesh_instance", instance)
                            .put("mesh_node", node == null ? "" : node);
                    hosting = true;
                    meshOn = true;
                    sendHostResult(room.toString());
                    FileLog.write("HOST", "relay up, code=" + code);
                    // the relay connection is already established, so the meshes
                    // "up" state is immediate (watchMesh polls EasyTier, which is
                    // no longer used for this transport)
                    runJs("window.WH.onMesh('up','',0,'relay')");
                } catch (Throwable t) {
                    String err = MeshBridge.describe(t);
                    Log.w("WolfMesh", "host mesh failed: " + err);
                    meshOn = false;
                    String fallback = null;
                    try {
                        fallback = Python.getInstance().getModule("wolfhall_host")
                                .callAttr("fallback_lan").toString();
                        hosting = true;
                    } catch (Throwable ignored) {
                        fallback = payload;
                    }
                    if (fallback == null || fallback.isEmpty()) fallback = payload;
                    if (fallback == null) {
                        fallback = "{\"ok\":false,\"error\":" + JSONObject.quote(err) + "}";
                    }
                    try {
                        JSONObject obj = new JSONObject(fallback);
                        obj.put("mesh", false).put("mesh_error", err);
                        fallback = obj.toString();
                    } catch (Throwable ignored) {
                        // keep the payload as it came back from Python
                    }
                    sendHostResult(fallback);
                }
            }
        }, "wolf-host-mesh").start();
    }

    private void watchMesh(final String instance, final String meshCode) {
        new Thread(new Runnable() {
            @Override
            public void run() {
                long deadline = System.currentTimeMillis() + 45000;
                while (System.currentTimeMillis() < deadline) {
                    if (MeshBridge.isRunning(instance)) {
                        try {
                            Python.getInstance().getModule("wolfhall_host").callAttr("set_code", meshCode);
                        } catch (Throwable t) {
                            Log.w("WolfMesh", "publishing mesh code failed: " + MeshBridge.describe(t));
                        }
                        runJs("window.WH.onMesh('up',''," + MeshBridge.peerCount(instance) + ","
                                + JSONObject.quote(MeshBridge.peerSummary(instance)) + ")");
                        return;
                    }
                    try {
                        Thread.sleep(1200);
                    } catch (InterruptedException e) {
                        return;
                    }
                }
                String err = MeshBridge.errorOf(instance);
                if (err == null || err.isEmpty()) err = "mesh did not come up";
                Log.w("WolfMesh", "mesh watchdog: " + err);
                stopMeshInternal();
                try {
                    Python.getInstance().getModule("wolfhall_host").callAttr("fallback_lan");
                } catch (Throwable ignored) {
                    // the LAN room keeps working either way
                }
                runJs("window.WH.onMesh('failed'," + JSONObject.quote(err) + ")");
            }
        }, "wolf-mesh-watch").start();
    }

    private void joinMeshInternal(final String code, final String node) {
        if (!pythonReady) {
            runJs("window.WH.onMeshJoin(false,0," + JSONObject.quote("python unavailable") + ")");
            return;
        }
        new Thread(new Runnable() {
            @Override
            public void run() {
                int local = 0;
                acquireNetLocks();
                try {
                    String planJson = Python.getInstance().getModule("wolfgame.mobile_mesh")
                            .callAttr("join_relay", code, brokerParam(node)).toString();
                    JSONObject plan = new JSONObject(planJson);
                    if (!plan.optBoolean("ok", false)) {
                        throw new IllegalStateException(plan.optString("error", "relay failed"));
                    }
                    local = plan.optInt("local_port", 0);
                    meshOn = true;
                    runJs("window.WH.onMeshJoin(true," + local + "," + JSONObject.quote("") + ","
                            + JSONObject.quote(plan.optString("key", "")) + ","
                            + plan.optInt("voice_port", 0) + ")");
                } catch (Throwable t) {
                    String err = MeshBridge.describe(t);
                    Log.w("WolfMesh", "join mesh failed: " + err);
                    stopMeshInternal();
                    runJs("window.WH.onMeshJoin(false," + local + "," + JSONObject.quote(err) + ")");
                }
            }
        }, "wolf-join-mesh").start();
    }

    private boolean waitTcp(String host, int port, long timeoutMs) {
        long deadline = System.currentTimeMillis() + timeoutMs;
        while (System.currentTimeMillis() < deadline) {
            Socket probe = new Socket();
            try {
                probe.connect(new InetSocketAddress(host, port), 1200);
                return true;
            } catch (Exception ignored) {
                // not listening yet
            } finally {
                try {
                    probe.close();
                } catch (Exception ignored) {
                    // nothing to do
                }
            }
            try {
                Thread.sleep(500);
            } catch (InterruptedException e) {
                return false;
            }
        }
        return false;
    }

    /** Hand the current run's log to QQ / WeChat / anything that accepts text. */
    private void shareLogInternal() {
        java.io.File file = logFile != null ? logFile : FileLog.current();
        if (file == null || !file.isFile()) {
            runJs("window.WH.onLogShared(false,'no log')");
            return;
        }
        try {
            android.net.Uri uri = new android.net.Uri.Builder()
                    .scheme("content")
                    .authority(LogProvider.AUTHORITY)
                    .appendPath(file.getName())
                    .build();
            android.content.Intent send = new android.content.Intent(android.content.Intent.ACTION_SEND);
            send.setType("text/plain");
            send.putExtra(android.content.Intent.EXTRA_SUBJECT, "Wolf Hall log " + file.getName());
            send.putExtra(android.content.Intent.EXTRA_STREAM, uri);
            send.putExtra(android.content.Intent.EXTRA_TEXT, "Wolf Hall · 狼人酒馆 运行日志");
            send.addFlags(android.content.Intent.FLAG_GRANT_READ_URI_PERMISSION);
            final android.content.Intent chooser =
                    android.content.Intent.createChooser(send, "分享日志");
            chooser.addFlags(android.content.Intent.FLAG_ACTIVITY_NEW_TASK);
            ui.post(new Runnable() {
                @Override
                public void run() {
                    startActivity(chooser);
                    runJs("window.WH.onLogShared(true,'')");
                }
            });
            FileLog.write("SHARE", "log shared: " + file.getName());
        } catch (Throwable t) {
            FileLog.write("SHARE", "failed: " + MeshBridge.describe(t));
            runJs("window.WH.onLogShared(false," + JSONObject.quote(MeshBridge.describe(t)) + ")");
        }
    }

    private void stopMeshInternal() {
        meshOn = false;
        try {
            Python.getInstance().getModule("wolfgame.mobile_mesh").callAttr("stop_relay");
        } catch (Throwable ignored) {
            // not running
        }
    }

    /** The relay needs no native library, so P2P is always available now. */
    private static String brokerParam(String node) {
        return "";  // Python falls back to the default public broker
    }

    // ------------------------------------------------------------------
    // JS bridge object
    // ------------------------------------------------------------------
    public class Bridge {
        @JavascriptInterface
        public void connect(String host, int port, String hello) {
            openSocket(host, port, hello);
        }

        @JavascriptInterface
        public void send(String line) {
            sendLine(line);
        }

        @JavascriptInterface
        public void disconnect() {
            closeSocket();
            releaseNetLocks();
        }

        @JavascriptInterface
        public boolean connected() {
            return netOpen;
        }

        @JavascriptInterface
        public void startHost(int players, int wolves, int gods) {
            startHostInternal(players, wolves, gods, true, 0);
        }

        @JavascriptInterface
        public void startHostNat(int players, int wolves, int gods, boolean portMapping) {
            startHostInternal(players, wolves, gods, portMapping, 0);
        }

        @JavascriptInterface
        public void startHostOpts(int players, int wolves, int gods, boolean portMapping, int fixedPort) {
            startHostInternal(players, wolves, gods, portMapping, fixedPort);
        }

        @JavascriptInterface
        public void startHostMesh(int players, int wolves, int gods, String node, boolean portMapping, int fixedPort) {
            FileLog.write("UI", "create room (relay) players=" + players);
            startHostMeshInternal(players, wolves, gods, node, portMapping, fixedPort);
        }

        @JavascriptInterface
        public void joinMesh(String code, String node) {
            joinMeshInternal(code, node);
        }

        @JavascriptInterface
        public void stopMesh() {
            stopMeshInternal();
        }

        @JavascriptInterface
        public boolean meshAvailable() {
            return true;  // relay needs no native library
        }

        @JavascriptInterface
        public void logUi(String tag, String msg) {
            FileLog.write(tag == null ? "UI" : tag, msg == null ? "" : msg);
        }

        @JavascriptInterface
        public void shareLog() {
            shareLogInternal();
        }

        @JavascriptInterface
        public String logPath() {
            return logFile == null ? "" : logFile.getAbsolutePath();
        }

        @JavascriptInterface
        public String meshState() {
            return MeshBridge.infos();
        }

        @JavascriptInterface
        public boolean pythonReady() {
            return pythonReady;
        }

        @JavascriptInterface
        public String startupError() {
            return startupError == null ? "" : startupError;
        }

        @JavascriptInterface
        public String crashLog() {
            return readCrash();
        }

        @JavascriptInterface
        public void stopHost() {
            new Thread(new Runnable() {
                @Override
                public void run() {
                    stopHostInternal();
                }
            }, "wolf-host-stop").start();
        }

        @JavascriptInterface
        public boolean isHosting() {
            return hosting;
        }

        @JavascriptInterface
        public String hostAddress() {
            return localIp();
        }

        @JavascriptInterface
        public String prefs() {
            SharedPreferences sp = getSharedPreferences("wolfhall", MODE_PRIVATE);
            return sp.getString("profile", "");
        }

        @JavascriptInterface
        public void savePrefs(String json) {
            SharedPreferences sp = getSharedPreferences("wolfhall", MODE_PRIVATE);
            sp.edit().putString("profile", json).apply();
        }

        @JavascriptInterface
        public void setScreen(String name) {
            currentScreen = name == null ? "" : name;
        }

        @JavascriptInterface
        public void exitApp() {
            ui.post(new Runnable() {
                @Override
                public void run() {
                    finish();
                }
            });
        }

        @JavascriptInterface
        public void toast(String text) {
            toast(text);
        }

        @JavascriptInterface
        public void speech(String locale) {
            startSpeech(locale);
        }

        @JavascriptInterface
        public void voiceStart(String host, int port, String token) {
            startVoiceChannel(host, port, token);
        }

        @JavascriptInterface
        public void voiceStop() {
            stopVoice();
        }

        @JavascriptInterface
        public void voiceTalk(boolean on) {
            VoiceChannel channel = voice;
            if (channel != null) channel.setTalking(on);
        }

        @JavascriptInterface
        public boolean voiceRunning() {
            VoiceChannel channel = voice;
            return channel != null && channel.isRunning();
        }

        @JavascriptInterface
        public boolean hasSpeech() {
            return SpeechRecognizer.isRecognitionAvailable(MainActivity.this);
        }

        @JavascriptInterface
        public String locale() {
            Locale l = Locale.getDefault();
            return l == null ? "zh-CN" : l.toLanguageTag();
        }

        @JavascriptInterface
        public String device() {
            return Build.MANUFACTURER + " " + Build.MODEL;
        }
    }
}
