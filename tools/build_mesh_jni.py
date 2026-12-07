"""Build libwolfmesh.so (EasyTier 2.6.4 core + JNI) for Android.

The phone cannot exec the EasyTier CLI, so the core is linked into one shared
library and driven through JNI.  This script is the whole recipe:

1. fetch the pinned EasyTier sources into ``.tmp/etsrc/EasyTier-2.6.4``
2. vendor the git dependencies EasyTier pulls straight from GitHub (this host
   cannot reach github.com, and cargo's libgit2 transport has no mirror knob),
   then rewrite those dependency lines to path dependencies
3. build ``android/mesh-jni`` with cargo-ndk for the ABI we ship
4. copy the result into ``android/gradle/app/src/main/jniLibs/<abi>/``

Run it only when the library needs to change; the APK build just consumes the
``.so`` that is already in ``jniLibs``.  Windows-only by design (that is the
build machine); the produced library is not.

Usage:  python tools/build_mesh_jni.py [--abi arm64-v8a] [--rebuild]
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import tarfile
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TMP = ROOT / ".tmp"
SRC = TMP / "etsrc" / "EasyTier-2.6.4"
VENDOR = TMP / "vendor"
JNI_LIBS = ROOT / "android" / "gradle" / "app" / "src" / "main" / "jniLibs"
CRATE = ROOT / "android" / "mesh-jni"
PROTOC = TMP / "protoc" / "bin" / "protoc.exe"
LIBCLANG = ROOT / ".venv" / "Lib" / "site-packages" / "clang" / "native"

ET_VERSION = "2.6.4"
ET_ZIP = f"https://gh-proxy.com/https://github.com/EasyTier/EasyTier/archive/refs/tags/v{ET_VERSION}.zip"
MIRROR = "https://gh-proxy.com/https://github.com/{repo}/archive/{rev}.tar.gz"

# repo -> (rev, directory inside the archive that holds the crate)
GIT_DEPS = {
    "EasyTier/http_req": ("b10aa9fc0db3067cc3d2174683a87250b80a1ea9", "http_req-src", ""),
    "EasyTier/kcp-sys": ("94964794caaed5d388463137da59b97499619e5f", "kcp-sys", ""),
    "EasyTier/service-manager-rs": ("5eb28f7a686858eea4f4933534ed989d3b71dc2a", "service-manager-rs", ""),
    "smoltcp-rs/smoltcp": ("0a926767a68bc88d5512afefa7529c5ecdade4ea", "smoltcp", ""),
    "easytier/thunk": ("cbbeec75a66b7b3cf0824ae890d9d06bcfb9d1f3", "thunk", "thunk-rs"),
    "EasyTier/rust-tun": ("12378839e7985283df0e4fb536b7137230356db5", "rust-tun", ""),
    "EasyTier/windivert-rust": ("adcc56d1550f7b5377ec2b3429f413ee24a77375", "windivert-rust", "windivert"),
}

# Cargo.toml dependency line -> vendored directory (relative to the easytier crate)
URL_MAP = {
    "EasyTier/http_req.git": "http_req-src",
    "EasyTier/kcp-sys": "kcp-sys",
    "EasyTier/service-manager-rs.git": "service-manager-rs",
    "smoltcp-rs/smoltcp.git": "smoltcp",
    "easytier/thunk.git": "thunk/thunk-rs",
    "EasyTier/rust-tun": "rust-tun",
    "EasyTier/windivert-rust.git": "windivert-rust/windivert",
}

# The release zip matters: protoc needs the bundled include/google/protobuf/*.proto
# well-known types on its search path, which the bare .exe from Maven does not have.
PROTOC_URL = "https://gh-proxy.com/https://github.com/protocolbuffers/protobuf/releases/download/v25.3/protoc-25.3-win64.zip"

READY = 1 << 20  # 1 MiB is plenty for every archive we fetch here


def log(msg: str) -> None:
    print(f"[mesh-jni] {msg}", flush=True)


def download(url: str, dest: Path, minimum: int = READY) -> None:
    if dest.exists() and dest.stat().st_size >= minimum:
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    log(f"download {url}")
    tmp = dest.with_suffix(dest.suffix + ".part")
    with urllib.request.urlopen(url, timeout=180) as resp, open(tmp, "wb") as fh:
        shutil.copyfileobj(resp, fh)
    if tmp.stat().st_size < minimum:
        tmp.unlink()
        raise RuntimeError(f"download too small: {url}")
    os.replace(tmp, dest)


def ensure_easytier() -> None:
    if (SRC / "easytier" / "Cargo.toml").is_file():
        return
    zip_path = TMP / f"EasyTier-{ET_VERSION}.zip"
    download(ET_ZIP, zip_path, minimum=1_000_000)
    log(f"extract {zip_path.name}")
    with zipfile.ZipFile(zip_path) as zf:
        zf.extractall(TMP / "etsrc")
    if not (SRC / "easytier" / "Cargo.toml").is_file():
        raise RuntimeError("unexpected archive layout")


def ensure_vendored() -> None:
    for repo, (rev, dirname, sub) in GIT_DEPS.items():
        target = VENDOR / dirname
        if target.is_dir() and any(target.rglob("Cargo.toml")):
            continue
        tar = TMP / f"{dirname}.tar.gz"
        download(MIRROR.format(repo=repo, rev=rev), tar, minimum=5_000)
        log(f"extract {dirname}")
        with tarfile.open(tar) as tf:
            tf.extractall(VENDOR)
        extracted = next((p for p in VENDOR.iterdir() if p.name.startswith(dirname + "-")), None)
        if extracted is None:
            raise RuntimeError(f"unexpected archive layout for {repo}")
        os.replace(extracted, target)
        if dirname == "kcp-sys":
            ensure_kcp_submodule(target)
            patch_kcp_build_script(target)


def patch_kcp_build_script(kcp_sys: Path) -> None:
    """Let the build script take clang args from the environment.

    Upstream relies on bindgen's ``BINDGEN_EXTRA_CLANG_ARGS``, which is ignored
    for this cross build; passing the NDK sysroot through ``clang_args`` works.
    """
    build_rs = kcp_sys / "build.rs"
    text = build_rs.read_text(encoding="utf-8")
    if "KCP_SYS_CLANG_ARGS" in text:
        return
    old = '        .clang_args(extra_header_paths.iter().map(|p| format!("-I{}", p)))'
    new = (
        old
        + '\n        .clang_args(\n'
        + '            std::env::var("KCP_SYS_CLANG_ARGS")\n'
        + '                .unwrap_or_default()\n'
        + '                .split_whitespace(),\n'
        + '        )'
    )
    if old not in text:
        raise RuntimeError("kcp-sys build.rs layout changed")
    build_rs.write_text(text.replace(old, new, 1), encoding="utf-8")
    log("kcp-sys build script patched for clang args")


def ensure_kcp_submodule(kcp_sys: Path) -> None:
    """kcp-sys compiles the ``kcp`` git submodule, which GitHub tarballs omit."""
    dest = kcp_sys / "kcp"
    if (dest / "ikcp.c").is_file():
        return
    tar = TMP / "kcp-master.tar.gz"
    download(MIRROR.format(repo="skywind3000/kcp", rev="refs/heads/master"), tar, minimum=50_000)
    log("extract kcp submodule")
    with tarfile.open(tar) as tf:
        members = [m for m in tf.getmembers() if m.name.endswith(("/ikcp.c", "/ikcp.h"))]
        if len(members) != 2:
            raise RuntimeError("kcp archive layout changed")
        dest.mkdir(parents=True, exist_ok=True)
        for member in members:
            member.name = Path(member.name).name
            tf.extract(member, dest)


def patch_manifest() -> None:
    """Point EasyTier's GitHub-only git deps at the vendored copies."""
    man = SRC / "easytier" / "Cargo.toml"
    text = man.read_text(encoding="utf-8")
    if "../../../vendor/" in text:
        return
    import re

    text = re.sub(r'(git = "https://github\.com/[^"]+"), (?:rev|branch) = "[^"]*"', r"\1", text)
    for url, folder in URL_MAP.items():
        text, n = re.subn(
            r'git = "https://github\.com/' + re.escape(url) + r'"',
            f'path = "../../../vendor/{folder}"',
            text,
        )
        if not n:
            raise RuntimeError(f"dependency not found in Cargo.toml: {url}")
    man.write_text(text, encoding="utf-8")
    log("manifest patched to vendored path dependencies")


