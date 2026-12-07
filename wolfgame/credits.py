"""Third-party components and the projects this app learned from.

The settings screen renders this list; every entry carries a URL that opens in
the system browser.  Keep it factual: only list what is really used or what the
implementation was modelled on.
"""

from __future__ import annotations

# group: "component" == shipped/linked, "inspiration" == idea only, no code copied.
CREDITS: list[dict] = [
    {
        "name": "EasyTier",
        "author": "EasyTier 项目 / EasyTier contributors",
        "license": "LGPL-3.0",
        "url": "https://github.com/EasyTier/EasyTier",
        "group": "component",
        "use_zh": "P2P 联机组网组件：免 TUN 的端口转发与虚拟网络。",
        "use_en": "P2P mesh networking: TUN-less port forwarding on a virtual network.",
    },
    {
        "name": "Campfire",
        "author": "Xocio",
        "license": "GPL-3.0",
        "url": "https://github.com/Xocio/Campfire",
        "group": "inspiration",
        "use_zh": "联机方案参考：邀请码编码方式与免 TUN 组网思路；默认公共节点列表与节点传输方式（tcp/udp/wss/https）"
        "取自其开源代码，节点列表服务 api.mccampfire.top 亦为其提供；未包含其程序代码。",
        "use_en": "Networking design reference: invite-code layout and TUN-less approach. The default public-node list and "
        "transports (tcp/udp/wss/https) come from its open-source code, and the node-list service api.mccampfire.top is "
        "theirs; none of its program code is included.",
    },
    {
        "name": "Python",
        "author": "Python Software Foundation",
        "license": "PSF-2.0",
        "url": "https://www.python.org",
        "group": "component",
        "use_zh": "游戏规则引擎与服务器运行时。",
        "use_en": "Rules engine and server runtime.",
    },
    {
        "name": "Tcl/Tk",
        "author": "Tcl Core Team",
        "license": "BSD-style",
        "url": "https://www.tcl.tk",
        "group": "component",
        "use_zh": "电脑版图形界面。",
        "use_en": "Desktop user interface.",
    },
    {
        "name": "Chaquopy",
        "author": "Malcolm Smith",
        "license": "MIT / commercial",
        "url": "https://chaquo.com/chaquopy/",
        "group": "component",
        "use_zh": "Android 内嵌 Python 运行时。",
        "use_en": "Embedded Python runtime on Android.",
    },
    {
        "name": "sounddevice / PortAudio",
        "author": "Matthias Geier; PortAudio team",
        "license": "MIT",
        "url": "https://github.com/spatialaudio/python-sounddevice",
        "group": "component",
        "use_zh": "电脑版语音采集与播放。",
        "use_en": "Desktop voice capture and playback.",
    },
    {
        "name": "NumPy",
        "author": "NumPy developers",
        "license": "BSD-3-Clause",
        "url": "https://numpy.org",
        "group": "component",
        "use_zh": "语音数据的数值处理。",
        "use_en": "Numeric processing of voice buffers.",
    },
    {
        "name": "Pillow",
        "author": "Pillow contributors",
        "license": "MIT-CMU",
        "url": "https://python-pillow.org",
        "group": "component",
        "use_zh": "界面图标与头像绘制。",
        "use_en": "Icons and avatar rendering.",
    },
]


def by_group(group: str) -> list[dict]:
    return [c for c in CREDITS if c["group"] == group]
