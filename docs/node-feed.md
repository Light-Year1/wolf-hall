# 公益节点订阅（自动更新）

「狼人酒馆」的 P2P 组网需要**会合节点**（EasyTier 公共节点）。除了内置的 7 个社区节点，程序还可以像 Campfire 那样
**从一个固定地址自动拉取节点列表**，并有本地缓存与失败回退。

## 默认来源：Campfire 公共列表

程序默认订阅 **Campfire 的公共节点列表** `https://api.mccampfire.top/v1/nodes`（该服务由 Campfire 作者维护），
每 6 小时最多拉取一次。返回格式是它自己的协议：

```json
{"nodes": [{"id": "sh-ct", "url": "tcp://225284.xyz:11010", "provider": "…",
            "region": {"zh": "上海 · 电信", "en": "Shanghai · China Telecom"}, "limited": false}]}
```

程序会读取其中的 `url`（`tcp://` / `udp://` / `wss://` / `https://`，可带路径）、`provider` 与 `region`。
**内置的 9 个节点与该列表一致**（与其开源代码 `src/Campfire/Link/PublicNodes.cs` 相同），
所以即使订阅拉取失败，用的也是同一批节点。

> 这是别人的服务（Cloudflare 托管），国内网络下**时好时坏**：拉取在后台线程里进行，最多重试两次、每次 5 秒，
> 失败就静默使用缓存或内置节点——内置节点与它返回的列表完全一致，所以不影响组网。
> 订阅地址留空即使用这个默认地址（无法通过清空关闭订阅）；若对方限流或改协议，只会回退，不会报错。

## 换成自己的列表

## 怎么用

设置 → **P2P 联机** → **公益节点订阅**：

1. 把下面这份 JSON 放到任意能通过 HTTPS 访问的地方（GitHub / Gitee 仓库的原始文件、jsDelivr、对象存储、自己的静态服务器都行）。
2. 把地址粘贴到「订阅地址」输入框，点 **保存**。
3. 程序会立刻拉取一次，之后**最多每 6 小时自动更新一次**（打开节点页或启动程序时检查）。
4. 拉取失败不会影响使用：继续用上次缓存，缓存也没有就退回内置节点。

节点页会把列表分成三段：**内置公共节点** / **订阅节点** / **自定义节点**，同一 `host:port` 只会出现一次（内置优先）。

## 列表格式

最小示例见 [nodes.json](nodes.json)：

```json
{
  "updated": "2026-12-05T12:00:00Z",
  "nodes": [
    {"name": "示例节点", "host": "et.example.com", "port": 11010},
    "et.example.org:11010"
  ]
}
```

- 也接受**纯数组**：`[{"host": "...", "port": 11010}, "..."]`
- 数组元素可以是对象（`name` 可省略，默认用 `host`）或 `"host:port"` 字符串。
- 校验规则和手动添加一致：`host` 不能含空格或 `/`，`port` 必须是 1–65535。
- 单次下载上限 256 KB，最多取 60 个节点，重复项自动去掉。

## 安全与隐私

- 只支持 `http://` / `https://`，**不会执行任何内容**，只读取 JSON 里的字符串和端口。
- 请求不带任何设备标识，只有一个 `User-Agent: WolfHall/1.0 (+node-feed)`。
- 列表只决定「和谁会和」，不影响房间数据；真正对局仍然是直连 + 端到端邀请码。
- 公共节点由社区运营，可能限速或下线，所以订阅地址填一个**你自己维护**的列表最稳。

## 建议的托管方式

| 方式 | 地址形式 | 说明 |
| --- | --- | --- |
| GitHub 仓库 | `https://raw.githubusercontent.com/<user>/<repo>/main/nodes.json` | 改文件即更新，免费 |
| Gitee 仓库 | `https://gitee.com/<user>/<repo>/raw/main/nodes.json` | 国内访问更快 |
| jsDelivr | `https://cdn.jsdelivr.net/gh/<user>/<repo>@main/nodes.json` | 带 CDN 缓存 |
| 对象存储 / 静态站 | `https://your.host/nodes.json` | 需要自己维护 |

> 内置节点与节点传输方式取自 Campfire 的开源列表；订阅服务 `api.mccampfire.top` 也由 Campfire 提供。
> 想完全自主就把订阅地址换成自己的 `nodes.json`（格式见上一节），或者换成一个返回相同结构的自建地址；留空则始终回到默认的 Campfire 列表。