def ensure_protoc() -> None:
    if PROTOC.exists() and PROTOC.stat().st_size > READY:
        return
    archive = TMP / "protoc.zip"
    download(PROTOC_URL, archive, minimum=1_000_000)
    log("extract protoc")
    with zipfile.ZipFile(archive) as zf:
        zf.extractall(TMP / "protoc")


def build(abi: str, ndk: Path, rebuild: bool) -> Path:
    # The host toolchain is windows-gnu; its self-contained binutils lack an
    # assembler, which dlltool needs for windows-sys' `raw-dylib` import
    # libraries.  .tools/mingw/bin holds a full binutils (see --fetch-binutils
    # hint in the error below) and must win the PATH lookup.
    mingw = ROOT / ".tools" / "mingw" / "mingw64" / "bin"
    if not (mingw / "as.exe").is_file():
        raise SystemExit(
            "missing .tools/mingw/mingw64/bin/as.exe — dlltool (raw-dylib) needs a GNU assembler.\n"
            "Fetch a MinGW-w64 binutils bundle and extract as.exe/dlltool.exe/*.dll into it, e.g.\n"
            "  https://github.com/niXman/mingw-builds-binaries/releases (x86_64 ... .7z)"
        )
    llvm = ndk / "toolchains" / "llvm" / "prebuilt" / "windows-x86_64"
    env = dict(os.environ)
    env.update(
        {
            "CARGO_HOME": str(ROOT / ".tools" / "cargo"),
            "RUSTUP_HOME": str(ROOT / ".tools" / "rustup"),
            "PATH": os.pathsep.join(
                [str(ROOT / ".tools" / "cargo" / "bin"), str(mingw)]
                + [env.get("PATH", "")]
            ),
            "ANDROID_HOME": str(ROOT / ".android" / "sdk"),
            "ANDROID_NDK_HOME": str(ndk),
            "CARGO_TARGET_DIR": str(TMP / "etbuild"),
            "PROTOC": str(PROTOC),
            # kcp-sys runs bindgen; it needs libclang, which `pip install libclang`
            # drops into the test virtualenv.
            "LIBCLANG_PATH": str(LIBCLANG),
            # bindgen (kcp-sys) parses ikcp.h with the host libclang, so point it
            # at the NDK sysroot and target triple explicitly.
            "KCP_SYS_CLANG_ARGS": " ".join(
                ["--target=aarch64-linux-android24", f"--sysroot={llvm / 'sysroot'}"]
                + [f"-I{llvm / 'sysroot' / 'usr' / 'include'}"]
                + [f"-I{llvm / 'sysroot' / 'usr' / 'include' / 'aarch64-linux-android'}"]
                # libclang from pip ships no builtin headers; borrow the NDK's
                # `-I`, not `-isystem`: libclang only honoured the former here
                + [f"-I{next(iter(sorted((llvm / 'lib' / 'clang').glob('*/include'))), llvm / 'lib' / 'clang' / '19' / 'include')}"]
            ),
            "TEMP": str(TMP),
            "TMP": str(TMP),
        }
    )
    cmd = [str(ROOT / ".tools" / "cargo" / "bin" / "cargo.exe"), "ndk", "-t", abi, "-o", "out",
           "--platform", "24", "build", "--release"]
    log("cargo ndk " + " ".join(cmd[2:]))
    proc = subprocess.run(cmd, cwd=CRATE, env=env)
    if proc.returncode != 0:
        raise SystemExit(f"cargo ndk failed ({proc.returncode})")
    built = CRATE / "out" / abi / "libwolfmesh.so"
    if not built.is_file():
        raise SystemExit(f"missing build output {built}")
    dest = JNI_LIBS / abi / "libwolfmesh.so"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(built, dest)
    log(f"installed {dest} ({dest.stat().st_size / 1048576:.1f} MB)")
    return dest


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--abi", default="arm64-v8a", choices=["arm64-v8a", "x86_64", "armeabi-v7a"])
    ap.add_argument("--rebuild", action="store_true", help="clean the crate's target dir first")
    args = ap.parse_args()

    ndk = ROOT / ".android" / "sdk" / "ndk" / "28.2.13676358"
    if not (ndk / "source.properties").is_file():
        raise SystemExit(f"NDK missing: {ndk} (sdkmanager --install 'ndk;28.2.13676358')")

    ensure_easytier()
    ensure_vendored()
    patch_manifest()
    ensure_protoc()
    if args.rebuild:
        shutil.rmtree(TMP / "etbuild", ignore_errors=True)
    build(args.abi, ndk, args.rebuild)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
