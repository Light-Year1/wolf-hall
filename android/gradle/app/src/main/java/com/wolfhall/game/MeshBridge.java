package com.wolfhall.game;

import android.util.Log;

import com.easytier.jni.EasyTierJNI;

/**
 * Defensive wrapper around the EasyTier core that ships as {@code libwolfmesh.so}.
 *
 * <p>The library is only needed for P2P rooms, so a device where it fails to load
 * must still be able to host and join over the LAN: every call here swallows
 * errors and reports them through a return value or a log line instead of
 * throwing into the WebView bridge.
 */
final class MeshBridge {

    private static final String TAG = "WolfMesh";
    private static Boolean loaded = null;

    private MeshBridge() {}

    static synchronized boolean available() {
        if (loaded != null) return loaded.booleanValue();
        boolean ok;
        try {
            System.loadLibrary("wolfmesh");
            ok = true;
        } catch (Throwable t) {
            Log.e(TAG, "loadLibrary(wolfmesh) failed: " + describe(t));
            ok = false;
        }
        loaded = Boolean.valueOf(ok);
        Log.i(TAG, "mesh library available=" + ok);
        return ok;
    }

    static int run(String toml) {
        try {
            return EasyTierJNI.runNetworkInstance(toml);
        } catch (Throwable t) {
            Log.e(TAG, "runNetworkInstance threw: " + describe(t));
            return -1;
        }
    }

    static void stopAll() {
        try {
            EasyTierJNI.retainNetworkInstance(null);
        } catch (Throwable t) {
            Log.w(TAG, "stopAll failed: " + describe(t));
        }
    }

    static String lastError() {
        try {
            String msg = EasyTierJNI.getLastError();
            return msg == null ? "" : msg;
        } catch (Throwable t) {
            return describe(t);
        }
    }

    static String infos() {
        try {
            String json = EasyTierJNI.collectNetworkInfos();
            return json == null ? "{}" : json;
        } catch (Throwable t) {
            Log.w(TAG, "collectNetworkInfos failed: " + describe(t));
            return "{}";
        }
    }

    /** True once the instance reports itself running with a virtual address. */
    static boolean isRunning(String instance) {
        if (instance == null || instance.isEmpty()) return false;
        try {
            org.json.JSONObject root = new org.json.JSONObject(infos());
            org.json.JSONObject map = root.optJSONObject("map");
            if (map == null) return false;
            org.json.JSONObject info = map.optJSONObject(instance);
            if (info == null) return false;
            if (!info.optBoolean("running", false)) return false;
            return info.optJSONObject("my_node_info") != null;
        } catch (Throwable t) {
            return false;
        }
    }

    static String errorOf(String instance) {
        try {
            org.json.JSONObject root = new org.json.JSONObject(infos());
            org.json.JSONObject map = root.optJSONObject("map");
            if (map == null) return "";
            org.json.JSONObject info = map.optJSONObject(instance);
            if (info == null) return "";
            String err = info.optString("error_msg", "");
            return err == null ? "" : err;
        } catch (Throwable t) {
            return "";
        }
    }


    /** Connected peers + known routes; both grow once the tunnel is usable. */
    static int peerCount(String instance) {
        try {
            org.json.JSONObject root = new org.json.JSONObject(infos());
            org.json.JSONObject map = root.optJSONObject("map");
            if (map == null) return 0;
            org.json.JSONObject info = map.optJSONObject(instance == null ? "" : instance);
            if (info == null) return 0;
            int peers = 0;
            org.json.JSONObject mine = info.optJSONObject("my_node_info");
            if (mine != null) {
                org.json.JSONArray list = mine.optJSONArray("peers");
                if (list != null) peers += list.length();
            }
            org.json.JSONArray routes = info.optJSONArray("routes");
            if (routes != null) peers += routes.length();
            return peers;
        } catch (Throwable t) {
            return 0;
        }
    }


    /** Human-readable list of known peers/routes, for the lobby diagnostics. */
    static String peerSummary(String instance) {
        StringBuilder out = new StringBuilder();
        try {
            org.json.JSONObject root = new org.json.JSONObject(infos());
            org.json.JSONObject map = root.optJSONObject("map");
            if (map == null) return "";
            org.json.JSONObject info = map.optJSONObject(instance == null ? "" : instance);
            if (info == null) return "";
            org.json.JSONArray routes = info.optJSONArray("routes");
            if (routes == null) return "";
            for (int i = 0; i < routes.length() && out.length() < 160; i++) {
                org.json.JSONObject route = routes.optJSONObject(i);
                if (route == null) continue;
                String ip = route.optString("ipv4_addr", "");
                String host = route.optString("hostname", "");
                if (out.length() > 0) out.append(' ');
                out.append(ip.isEmpty() ? "?" : ip);
                if (!host.isEmpty()) out.append('(').append(host).append(')');
            }
        } catch (Throwable t) {
            return "";
        }
        return out.toString();
    }

    static String describe(Throwable t) {
        String msg = t.getMessage();
        return (t.getClass().getSimpleName() + (msg == null ? "" : ": " + msg)).trim();
    }
}
