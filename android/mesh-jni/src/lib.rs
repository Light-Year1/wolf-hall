//! One shared library (`libwolfmesh.so`) for Android.
//!
//! EasyTier ships two separate crates for embedding:
//!
//! * `easytier-ffi` — a C ABI (`run_network_instance`, `collect_network_infos`, …)
//! * `easytier-android-jni` — the JNI surface used by the Android app, which
//!   *calls into* that C ABI through an `extern "C"` block but does not link it
//!
//! Building them separately produces a JNI library with undefined symbols that
//! only resolves if both `.so` files happen to be loaded in the right order.
//! Linking both source files into a single crate gives one self-contained
//! library: no load-order requirement, no duplicate copy of EasyTier in memory.
//!
//! `src/upstream/*.rs` are verbatim copies of
//! `easytier-contrib/easytier-ffi/src/lib.rs` and
//! `easytier-contrib/easytier-android-jni/src/lib.rs` from EasyTier 2.6.4
//! (LGPL-3.0). Re-copy them when bumping the vendored version.

#[allow(dead_code)]
#[path = "upstream/ffi.rs"]
mod ffi;

#[allow(dead_code)]
#[path = "upstream/jni.rs"]
mod jni;
