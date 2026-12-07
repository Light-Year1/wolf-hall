package com.easytier.jni;

/**
 * Native surface of {@code libwolfmesh.so}.
 *
 * <p>This class only matters by its <em>name and method signatures</em>: the JNI
 * symbols are {@code Java_com_easytier_jni_EasyTierJNI_&lt;method&gt;}, which is
 * whatever EasyTier's own {@code easytier-android-jni} crate exports. The
 * signatures here must match that crate exactly — in particular
 * {@link #collectNetworkInfos()} takes no arguments even though the upstream
 * Kotlin sample declares a {@code maxLength} parameter.
 *
 * <p>Config strings are EasyTier TOML, the same format the desktop app writes
 * for the CLI.
 */
public final class EasyTierJNI {

    private EasyTierJNI() {}

    public static native int setTunFd(String instanceName, int fd);

    public static native int parseConfig(String config);

    public static native int runNetworkInstance(String config);

    /** Keep only the listed instances; {@code null} or empty stops everything. */
    public static native int retainNetworkInstance(String[] instanceNames);

    /** JSON map of instance name to running info, or null on failure. */
    public static native String collectNetworkInfos();

    public static native String getLastError();
}
