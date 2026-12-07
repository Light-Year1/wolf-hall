# 手机端 P2P 组网（Android + EasyTier JNI）

手机上不能像电脑那样 `spawn easytier-core`：Android 从应用私有目录执行二进制会被 SELinux 拦掉，
所以电脑版那套「起一个进程 + 读 TOML」的做法在手机上不成立。

做法是把 EasyTier 2.6.4 的**核心编译成原生库**，通过 JNI 驱动；网络配置、邀请码、虚拟地址仍然
由 Python 生成，Java 只做两件事：`runNetworkInstance(toml)`，以及等待隧道就绪。

```
WebView (app.js)
   │  BR.startHostMesh / BR.joinMesh
   ▼
MainActivity (Java) ── Python(Chaquopy): wolfhall_host / wolfgame.mobile_mesh
   │                         └─ mesh.build_toml()  ← 和电脑端同一份实现
   ▼
libwolfmesh.so  (EasyTier 2.6.4 core + C ABI + JNI)
   │
   ▼
公共节点（Campfire 同款 9 个） ── 虚拟网络 10.144.x.x
```

## 为什么只需要一个 `.so`

上游把嵌入面拆成两个 crate：

| crate | 作用 |
|---|---|
| `easytier-contrib/easytier-ffi` | 导出 C ABI：`run_network_instance`、`collect_network_infos`、`set_tun_fd` … |
| `easytier-contrib/easytier-android-jni` | 导出 `Java_com_easytier_jni_EasyTierJNI_*`，内部用 `extern "C"` 调上面那组符号 |

`easytier-android-jni` 的 `Cargo.toml` **并没有依赖** `easytier-ffi`（后者只有 `cdylib`，不能作为
依赖链接）。分别编译会得到一个带未解析符号的 JNI 库，运行时还要求两个库按顺序加载。

`android/mesh-jni` 把两个 `lib.rs`（逐字复制，见 `src/upstream/`）放进同一个 crate，产出单一
`libwolfmesh.so`，同时导出 C ABI 与 JNI 符号：没有加载顺序问题，也只有一份 EasyTier 在内存里。

## 构建

```powershell
python tools/build_mesh_jni.py            # arm64-v8a，产物拷进 jniLibs
python tools/build_mesh_jni.py --abi x86_64  # 模拟器（可选）
```

脚本做的事：

1. 下载 EasyTier 2.6.4 源码到 `.tmp/etsrc/`；
2. 通过镜像（`gh-proxy.com`）下载 7 个 GitHub git 依赖并改写 `easytier/Cargo.toml` 为本地路径
   —— 这台机器到 github.com 的 git 协议不通，而 cargo 的 libgit2 传输**不支持 URL 重写**；
3. 用 Maven Central 的 `protoc.exe`（prost-build 需要）；
4. `cargo ndk -t <abi> --platform 24 build --release`；
5. 拷贝到 `android/gradle/app/src/main/jniLibs/<abi>/libwolfmesh.so`。

前置：NDK `28.2.13676358`（`sdkmanager --install "ndk;28.2.13676358"`）、Rust 1.95+（edition 2024）、
`cargo-ndk`。

## 运行时行为

**建房**（`startHostMesh`）

1. `wolfhall_host.start()` 起 Python 房间服务器（局域网端口先可用，邀请码先是局域网码）；
2. `wolfgame.mobile_mesh.host_plan()` 生成 `U/` 邀请码与 host TOML（白名单：房间端口 + 语音端口）；
3. `EasyTierJNI.runNetworkInstance(toml)`；
4. 后台每 1.2 秒查一次 `collectNetworkInfos()`，实例 `running` 且有虚拟 IP 后**才**调用
   `wolfhall_host.set_code()` 把大厅邀请码换成 `U/…`；
   45 秒仍未就绪 → 停掉实例、保持局域网码并重新开端口映射、`onMesh("failed", err)`。

> 邀请码一定要等隧道真正可用再发布：`[[port_forward]]` 的监听是本地先行的，隧道没通时
> `127.0.0.1:<本地端口>` 也能 `accept`，对方会连上一个「接受但永远不说话」的 socket。
> 加入侧因此还有 welcome 看门狗（局域网 9 秒 / 组网 30 秒），超时即报错返回。

**加入**（`joinMesh`）

1. `wolfgame.mobile_mesh.join_plan()` 解 `U/` 码、分配本地回环端口、生成访客 TOML
   （`[[port_forward]] 127.0.0.1:<local> → <host_ip>:<port>`）；
2. `runNetworkInstance(toml)`；
3. 轮询 TCP 连接 `127.0.0.1:<local>`，最多 28 秒 → 成功后 JS 直接连这个端口，客户端代码无感。

语音：组网加入方暂时没有语音（只转发了游戏端口，和电脑端组网行为一致）。

## 与电脑端的一致性

- 邀请码：同一份 `wolfgame/mesh_code.py`，`U/` + 16 位网络名/密钥 + 4 位端口。
- 配置：同一份 `mesh.build_toml()`，逐字节相同（`tools/test_mobile_mesh.py` 断言两者相等）。
- 协议：手机与电脑都连同一个 `RoomServer`，所以可以混联。

## 排查

- `logcat -s WolfMesh EasyTier-JNI`：加载/启动/错误原因。
- 原生库缺失或加载失败时 `meshAvailable()` 为 false，客户端自动走局域网，界面提示
  「这台设备没有 P2P 组件」。
- `MeshBridge.isRunning()` 解析的是 `collectNetworkInfos()` 的 JSON：`map -> <instance> -> running`。
