# NOTICE — 第三方组件与出处

本项目以 GPL-3.0 发布。以下组件随发行版一起提供或在其基础上构建：

## 随发行版提供

| 组件 | 版本 | 许可证 | 用途 | 来源 |
|---|---|---|---|---|
| EasyTier | 2.6.4 | LGPL-3.0 | P2P 组网（`no_tun` 模式），桌面端以内置可执行文件、Android 端以 `libwolfmesh.so` 形式提供 | https://github.com/EasyTier/EasyTier |
| Python | 3.13 / 3.12 | PSF-2.0 | 运行时 | https://www.python.org |
| Tcl/Tk | 8.6 | BSD-style | 桌面端界面 | https://www.tcl.tk |
| Pillow | — | MIT-CMU | 图像处理 | https://python-pillow.org |
| NumPy | — | BSD-3-Clause | 数值计算 | https://numpy.org |
| sounddevice | — | MIT | 语音采集与播放 | https://python-sounddevice.readthedocs.io |
| Chaquopy | 16.x | MIT / commercial | Android 上运行 Python | https://chaquo.com/chaquopy/ |

## EasyTier 的修改与重建说明

桌面端直接使用官方发布的 `easytier-core.exe`，未做修改。

Android 端把 EasyTier 的 `easytier-contrib/easytier-ffi` 与
`easytier-contrib/easytier-android-jni` 两个 `lib.rs` 复制进 `android/mesh-jni`
并链接为单一共享库 `libwolfmesh.so`（原样复制，未修改逻辑）。
重建方式见 `tools/build_mesh_jni.py`，其中包含源码获取、依赖处理与 `cargo ndk` 调用；
如需重新链接，替换该目录下的源码后重新执行脚本即可。

## 仅作参考、未包含代码

| 项目 | 许可证 | 使用方式 |
|---|---|---|
| Campfire（Xocio/Campfire） | GPL-3.0 | 仅参考其邀请码布局与免 TUN 组网思路；默认公共节点列表与传输方式取自其开源代码 `Link/PublicNodes.cs`；默认订阅其公开节点列表接口 `https://api.mccampfire.top/v1/nodes`。**未包含任何 Campfire 代码或二进制** |

## 第三方服务（不在本仓库内）

- `broker.emqx.io`（EMQX 公共 MQTT broker）：跨网络中继使用，免费公共服务，无 SLA。
- `api.mccampfire.top`：公益节点列表，由 Campfire 作者维护。

若上述服务方提出异议，项目将移除相关依赖并改为自建服务。


## 项目作者

Light-Year1（Bilibili：Minecraft_下界合金锭，UID `3493130194127823`）。本项目的玩法设计、规则决策与最终验收由作者完成；
代码、界面、文案与测试由 AI（DeepSeek · deepseek-flash，通过 DeepSeek Harness 运行）编写与重构。
