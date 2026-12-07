/* Wolf Hall - mobile client (Android WebView) */
'use strict';

var ABC = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789';
var VERSION = '0.0.6.0';

/* ------------------------------------------------------------------ i18n */
var I18N = {
  zh: {
    'app.title': '狼人酒馆', 'app.sub': '和朋友开一局',
    'splash.loading': '正在点亮酒馆的灯…', 'splash.tap': '点击屏幕进入',
    'setup.title': '给自己起个名字', 'setup.sub': '这个名字会出现在牌桌上，之后可在设置里修改',
    'setup.ph': '输入昵称（1–12 个字符）', 'setup.enter': '进入酒馆',
    'menu.play': '多人联机', 'menu.lang': '语言', 'menu.settings': '设置',
    'menu.tutorial': '玩法教学', 'menu.profile': '个人中心',
    'play_sub': '加入电脑端创建的房间',
    'lang_sub': '中文 / English',
    'settings_sub': '昵称、语音输入与数据',
    'tutorial_sub': '规则、角色与术语',
    'profile_sub': '战绩、胜率与历史对局',
    'menu.hello': '晚上好，',
    'common.back': '返回', 'common.copy': '复制', 'common.copied': '已复制', 'common.close': '关闭',
    'common.confirm': '确认', 'common.cancel': '取消',
    'lang.title': '语言 / Language', 'lang.hint': '切换后立即生效，并会记住你的选择',
    'settings.title': '设置', 'settings.nick': '昵称', 'settings.save': '保存',
    'settings.nat': '端口映射（自动开放公网）',
    'settings.nat_on': '已开启', 'settings.nat_off': '已关闭',
    'settings.nat_hint': '建房时自动请求路由器开放端口，好友跨网络加入需要它；家庭路由器一般支持。',
    'settings.port_ph': '固定端口，留空=自动',
    'settings.port_hint': '固定一个 1024–65535 的端口后，在光猫/路由器上手动映射一次即可长期有效。',
    'settings.port_saved': '固定端口已保存',
    'settings.port_err': '端口需为 0 或 1024–65535',
    'settings.log': '运行日志',
    'settings.log_btn': '分享日志',
    'settings.log_hint': '只保留最近 3 次运行的日志。点「分享日志」会拉起系统分享面板，可发到 QQ、微信或文件传输助手。',
    'log.shared': '已打开分享面板',
    'log.fail': '分享失败，请重试',
    'settings.credits': '特别鸣谢', 'settings.credits_sub': '使用的组件与方案来源',
    'settings.nodes': '联机节点', 'settings.nodes_sub': '选择或添加 P2P 组网节点',
    'settings.mesh': 'P2P 组网（跨网络）',
    'settings.mesh_on': '已开启', 'settings.mesh_off': '已关闭',
    'settings.mesh_hint': '建房时通过公益节点自动组网，好友在哪都能用邀请码加入；关闭后仅同一 Wi-Fi 或端口映射可用。',
    'credits.title': '特别鸣谢',
    'credits.intro': '本项目使用了以下开源组件，并参考了标注项目的联机方案。点击链接在浏览器中打开。',
    'credits.group_component': '使用的组件', 'credits.group_inspiration': '方案参考（未包含其代码）',
    'credits.author': '作者', 'credits.license': '许可', 'credits.open': '打开链接',
    'nodes.title': '联机节点',
    'nodes.hint': '这些节点只对旧的 EasyTier 直连模式有效；0.0.5.8 起的跨网络联机走中继，不需要选节点。公共节点由社区运营，可能限速或失效。',
    'nodes.builtin': '内置公共节点', 'nodes.custom': '自定义节点',
    'nodes.in_use': '使用中', 'nodes.use': '使用', 'nodes.delete': '删除',
    'nodes.selected': '已选择：{name}',
    'nodes.add': '添加节点', 'nodes.add_name': '名称（可留空）',
    'nodes.add_host': '节点 IP 或域名', 'nodes.add_port': '端口',
    'nodes.err': '节点地址或端口不合法', 'nodes.empty': '还没有自定义节点',
    'nodes.feed_title': '公益节点订阅', 'nodes.feed_hint': '填一个返回节点列表的 JSON 地址（例如放在 GitHub / Gitee 上的 nodes.json），最多每 6 小时自动拉取一次；留空则使用默认地址（Campfire 公共节点列表）。失败时继续用本地缓存和内置节点。',
    'nodes.feed_save': '保存', 'nodes.feed_refresh': '立即刷新',
    'nodes.feed_none': '使用默认地址：Campfire 公共节点列表', 'nodes.feed_empty': '订阅地址已保存，等待第一次拉取',
    'nodes.feed_status': '上次更新：{age} · 共 {n} 个订阅节点', 'nodes.feed_ok': '已更新：{n} 个节点',
    'nodes.feed_err': '拉取失败：{err}（继续使用缓存）', 'nodes.feed_bad': '订阅地址必须以 http:// 或 https:// 开头',
    'nodes.feed_updating': '正在更新…', 'nodes.feed_section': '订阅节点',
    'nodes.feed_default': '当前为默认：Campfire 公共节点列表（留空即使用它）',

    'settings.saved': '已保存', 'settings.err': '昵称需为 1–12 个字符',
    'settings.speech': '语音输入', 'settings.speech_ok': '可用', 'settings.speech_no': '设备不支持',
    'settings.data': '本地数据', 'settings.clear': '清空战绩', 'settings.clear_ask': '确定要清空全部历史战绩吗？',
    'settings.about': '关于', 'settings.about_body': '狼人酒馆 V{ver} · 手机端加入，电脑端建房',
    'settings.about_sub': '版本、开发方式与开源信息',
    'about.title': '关于', 'about.version': '版本 V{ver}',
    'about.tagline': '狼人酒馆 · 一台设备当服务器，好友输码即进',
    'about.ai_title': '开发方式',
    'about.ai_body': '本项目的代码、界面、文案与测试，由 AI 根据作者提出的玩法需求逐轮编写、重构和修 bug；作者负责玩法设计、规则取舍与实机验收。',
    'about.model': 'DeepSeek · deepseek-flash',
    'about.tool': 'DeepSeek Harness（DSH）',
    'about.author_title': '玩法与规则设计：项目作者',
    'about.tech_title': '技术栈',
    'about.tech_body': 'Python 3 + Tkinter（电脑端）· Chaquopy + WebView（手机端）· EasyTier（P2P 组网）',
    'about.credits': '查看特别鸣谢',
    'tut.title': '玩法教学',
    'tut.1.t': '1 · 一局怎么进行', 'tut.1.b': '天黑后神职与狼人依次行动：守卫守护 → 狼人刀人 → 女巫用药 → 预言家查验。\n天亮公布死讯，死者留下遗言（猎人可开枪），随后存活玩家按座位顺序发言。\n发言结束后全体投票，得票最多者出局并留遗言，然后进入下一夜。',
    'tut.2.t': '2 · 阵营与胜利条件', 'tut.2.b': '好人阵营（神职 + 平民）放逐所有狼人即胜利。\n狼人杀光所有神职或杀光所有平民即胜利；狼人数量 ≥ 剩余好人数量时同样获胜。',
    'tut.3.t': '3 · 角色速查', 'tut.3.b': '狼人 / 平民 / 预言家 / 女巫 / 猎人 / 守卫 / 白痴。\n对局中点击右下角身份牌随时查看当前角色说明。',
    'tut.p3_body': '点开任意角色，可以查看完整技能、结算顺序与小技巧。对局中也可以点右下角自己的身份牌随时查看。',
    'role.gallery': '角色图鉴',
    'role.gallery_hint': '点击任意角色查看完整技能、结算顺序与小技巧。',
    'tut.4.t': '4 · 怎么交流', 'tut.4.b': '打字：底部聊天按钮，白天所有人可见。\n语音输入：点麦克风说话，自动转成文字发送。\n出局后进入淘汰席，可看到所有身份并用死者频道聊天。',
    'tut.5.t': '5 · 评分怎么算', 'tut.5.b': '每局结束按五个维度打分（满分 100）：胜负 40 · 技能贡献 30 · 投票命中 15 · 生存 10 · 参与 5。\n得分最高者获得本局 MVP。',
    'profile.title': '个人中心', 'profile.total': '总场数', 'profile.wins': '胜场', 'profile.rate': '胜率',
    'profile.history': '历史对局', 'profile.none': '还没有对局记录，去开一局吧。',
    'profile.win': '胜', 'profile.lose': '负',
    'mp.title': '多人联机', 'mp.join': '加入房间', 'mp.join_sub': '输入好友发来的邀请码',
    'mp.host': '创建房间', 'mp.host_only': '把这部手机变成房间服务器',
    'mp.host_note': '手机可以直接建房：同一 Wi-Fi 下的朋友输入邀请码即可加入；跨网络需要做端口映射。',
    'create.title': '创建房间', 'create.players': '玩家人数', 'create.wolves': '狼人数量',
    'create.gods': '神职数量', 'create.villagers': '平民（自动）',
    'create.hint': '神职至少 1 名，且必定包含预言家；狼人必须少于好人',
    'create.good_line': '好人 {good} 人 · 狼人上限 {max}',
    'create.balance': '狼人已到上限：再多一名，好人开局就会被判负',
    'create.start': '创建并进入房间', 'create.err': '配置不合法',
    'host.creating': '正在创建房间…', 'host.created': '房间已创建，把邀请码发给朋友',
    'host.fail': '创建失败：{err}',
    'host.note': '同一 Wi-Fi 输入邀请码即可加入；开启 P2P 后跨网络也能加入（邀请码以 U/ 开头）。',
    'mesh.starting': 'P2P 组网中…',
    'mesh.starting_hint': '就绪后邀请码会变成 U/ 开头；现在是局域网码，只适合同一 Wi-Fi。', 'mesh.up': 'P2P 已就绪：好友在任何网络都能加入',
    'mesh.peers': '对端 {n}',
    'mesh.failed': 'P2P 组网失败，已回退到局域网', 'mesh.joining': '正在通过公益节点组网…',
    'mesh.fail': 'P2P 组网失败：{err}（已回退局域网）', 'mesh.join_fail': '组网加入失败：{err}',
    'mesh.unavailable': '这台设备没有 P2P 组件，只能用局域网或端口映射',
    'room.start': '开始游戏', 'room.settings': '房间设置', 'room.need': '还需 {n} 人',
    'room.kick_ask': '把 {name} 移出房间？', 'room.you': '你', 'room.host': '房主',
    'join.title': '加入房间', 'join.ph': '局域网码 K7M2-QP4X-9D，或 P2P 码 U/XXXX-XXXX-XXXX-XXXX-XXXX', 'join.btn': '加入',
    'lobby.code': '邀请码',
    'lobby.wan': '外网邀请码',
    'lobby.nat_searching': '正在自动端口映射…',
    'lobby.nat_mapped': '外网可达：异地好友可用外网码加入',
    'lobby.nat_partial': '已映射，但上游还有一层 NAT，异地可能连不上',
    'lobby.nat_failed': '端口映射失败：仅同一 Wi-Fi 可加入',
    'lobby.nat_off': '端口映射已关闭：仅同一 Wi-Fi 可加入',
    'lobby.port_fixed': '端口已固定为 {port}，可在光猫/路由器上长期映射',
    'lobby.port_fallback': '固定端口 {port} 被占用，本局改用 {used}',
    'join.invalid': '邀请码格式不正确', 'join.connecting': '正在连接房主…',
    'join.timeout': '连接超时，请确认房主已创建房间且在同一网络',
    'lobby.title': '房间', 'lobby.players': '玩家', 'lobby.specs': '观众席',
    'lobby.config': '{n} 人局 · {w} 狼 · {g} 神 · {v} 民',
    'lobby.waiting': '等待房主开始游戏…', 'lobby.need': '还需 {n} 人',
    'lobby.leave': '离开房间', 'lobby.chat': '房间聊天', 'lobby.empty': '等待加入…', 'lobby.connecting': '正在连接…',
    'game.round_night': '第 {n} 夜', 'game.round_day': '第 {n} 天',
    'game.night': '天黑请闭眼', 'game.dawn': '天亮了', 'game.discussion': '发言阶段',
    'game.vote': '投票放逐', 'game.last_words': '遗言', 'game.hunter': '猎人开枪', 'game.ended': '游戏结束',
    'game.seat': '{n} 号', 'game.you': '你', 'game.out': '出局',
    'game.role_card': '身份牌', 'game.waiting': '等待中…', 'game.select': '请选择目标',
    'game.confirm': '确认', 'game.skip': '跳过', 'game.abstain': '弃票', 'game.voted': '已投',
    'game.vote_wait': '等待其他玩家投票…', 'game.your_speech': '轮到你发言', 'game.end_speak': '结束发言',
    'game.speaking': '{n} 号发言中', 'game.eliminated': '你已出局 · 上帝视角', 'game.watching': '观战中',
    'game.chat': '讨论区', 'game.dead_chat': '淘汰席', 'game.send': '发送', 'game.mic': '语音',
    'game.voice': '语音通话', 'voice.fail': '语音不可用（需要麦克风权限）',
    'voice.connecting': '正在连接语音…',
    'game.listening': '识别中…', 'game.asr_fail': '没有识别到内容',
    'game.role.intro': '介绍', 'game.role.how': '玩法', 'game.role.tips': '技巧',
    'game.role.team': '狼队友', 'game.role.checks': '查验记录',
    'game.leave': '退出对局', 'game.leave_ask': '确定退出对局吗？', 'game.leave_room_ask': '确定离开房间吗？',
    'game.reconnect': '连接断开，正在重连…', 'game.spectator': '观众', 'game.witch_heal': '使用解药',
    'game.witch_poison': '使用毒药', 'game.witch_none': '今晚是平安夜', 'game.witch_info': '今晚 {n} 号倒牌',
    'game.poison_target': '选择毒杀目标',
    'game.knight': '决斗：选一名玩家', 'game.knight_hint': '对方是狼人则对方出局，否则你出局（整局一次）',
    'game.wwk': '自爆：带走一名玩家', 'game.wwk_hint': '你会立刻出局，被选中的玩家一起出局（整局一次）',
    'game.cupid': '选择两名情侣', 'game.cupid_hint': '点两个号码；一人死亡时另一人殉情（仅第一夜）',
    'game.cupid_need': '已选 {n}/2',
    'game.gravekeeper': '墓中信息', 'game.grave_seen': '知道了',
    'game.win_lovers': '情侣胜利',
    'role.lovers': '情侣',
    'role.grave_wolf': '上一轮被放逐的是狼人', 'role.grave_good': '上一轮被放逐的是好人',
    'role.grave_none': '还没有人被放逐过',
    'role.duel_used': '本局已经决斗过', 'role.bomb_used': '本局已经自爆过',
    'result.title': '本局结算', 'result.good': '好人阵营胜利', 'result.wolf': '狼人阵营胜利',
    'result.mvp': 'MVP', 'result.stay': '留在大厅', 'result.menu': '返回主菜单',
    'result.win': '胜', 'result.lose': '败', 'result.total': '总分',
    'result.replay': '复盘',
    'replay.title': '对局复盘', 'replay.meta': '{n} 人局 · {w} 狼 · {g} 神 · 共 {r} 轮',
    'replay.winner_good': '好人阵营胜利', 'replay.winner_wolf': '狼人阵营胜利', 'replay.winner_lovers': '情侣胜利',
    'replay.start': '开局：{n} 名玩家入座', 'replay.night': '第 {n} 夜', 'replay.dawn': '第 {n} 天',
    'replay.guard': '{name} 守护了 {target}', 'replay.wolf': '狼人选择击杀 {target}',
    'replay.wolf_votes': '狼人票型 {detail}', 'replay.witch_save': '女巫用解药救下 {target}',
    'replay.witch_poison': '女巫毒杀了 {target}', 'replay.witch_pass': '女巫本夜没有用药',
    'replay.peace': '平安夜，无人出局', 'replay.seer': '{name} 查验 {target}：{result}',
    'replay.result_wolf': '狼人', 'replay.result_good': '好人', 'replay.deaths': '天亮出局：{seats}',
    'replay.speech': '{name} 发言', 'replay.chat': '{name}：{text}', 'replay.vote': '投票 {detail}',
    'replay.exile_target': '{name} 被放逐', 'replay.vote_tie': '平票，无人出局',
    'replay.exile': '{name} 被放逐出局', 'replay.idiot': '{name} 翻牌白痴，免于放逐',
    'replay.hunter': '猎人 {name} 开枪带走 {target}', 'replay.hunter_pass': '猎人 {name} 没有开枪',
    'replay.knight_hit': '骑士 {name} 决斗 {target}：狼人出局', 'replay.knight_miss': '骑士 {name} 决斗 {target}：骑士出局',
    'replay.wwk': '白狼王 {name} 自爆带走 {target}', 'replay.cupid': '丘比特把 {a} 与 {b} 结为情侣',
    'replay.grave': '守墓人得知：{info}', 'replay.grave_wolf': '上一轮放逐的是狼人', 'replay.grave_good': '上一轮放逐的是好人',
    'replay.grief': '{b} 因情侣 {a} 出局而殉情',
    'replay.end': '游戏结束：{winner}', 'replay.dead': '出局', 'replay.play': '播放', 'replay.pause': '暂停',
    'profile.replay_hint': '点击查看复盘', 'profile.no_replay': '本局没有复盘记录',
    'err.full': '房间已满', 'err.kicked': '你已被移出房间', 'err.closed': '房主已关闭房间',
    'err.generic': '操作无效', 'err.net': '网络错误：{err}', 'err.guard': '不能连续两晚守护同一人',
    'err.leave': '你已离开房间',
    'ev.night': '第 {n} 夜，天黑请闭眼', 'ev.dawn': '第 {n} 天，天亮了',
    'ev.deaths': '昨晚出局：{seats}', 'ev.peace': '昨晚是平安夜',
    'ev.vote_start': '投票开始', 'ev.vote_result': '{name} 被放逐出局', 'ev.vote_tie': '平票，无人出局',
    'ev.hunter': '猎人 {name} 带走 {target}', 'ev.hunter_skip': '猎人 {name} 没有开枪',
    'ev.guard_saved': '守卫成功守护了目标', 'ev.witch_save': '女巫使用了解药', 'ev.witch_poison': '女巫使用了毒药',
    'ev.speaking': '轮到 {name} 发言', 'ev.join': '{name} 加入房间', 'ev.leave': '{name} 离开房间',
    'ev.reconnect': '{name} 重新连接', 'ev.disconnect': '{name} 掉线了',
    'ev.wwk': '白狼王 {name} 自爆，带走了 {target}',
    'ev.cupid': '丘比特把 {a} 号与 {b} 号结为情侣',
    'ev.knight_hit': '骑士 {name} 决斗 {target}：狼人当场出局',
    'ev.knight_miss': '骑士 {name} 决斗 {target}：对方是好人，骑士出局',
    'ev.grief': '{b} 号因情侣 {a} 号出局而殉情',
    'ev.spectator_join': '{name} 进入观众席', 'ev.config': '房主更新了配置', 'ev.start': '人数已满，游戏开始',
    'game.idiot_reveal': '{n} 号是白痴，翻牌免于放逐'
  },
  en: {
    'app.title': 'Wolf Hall', 'app.sub': 'One more round with friends',
    'splash.loading': 'Lighting the tavern lanterns…', 'splash.tap': 'Tap to enter',
    'setup.title': 'Pick a name', 'setup.sub': 'Friends will see this at the table',
    'setup.ph': 'Nickname (1–12 characters)', 'setup.enter': 'Enter the tavern',
    'menu.play': 'Play online', 'menu.lang': 'Language', 'menu.settings': 'Settings',
    'menu.tutorial': 'How to play', 'menu.profile': 'Profile',
    'play_sub': "Join a room hosted on a PC",
    'lang_sub': '中文 / English',
    'settings_sub': 'Name, speech, local data',
    'tutorial_sub': 'Rules, roles and terms',
    'profile_sub': 'Matches, win rate, history',
    'menu.hello': 'Good evening, ',
    'common.back': 'Back', 'common.copy': 'Copy', 'common.copied': 'Copied', 'common.close': 'Close',
    'common.confirm': 'Confirm', 'common.cancel': 'Cancel',
    'lang.title': 'Language / 语言', 'lang.hint': 'Applies instantly and is remembered',
    'settings.title': 'Settings', 'settings.nick': 'Nickname', 'settings.save': 'Save',
    'settings.nat': 'Port mapping (open the port automatically)',
    'settings.nat_on': 'On', 'settings.nat_off': 'Off',
    'settings.nat_hint': 'When hosting, ask the router to forward the room port so friends outside your Wi-Fi can join. Most home routers support it.',
    'settings.port_ph': 'Fixed port, empty = auto',
    'settings.port_hint': 'Pin one port (1024–65535) so a hand-made modem/router forward keeps working instead of needing an edit every game.',
    'settings.port_saved': 'Fixed port saved',
    'settings.port_err': 'Use 0 or a port between 1024 and 65535',
    'settings.log': 'Run log',
    'settings.log_btn': 'Share log',
    'settings.log_hint': 'Keeps the last 3 runs. Tapping opens the system share sheet, so you can send it to QQ, WeChat or any chat.',
    'log.shared': 'Share sheet opened',
    'log.fail': 'Could not share the log',
    'settings.credits': 'Credits', 'settings.credits_sub': 'Components and design sources',
    'settings.nodes': 'Rendezvous nodes', 'settings.nodes_sub': 'Choose or add a P2P discovery node',
    'settings.mesh': 'P2P networking (across networks)',
    'settings.mesh_on': 'On', 'settings.mesh_off': 'Off',
    'settings.mesh_hint': 'Hosting joins a virtual network through a public node, so friends anywhere can use the invite code. Off: same Wi-Fi or a port forward only.',
    'credits.title': 'Credits',
    'credits.intro': 'This project uses the open-source components below and modelled its networking on the projects marked as references. Links open in your browser.',
    'credits.group_component': 'Components in use', 'credits.group_inspiration': 'Design references (no code included)',
    'credits.author': 'Author', 'credits.license': 'License', 'credits.open': 'Open link',
    'nodes.title': 'Rendezvous nodes',
    'nodes.hint': 'These nodes only matter for the legacy EasyTier path. Cross-network play since 0.0.5.8 uses the relay and needs no node. Public nodes are community-run.',
    'nodes.builtin': 'Built-in public nodes', 'nodes.custom': 'Custom nodes',
    'nodes.in_use': 'In use', 'nodes.use': 'Use', 'nodes.delete': 'Delete',
    'nodes.selected': 'Selected: {name}',
    'nodes.add': 'Add node', 'nodes.add_name': 'Name (optional)',
    'nodes.add_host': 'Node IP or hostname', 'nodes.add_port': 'Port',
    'nodes.err': 'That host or port is not valid', 'nodes.empty': 'No custom nodes yet',
    'nodes.feed_title': 'Public node subscription', 'nodes.feed_hint': 'Point this at a JSON node list (e.g. a nodes.json on GitHub or Gitee). Fetched at most every 6 hours; leave it blank to use the default Campfire public list. On failure the cache and built-in nodes are used.',
    'nodes.feed_save': 'Save', 'nodes.feed_refresh': 'Refresh now',
    'nodes.feed_none': 'Using the default: the public Campfire node list', 'nodes.feed_empty': 'Feed saved, waiting for the first fetch',
    'nodes.feed_status': 'Updated {age} · {n} subscribed nodes', 'nodes.feed_ok': 'Updated: {n} nodes',
    'nodes.feed_err': 'Fetch failed: {err} (still using the cache)', 'nodes.feed_bad': 'The feed address must start with http:// or https://',
    'nodes.feed_updating': 'Updating…', 'nodes.feed_section': 'Subscribed nodes',
    'nodes.feed_default': 'Default: the public Campfire node list (leave blank to use it)',

    'settings.saved': 'Saved', 'settings.err': 'Nickname must be 1–12 characters',
    'settings.speech': 'Speech input', 'settings.speech_ok': 'Available', 'settings.speech_no': 'Not available',
    'settings.data': 'Local data', 'settings.clear': 'Clear history', 'settings.clear_ask': 'Delete all match history?',
    'settings.about': 'About', 'settings.about_body': 'Wolf Hall V{ver} · join on your phone, host on the PC',
    'settings.about_sub': 'Version, how it was built, open-source notices',
    'about.title': 'About', 'about.version': 'Version {ver}',
    'about.tagline': 'Wolf Hall · one device becomes the server, friends join with a code',
    'about.ai_title': 'How this was built',
    'about.ai_body': 'The code, interface, copy and tests in this project were written, refactored and debugged by an AI from the author\'s gameplay requirements; the author owns the game design, rule decisions and final acceptance.',
    'about.model': 'DeepSeek · deepseek-flash',
    'about.tool': 'DeepSeek Harness (DSH)',
    'about.author_title': 'Gameplay and rules: the project author',
    'about.tech_title': 'Stack',
    'about.tech_body': 'Python 3 + Tkinter (desktop) · Chaquopy + WebView (Android) · EasyTier (P2P)',
    'about.credits': 'Open-source credits',
    'tut.title': 'How to play',
    'tut.1.t': '1 · The flow', 'tut.1.b': 'At night: Guard protects → Wolves kill → Witch uses a potion → Seer inspects.\nAt dawn the deaths are announced, the dead leave last words (the Hunter may shoot), then survivors speak in seat order.\nEveryone votes: the most-voted player is exiled and the next night begins.',
    'tut.2.t': '2 · Camps and victory', 'tut.2.b': 'Good (gods + villagers) wins by exiling every wolf.\nWolves win by wiping out all gods or all villagers, or when wolves ≥ remaining good players.',
    'tut.3.t': '3 · Roles', 'tut.3.b': 'Werewolf / Villager / Seer / Witch / Hunter / Guard / Idiot.\nTap your role card in-game for details.',
    'tut.p3_body': 'Tap any role for its full power, resolution order and tips. During a match, tap your own role card in the bottom-right corner.',
    'role.gallery': 'Role gallery',
    'role.gallery_hint': 'Tap a role to see the full power, resolution order and tips.',
    'tut.4.t': '4 · Talking', 'tut.4.b': 'Text: use the chat button; everyone alive can read it.\nSpeech: tap the mic and talk, it is converted to text.\nOnce eliminated you see all roles and chat in the dead channel.',
    'tut.5.t': '5 · Scoring', 'tut.5.b': 'Five dimensions (max 100): result 40 · role impact 30 · vote 15 · survival 10 · engagement 5.\nThe highest total is the MVP.',
    'profile.title': 'Profile', 'profile.total': 'Matches', 'profile.wins': 'Wins', 'profile.rate': 'Win rate',
    'profile.history': 'History', 'profile.none': 'No matches yet.',
    'profile.win': 'W', 'profile.lose': 'L',
    'mp.title': 'Play online', 'mp.join': 'Join a room', 'mp.join_sub': "Enter a friend's invite code",
    'mp.host': 'Create a room', 'mp.host_only': 'Turn this phone into the room server',
    'mp.host_note': 'Your phone can host: friends on the same Wi-Fi join with the invite code. Across networks, forward the port.',
    'create.title': 'Create a room', 'create.players': 'Players', 'create.wolves': 'Wolves',
    'create.gods': 'Gods', 'create.villagers': 'Villagers (auto)',
    'create.hint': 'At least one god, and the Seer is always included; wolves must stay a minority',
    'create.good_line': 'Good side: {good} · wolves max {max}',
    'create.balance': 'That is the wolf cap — one more and the good side loses at dawn',
    'create.start': 'Create and enter', 'create.err': 'Invalid setup',
    'host.creating': 'Creating room…', 'host.created': 'Room created — send the invite code to friends',
    'host.fail': 'Could not create: {err}',
    'host.note': 'Friends on the same Wi-Fi join with the code; with P2P on they can join from any network (the code starts with U/).',
    'mesh.starting': 'Joining the P2P network…',
    'mesh.starting_hint': 'The code becomes a U/ code when the tunnel is up; right now it is a LAN code (same Wi-Fi only).', 'mesh.up': 'P2P ready: friends on any network can join',
    'mesh.peers': 'peers {n}',
    'mesh.failed': 'P2P failed, fell back to the local network', 'mesh.joining': 'Connecting through a public node…',
    'mesh.fail': 'P2P failed: {err} (fell back to LAN)', 'mesh.join_fail': 'Could not join the P2P network: {err}',
    'mesh.unavailable': 'This device has no P2P component; LAN or port forwarding only',
    'room.start': 'Start game', 'room.settings': 'Room settings', 'room.need': '{n} more needed',
    'room.kick_ask': 'Remove {name} from the room?', 'room.you': 'You', 'room.host': 'Host',
    'join.title': 'Join a room', 'join.ph': 'LAN code K7M2-QP4X-9D, or P2P code U/XXXX-XXXX-XXXX-XXXX-XXXX', 'join.btn': 'Join',
    'lobby.code': 'Invite code',
    'lobby.wan': 'Internet code',
    'lobby.nat_searching': 'Asking the router to forward the port…',
    'lobby.nat_mapped': 'Reachable online — friends elsewhere can use the internet code',
    'lobby.nat_partial': 'Port forwarded, but another NAT is upstream — the internet may still not reach you',
    'lobby.nat_failed': 'Port mapping failed: only the same Wi-Fi can join',
    'lobby.nat_off': 'Port mapping is off: only the same Wi-Fi can join',
    'lobby.port_fixed': 'Port pinned to {port} — a permanent modem/router forward will keep working',
    'lobby.port_fallback': 'Fixed port {port} was busy; using {used} for this room',
    'join.invalid': 'That invite code is not valid', 'join.connecting': 'Connecting to the host…',
    'join.timeout': 'Timed out — check the host is running and on the same network',
    'lobby.title': 'Room', 'lobby.players': 'Players', 'lobby.specs': 'Spectators',
    'lobby.config': '{n} players · {w} wolves · {g} gods · {v} villagers',
    'lobby.waiting': 'Waiting for the host to start…', 'lobby.need': '{n} more needed',
    'lobby.leave': 'Leave room', 'lobby.chat': 'Room chat', 'lobby.empty': 'Waiting…', 'lobby.connecting': 'Connecting…',
    'game.round_night': 'Night {n}', 'game.round_day': 'Day {n}',
    'game.night': 'Night falls', 'game.dawn': 'Dawn breaks', 'game.discussion': 'Discussion',
    'game.vote': 'Exile vote', 'game.last_words': 'Last words', 'game.hunter': "Hunter's shot", 'game.ended': 'Game over',
    'game.seat': 'Seat {n}', 'game.you': 'You', 'game.out': 'Out',
    'game.role_card': 'Role', 'game.waiting': 'Waiting…', 'game.select': 'Pick a target',
    'game.confirm': 'Confirm', 'game.skip': 'Skip', 'game.abstain': 'Abstain', 'game.voted': 'Voted',
    'game.vote_wait': 'Waiting for other votes…', 'game.your_speech': 'Your turn to speak', 'game.end_speak': 'End turn',
    'game.speaking': 'Seat {n} speaking', 'game.eliminated': 'You are out · God view', 'game.watching': 'Watching',
    'game.chat': 'Chat', 'game.dead_chat': 'Dead chat', 'game.send': 'Send', 'game.mic': 'Speak',
    'game.voice': 'Voice', 'voice.fail': 'Voice unavailable (microphone permission needed)',
    'voice.connecting': 'Connecting voice…',
    'game.listening': 'Listening…', 'game.asr_fail': 'Nothing recognized',
    'game.role.intro': 'About', 'game.role.how': 'How to play', 'game.role.tips': 'Tips',
    'game.role.team': 'Pack', 'game.role.checks': 'Inspections',
    'game.leave': 'Leave match', 'game.leave_ask': 'Leave the match?', 'game.leave_room_ask': 'Leave the room?',
    'game.reconnect': 'Connection lost, reconnecting…', 'game.spectator': 'Spectator', 'game.witch_heal': 'Antidote',
    'game.witch_poison': 'Poison', 'game.witch_none': 'A quiet night', 'game.witch_info': 'Seat {n} was attacked',
    'game.poison_target': 'Pick a poison target',
    'game.knight': 'Duel: pick a player', 'game.knight_hint': 'A wolf dies; anyone else means you die (once per game)',
    'game.wwk': 'Detonate: take one player', 'game.wwk_hint': 'You die at once and take the target with you (once per game)',
    'game.cupid': 'Pick two lovers', 'game.cupid_hint': 'Tap two seats; when one dies the other dies of grief (first night only)',
    'game.cupid_need': 'Picked {n}/2',
    'game.gravekeeper': 'From the grave', 'game.grave_seen': 'Got it',
    'game.win_lovers': 'Lovers win',
    'role.lovers': 'Lovers',
    'role.grave_wolf': 'The last exiled player WAS a werewolf', 'role.grave_good': 'The last exiled player was GOOD',
    'role.grave_none': 'Nobody has been exiled yet',
    'role.duel_used': 'You already duelled this game', 'role.bomb_used': 'You already detonated this game',
    'result.title': 'Result', 'result.good': 'Good wins', 'result.wolf': 'Wolves win',
    'result.mvp': 'MVP', 'result.stay': 'Stay', 'result.menu': 'Main menu',
    'result.win': 'W', 'result.lose': 'L', 'result.total': 'Score',
    'result.replay': 'Replay',
    'replay.title': 'Match replay', 'replay.meta': '{n} players · {w} wolves · {g} gods · {r} rounds',
    'replay.winner_good': 'Good wins', 'replay.winner_wolf': 'Wolves win', 'replay.winner_lovers': 'Lovers win',
    'replay.start': 'Game start: {n} players seated', 'replay.night': 'Night {n}', 'replay.dawn': 'Day {n}',
    'replay.guard': '{name} guarded {target}', 'replay.wolf': 'Wolves attacked {target}',
    'replay.wolf_votes': 'wolf votes {detail}', 'replay.witch_save': 'Witch saved {target}',
    'replay.witch_poison': 'Witch poisoned {target}', 'replay.witch_pass': 'Witch used no potion',
    'replay.peace': 'A peaceful night', 'replay.seer': '{name} inspected {target}: {result}',
    'replay.result_wolf': 'Werewolf', 'replay.result_good': 'Good', 'replay.deaths': 'Killed at dawn: {seats}',
    'replay.speech': '{name} speaks', 'replay.chat': '{name}: {text}', 'replay.vote': 'Votes {detail}',
    'replay.exile_target': '{name} is exiled', 'replay.vote_tie': 'Tie — nobody is exiled',
    'replay.exile': '{name} is exiled', 'replay.idiot': '{name} reveals as the Idiot and survives',
    'replay.hunter': 'Hunter {name} shoots {target}', 'replay.hunter_pass': 'Hunter {name} holds fire',
    'replay.knight_hit': 'Knight {name} duels {target}: the wolf falls', 'replay.knight_miss': 'Knight {name} duels {target}: the knight falls',
    'replay.wwk': 'White Wolf King {name} detonates, taking {target}', 'replay.cupid': 'Cupid pairs {a} with {b}',
    'replay.grave': 'Gravekeeper learns: {info}', 'replay.grave_wolf': 'the last exile was a werewolf', 'replay.grave_good': 'the last exile was good',
    'replay.grief': '{b} dies of grief for {a}',
    'replay.end': 'Game over: {winner}', 'replay.dead': 'Out', 'replay.play': 'Play', 'replay.pause': 'Pause',
    'profile.replay_hint': 'Tap to review', 'profile.no_replay': 'No replay for this match',
    'err.full': 'Room is full', 'err.kicked': 'You were removed from the room', 'err.closed': 'The host closed the room',
    'err.generic': 'Invalid action', 'err.net': 'Network error: {err}', 'err.guard': 'Cannot guard the same player twice',
    'err.leave': 'You left the room',
    'ev.night': 'Night {n} falls', 'ev.dawn': 'Day {n} breaks',
    'ev.deaths': 'Eliminated tonight: {seats}', 'ev.peace': 'A peaceful night',
    'ev.vote_start': 'Voting begins', 'ev.vote_result': '{name} is exiled', 'ev.vote_tie': 'Tie — nobody is exiled',
    'ev.hunter': 'Hunter {name} shoots {target}', 'ev.hunter_skip': 'Hunter {name} holds fire',
    'ev.guard_saved': 'The guard blocked a kill', 'ev.witch_save': 'The witch used the antidote', 'ev.witch_poison': 'The witch used poison',
    'ev.speaking': '{name} speaks now', 'ev.join': '{name} joined', 'ev.leave': '{name} left',
    'ev.reconnect': '{name} reconnected', 'ev.disconnect': '{name} lost connection',
    'ev.wwk': 'White Wolf King {name} detonates, taking {target}',
    'ev.cupid': 'Cupid pairs seats {a} and {b} as lovers',
    'ev.knight_hit': 'Knight {name} duels {target}: a wolf falls',
    'ev.knight_miss': 'Knight {name} duels {target}: the knight falls',
    'ev.grief': 'Seat {b} dies of grief for lover {a}',
    'ev.spectator_join': '{name} joined the bench', 'ev.config': 'Host updated the setup', 'ev.start': 'Seats full — the game begins',
    'game.idiot_reveal': 'Seat {n} is the Idiot: revealed and saved'
  }
};
var MENU_KEYS = [
  ['play', '🐺', '#e2455c', 'play_sub'],
  ['lang', '🌐', '#5aa9e6', 'lang_sub'],
  ['settings', '⚙️', '#a06bf0', 'settings_sub'],
  ['tutorial', '📖', '#f3c46b', 'tutorial_sub'],
  ['profile', '👤', '#3fbf8f', 'profile_sub']
];

/* ----------------------------------------------------------------- roles */
var ROLES = {
  wolf: {
    team: 'wolf', color: '#e2455c',
    zh: { name: '狼人', camp: '狼人阵营', intro: '白天混在人群里，夜里睁眼选择猎物。你要做的不是证明自己无辜，而是让别人比你更像狼。', how: '每晚与所有狼队友（含白狼王）一起睁眼，各自选一名目标，多数票的目标被击杀，平票随机。你们互相看得见身份。白天没有技能，只能靠发言、带票和伪装活下去。', tips: '刀口优先神职，其次才是平民；白天别急着抢话，先看谁在认真听逻辑。' },
    en: { name: 'Werewolf', camp: 'Wolf camp', intro: 'By day you blend in; by night you pick the prey. Your job is not to look innocent — it is to make someone else look guiltier.', how: 'Each night every wolf (including the White Wolf King) picks a target; the majority choice dies, ties are broken at random. Wolves see each other\'s identity. You have no day power — only speech, votes and disguise.', tips: 'Kill gods first, villagers second. Do not rush to talk; watch who argues real logic.' }
  },
  villager: {
    team: 'villager', color: '#7fc7ff',
    zh: { name: '平民', camp: '好人阵营', intro: '没有技能，只有一张嘴和一票。可正是这些普通人的判断，决定了村子能不能活到天亮。', how: '没有任何夜间行动，夜晚全程闭眼。白天依次发言、互相盘逻辑，然后投票放逐一人；平民也会被女巫毒、被猎人枪、被骑士决斗带走，所以位置和发言要稳。', tips: '认真听逻辑，别被人带节奏；弃票等于把主动权送给狼人。' },
    en: { name: 'Villager', camp: 'Good camp', intro: 'No powers — just a voice and a vote. Yet it is ordinary judgement that decides whether the village sees another dawn.', how: 'No night action: your eyes stay shut. By day you speak in turn, argue the logic, then vote to exile one player. You can still be poisoned, shot or killed in a duel, so keep your position credible.', tips: 'Listen for logic instead of noise, and never abstain — that hands the initiative to the wolves.' }
  },
  seer: {
    team: 'god', color: '#f3c46b',
    zh: { name: '预言家', camp: '好人阵营 · 神职', intro: '每晚可以看清一个人的灵魂颜色。你是好人阵营的眼睛，也是狼人第一个想除掉的人。', how: '每晚查验一名存活玩家，结果只有「狼人」或「好人」两种（神职与平民都算好人，看不出具体身份）。查验结果只有你自己能看到，白天报不报、报多少由你决定。', tips: '首夜查验信息很关键；报查杀时要给出清晰的发言逻辑，否则容易被当成悍跳狼。' },
    en: { name: 'Seer', camp: 'Good camp · God', intro: 'Each night you see the colour of one soul. You are the village\'s eyes — and the first head the wolves want on a pike.', how: 'Inspect one living player each night; the answer is only \'Werewolf\' or \'good\' (gods and villagers both read as good, you never see the exact role). Only you see the result — how much you reveal by day is your call.', tips: 'Night-one information is gold. When you call a wolf, explain your reasoning or you will be read as a fake claim.' }
  },
  witch: {
    team: 'god', color: '#a06bf0',
    zh: { name: '女巫', camp: '好人阵营 · 神职', intro: '一瓶解药，一瓶毒药，一夜只能用一瓶。你握着整个村子的生死，也握着狼人最忌惮的底牌。', how: '每晚得知狼人刀了谁，然后二选一：用解药救下他，或用毒药毒杀任意一名存活玩家（也可以都不用）。解药、毒药各只有一瓶，同一晚只能用其中一瓶。解药只在首夜可以救自己，之后不能自救。', tips: '首夜通常救人；毒药要留给确定的狼，毒错一个好人往往直接崩盘。' },
    en: { name: 'Witch', camp: 'Good camp · God', intro: 'One antidote, one poison, only one per night. You hold the village\'s life in your hands — and the wolves know it.', how: 'Each night you learn who the wolves attacked, then choose one: save them with the antidote, or poison any living player (or do nothing). You own one dose of each and may use only one per night. The antidote may save you on night one only.', tips: 'Save on night one as a rule; keep the poison for a confirmed wolf — a bad poison can lose the game outright.' }
  },
  hunter: {
    team: 'god', color: '#ff8b5c',
    zh: { name: '猎人', camp: '好人阵营 · 神职', intro: '枪里有最后一颗子弹。狼人不怕你活着，怕的是你倒下时还拉着一个人一起走。', how: '只有被狼人击杀、或被投票放逐时可以开枪，带走一名存活玩家（也可以不开枪）。被女巫毒杀、被骑士决斗带走、或情侣殉情时，枪打不响。', tips: '枪口要对着最像狼的人；被人怀疑时，威慑力本身就是你的武器。' },
    en: { name: 'Hunter', camp: 'Good camp · God', intro: 'One bullet left in the chamber. Wolves do not fear your life — they fear who you take with you.', how: 'You may shoot one living player (or hold fire) only when the wolves kill you or the vote exiles you. If you are poisoned, killed in a duel, or die of grief for a lover, the gun stays silent.', tips: 'Aim at your strongest wolf read; while alive, the threat alone is a weapon.' }
  },
  guard: {
    team: 'god', color: '#5ad3a0',
    zh: { name: '守卫', camp: '好人阵营 · 神职', intro: '每夜守在一扇门外。你不知道门后是谁，但你知道狼人今晚会来。', how: '每晚守护一名存活玩家（可以守自己），使其当夜免于狼刀。不能连续两晚守护同一个人。如果守卫和女巫的解药同时作用在同一个人身上（同守同救），这个人依然会死；守卫只挡狼刀，挡不住女巫的毒。', tips: '守人不守口，别把守护对象说出去；关键回合守住预言家或女巫。' },
    en: { name: 'Guard', camp: 'Good camp · God', intro: 'Every night you stand outside a door. You do not know who is behind it — only that the wolves are coming.', how: 'Protect one living player each night (yourself included) from the wolf kill. You cannot guard the same player twice in a row. If the witch also saves that target, the double save fails and they still die. Guards stop knives, not poison.', tips: 'Never reveal who you guarded. Shield the seer or witch on critical nights.' }
  },
  idiot: {
    team: 'god', color: '#c47bf0',
    zh: { name: '白痴', camp: '好人阵营 · 神职', intro: '被冤枉时翻开底牌，全村都看清了你的身份——包括狼人。活着，但再也投不了票。', how: '被投票放逐时自动翻开身份牌，免于这次放逐并继续存活，但从此永久失去投票权（仍可发言）。被狼人击杀、被毒杀、被决斗带走时正常死亡，翻牌救不了你。整局只触发一次。', tips: '翻牌等于暴露自己，但能保住一个好人轮次；翻牌后依然可以发言带票。' },
    en: { name: 'Idiot', camp: 'Good camp · God', intro: 'When the mob turns on you, flip your card. Everyone sees who you are — including the wolves. You live, but never vote again.', how: 'If the vote exiles you, your card flips automatically: you survive that exile but lose your vote for the rest of the game (you may still talk). A wolf kill, poison or duel still kills you. Triggers once.', tips: 'Revealing costs your vote but saves a good-side round; you can still talk and steer the vote.' }
  },
  white_wolf_king: {
    team: 'wolf', color: '#ff4d6d',
    zh: { name: '白狼王', camp: '狼人阵营 · 特殊狼', intro: '狼群里唯一敢在白天掀桌子的那个。你随时可以自爆，而爆炸声里必须带走一个好人。', how: '每晚和白狼一起参与刀人，互相可见。白天讨论阶段可以自爆（整局一次）：你立刻出局，并指定带走一名存活玩家。自爆后本日继续正常投票。若你先被投票、毒杀或决斗杀死，就再也无法自爆。', tips: '自爆是被查杀时的止损手段——带走预言家或女巫，比被投出去划算得多。' },
    en: { name: 'White Wolf King', camp: 'Wolf camp · Special wolf', intro: 'The only wolf bold enough to flip the table in daylight. You may self-destruct at any time — and the blast must take a good player with it.', how: 'You kill alongside the wolves each night and see them. During the day\'s discussion you may detonate once: you die immediately and name one living player to die with you. The day\'s vote still happens. If you are exiled, poisoned or killed in a duel first, you lose the blast.', tips: 'Detonating is the play when you have been checked — taking the seer or witch with you beats being voted out.' }
  },
  knight: {
    team: 'god', color: '#6fd0ff',
    zh: { name: '骑士', camp: '好人阵营 · 神职', intro: '白天的剑比夜晚的刀更快。你敢当众决斗，赌的是自己看人的眼光。', how: '白天讨论阶段可以翻牌决斗一名存活玩家（整局一次）：对方是狼人，对方立刻出局；对方是好人，你自己立刻出局。决斗结算后当天投票照常进行。决斗不触发猎人的枪。', tips: '只在你真的确定时才拔剑；决斗错一个好人，等于白送狼人一个轮次。' },
    en: { name: 'Knight', camp: 'Good camp · God', intro: 'The blade is faster by day than the knife is by night. You duel in public and bet on your read.', how: 'During the day\'s discussion you may challenge one living player (once per game): if they are a wolf, they die at once; if they are good, you die at once. The vote that day still happens. A duel does not trigger the hunter\'s gun.', tips: 'Only draw when you are certain; duelling a good player hands the wolves a free round.' }
  },
  gravekeeper: {
    team: 'god', color: '#b9a6d8',
    zh: { name: '守墓人', camp: '好人阵营 · 神职', intro: '你替村子记住每一个被埋掉的人。坟土不会说谎，说谎的是活着的人。', how: '每晚得知「上一轮被投票放逐的玩家是不是狼人」，答案只有是或否（第一夜没有信息）。这是纯信息技能，不需要选择目标，也无法验证被刀、被毒的人。', tips: '墓里出来的答案是铁证：放逐的是狼，说明好人那一天投对了；放逐的是好人，就要回头查带票的人。' },
    en: { name: 'Gravekeeper', camp: 'Good camp · God', intro: 'You remember everyone the village buries. Grave soil does not lie — the living do.', how: 'Each night you learn whether the player exiled by the previous vote was a werewolf — yes or no (no information on night one). Pure information: no target to pick, and it says nothing about players killed at night.', tips: 'The grave is hard evidence: a wolf exile means the village read right; a good exile means check who pushed the vote.' }
  },
  cupid: {
    team: 'god', color: '#ff9ad5',
    zh: { name: '丘比特', camp: '好人阵营 · 神职', intro: '第一夜你射出的两支箭，会把两个陌生人的命绑在一起。他们可能至死都不知道是谁牵的线。', how: '只在第一夜行动：选择两名玩家（可以包含自己）结为情侣。情侣中任何一人死亡，另一人立刻殉情。若情侣分属不同阵营，且场上最后只剩他们两人，则情侣单独获胜；否则按各自阵营正常结算。情侣互相知道对方身份。', tips: '别把情侣连成狼+狼或神+神却毫无收益；连到狼时，你等于给自己也埋了一个殉情陷阱。' },
    en: { name: 'Cupid', camp: 'Good camp · God', intro: 'Two arrows on the first night tie two strangers\' lives together. They may never learn who pulled the string.', how: 'First night only: pick two players (yourself included) as lovers. When one lover dies, the other dies of grief at once. If the lovers are from different camps and they are the last two alive, the lovers win alone; otherwise normal camp victory applies. Lovers know each other\'s identity.', tips: 'Do not waste the link on wolf+wolf or god+god with no upside; pairing a wolf also plants a grief trap for yourself.' }
  }
};

/* ----------------------------------------------------------------- state */
var S = {
  screen: 'splash',
  lang: 'zh',
  profile: { nick: '', matches: [], portMapping: true, fixedPort: 0, meshNode: '', meshNodes: [], meshEnabled: true },
  link: { host: '', port: 0, attempts: 0, connecting: false },
  token: null,
  seat: null,
  spectator: false,
  host: false,
  room: null,
  snap: null,
  chats: [],
  results: null,
  replay: null,
  rpEvents: [],
  rpIndex: 0,
  rpFrom: 'result',
  rpPlaying: false,
  rpTimer: null,
  picked: null,
  actionSig: '',
  cupidPick: [],
  dayOff: '',
  timer: 0,
  sheet: '',
  sheetRole: '',
  speechBusy: false,
  voiceReady: false,
  voiceTalking: false,
  voicePending: false,
  voiceInfo: null,
  splashReady: false,
  leaving: false,
  joining: false,
  isHost: false,
  hostInfo: null,
  hostStarting: false,
  mesh: null,
  meshState: '',
  meshError: '',
  meshJoinPending: false,
  viaMesh: false,
  roomKey: '',
  relayVoicePort: 0,
  createCfg: { players: 12, wolves: 4, gods: 4 },
  cfgDraft: null,
  joinTimer: null,
  toastTimer: null
};

var BR = window.WH || (window.WH = {});

function $(sel) { return document.querySelector(sel); }
function esc(v) {
  return String(v == null ? '' : v).replace(/[&<>"']/g, function (c) {
    return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
  });
}
function t(key, vars) {
  var d = I18N[S.lang] || I18N.zh;
  var s = d[key];
  if (s == null) s = I18N.zh[key];
  if (s == null) s = key;
  if (vars) {
    Object.keys(vars).forEach(function (k) {
      s = s.split('{' + k + '}').join(String(vars[k]));
    });
  }
  return s;
}
function seatsText(arr) {
  if (!arr || !arr.length) return '';
  return arr.join(S.lang === 'zh' ? '、' : ', ');
}
function roleName(role) {
  var r = ROLES[role];
  return r ? r[S.lang].name : role;
}
function toast(msg) {
  var el = $('#toast');
  if (!el) return;
  el.textContent = msg;
  el.classList.add('show');
  clearTimeout(S.toastTimer);
  S.toastTimer = setTimeout(function () { el.classList.remove('show'); }, 2300);
}

/* --------------------------------------------------------------- profile */
function loadProfile() {
  var raw = '';
  try { raw = BR.prefs ? BR.prefs() : ''; } catch (e) { raw = ''; }
  if (!raw) { try { raw = localStorage.getItem('wolfhall') || ''; } catch (e) { raw = ''; } }
  if (raw) {
    try {
      var p = JSON.parse(raw);
      if (p && typeof p === 'object') {
        S.profile.nick = String(p.nick || '');
        S.profile.matches = Array.isArray(p.matches) ? p.matches : [];
        if (p.lang === 'en' || p.lang === 'zh') S.lang = p.lang;
        S.profile.portMapping = p.portMapping !== false;
        S.profile.fixedPort = parseInt(p.fixedPort, 10) || 0;
        S.profile.meshNode = String(p.meshNode || '');
        S.profile.meshNodes = Array.isArray(p.meshNodes) ? p.meshNodes : [];
        S.profile.meshEnabled = p.meshEnabled !== false;
      }
    } catch (e) { /* ignore */ }
  }
  if (!S.profile.nick) {
    var loc = 'zh';
    try { if ((BR.locale ? BR.locale() : navigator.language || '').toLowerCase().indexOf('zh') !== 0) loc = 'en'; } catch (e) { loc = 'zh'; }
    S.lang = loc;
  }
}
function saveProfile() {
  var raw = JSON.stringify({
    nick: S.profile.nick, lang: S.lang, matches: S.profile.matches.slice(0, 200),
    portMapping: S.profile.portMapping !== false,
    fixedPort: S.profile.fixedPort || 0,
    meshNode: S.profile.meshNode || '',
    meshNodes: customNodes(),
    meshEnabled: S.profile.meshEnabled !== false
  });
  try { if (BR.savePrefs) BR.savePrefs(raw); } catch (e) { /* ignore */ }
  try { localStorage.setItem('wolfhall', raw); } catch (e) { /* ignore */ }
}

/* ------------------------------------------------------------- invite code */
function decodeCode(input) {
  var raw = String(input || '').trim().toUpperCase();
  var direct = raw.match(/^([0-9]{1,3}(?:\.[0-9]{1,3}){3}):([0-9]{1,5})$/);
  if (direct) return { host: direct[1], port: parseInt(direct[2], 10) };
  var s = raw.replace(/[^0-9A-Z]/g, '');
  if (s.length !== 12) return null;

  function dec(str) {
    var bits = 0, val = 0, out = [];
    for (var i = 0; i < str.length; i++) {
      var v = ABC.indexOf(str.charAt(i));
      if (v < 0) throw new Error('bad');
      val = (val << 5) | v;
      bits += 5;
      if (bits >= 8) { bits -= 8; out.push((val >> bits) & 255); }
    }
    return out;
  }
  try {
    var body = dec(s.slice(0, 10));
    var chk = dec(s.slice(10))[0];
    if (body.length < 6) return null;
    var sum = body[0] + body[1] + body[2] + body[3] + body[4] + body[5];
    if (((sum * 31 + 17) & 255) !== chk) return null;
    var port = (body[4] << 8) | body[5];
    if (port < 1) return null;
    return { host: body.slice(0, 4).join('.'), port: port };
  } catch (e) {
    return null;
  }
}

/* ------------------------------------------------------------------ router */
function go(name) {
  if (name !== 'replay') rpStop();
  S.screen = name;
  try { if (BR.setScreen) BR.setScreen(name); } catch (e) { /* ignore */ }
  render();
}

function back() {
  if (S.screen === 'replay') { go(S.rpFrom || 'profile'); return; }
  if (S.screen === 'about') { go('settings'); return; }
  if (S.screen === 'menu') { try { BR.exitApp && BR.exitApp(); } catch (e) { /* ignore */ } return; }
  if (S.screen === 'lobby') { confirmLeaveRoom(); return; }
  if (S.screen === 'game') { confirmLeaveGame(); return; }
  if (S.screen === 'join') { go('play'); return; }
  if (S.screen === 'create') { go('play'); return; }
  if (S.screen === 'nickname') { if (S.profile.nick) go('menu'); return; }
  go('menu');
}

function render() {
  var app = $('#app');
  if (!app) return;
  var html = '';
  switch (S.screen) {
    case 'splash': html = viewSplash(); break;
    case 'nickname': html = viewNickname(); break;
    case 'menu': html = viewMenu(); break;
    case 'lang': html = viewLang(); break;
    case 'settings': html = viewSettings(); break;
    case 'about': html = viewAbout(); break;
    case 'credits': html = viewCredits(); break;
    case 'nodes': html = viewNodes(); break;
    case 'tutorial': html = viewTutorial(); break;
    case 'profile': html = viewProfile(); break;
    case 'play': html = viewPlay(); break;
    case 'join': html = viewJoin(); break;
    case 'create': html = viewCreate(); break;
    case 'lobby': html = viewLobby(); break;
    case 'game': html = viewGame(); break;
    case 'replay': html = viewReplay(); break;
    case 'result': html = viewResult(); break;
    default: html = viewMenu();
  }
  app.innerHTML = html;
  if (S.screen === 'splash' && !S.splashReady) startSplash();
  if (S.screen === 'game') syncTimer();
}

/* ------------------------------------------------------------------ views */
function topbar(title, sub) {
  return '<div class="topbar">' +
    '<button class="backbtn" data-a="back">‹</button>' +
    '<div style="flex:1;min-width:0"><div class="title">' + esc(title) + '</div>' +
    (sub ? '<div class="small muted" style="margin-top:2px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">' + esc(sub) + '</div>' : '') +
    '</div></div>';
}

function viewSplash() {
  return '<div class="screen splash">' +
    '<div style="flex:1"></div>' +
    '<div class="logo">🐺</div>' +
    '<div class="h1" style="font-size:34px">' + t('app.title') + '</div>' +
    '<div class="muted" style="margin-top:6px">' + t('app.sub') + '</div>' +
    '<div class="bar"><i></i></div>' +
    '<div id="splashHint" class="muted" style="margin-top:16px;font-size:13px">' + t('splash.loading') + '</div>' +
    '<div style="flex:1"></div>' +
    '<div class="dim" style="font-size:11px;margin-bottom:8px">V' + VERSION + '</div>' +
    '</div>';
}

function startSplash() {
  var p = 0;
  var timer = setInterval(function () {
    p = Math.min(1, p + 0.05);
    var bar = document.querySelector('.bar > i');
    if (bar) bar.style.width = (p * 100) + '%';
    if (p >= 1) {
      clearInterval(timer);
      S.splashReady = true;
      var hint = $('#splashHint');
      if (hint) { hint.textContent = t('splash.tap'); hint.className = ''; hint.style.fontWeight = '700'; }
    }
  }, 55);
}

function viewNickname() {
  return '<div class="screen">' +
    '<div style="flex:1"></div>' +
    '<div class="center" style="text-align:center">' +
    '<div class="h1">' + t('setup.title') + '</div>' +
    '<div class="muted" style="margin:10px 0 26px;max-width:300px">' + t('setup.sub') + '</div>' +
    '<input id="nick" class="input" maxlength="12" placeholder="' + t('setup.ph') + '" style="text-align:center">' +
    '<button class="btn primary wide" style="margin-top:14px" data-a="save-nick">' + t('setup.enter') + '</button>' +
    '</div>' +
    '<div style="flex:1"></div></div>';
}

function viewMenu() {
  var items = MENU_KEYS.map(function (it) {
    var key = it[0], icon = it[1], color = it[2];
    return '<div class="menu-item" data-a="nav" data-s="' + key + '">' +
      '<div class="accent-line" style="background:' + color + '"></div>' +
      '<div class="ico">' + icon + '</div>' +
      '<div class="txt"><div class="name">' + (key === 'lang' ? t('lang.title') : t('menu.' + key)) + '</div>' +
      '<div class="sub">' + t(it[3]) + '</div></div>' +
      '<div class="arrow">›</div></div>';
  }).join('');
  return '<div class="screen">' +
    '<div style="padding:14px 2px 16px">' +
    '<div class="small muted">' + t('menu.hello') + '</div>' +
    '<div class="h1">' + esc(S.profile.nick) + '</div></div>' +
    items +
    '<div style="flex:1"></div>' +
    '<div class="dim small" style="text-align:center;padding:8px 0">' + t('mp.host_note') + '</div>' +
    '</div>';
}

function viewLang() {
  function opt(code, label) {
    var on = S.lang === code;
    return '<div class="card" data-a="lang" data-s="' + code + '" style="margin-bottom:10px;display:flex;align-items:center;' +
      (on ? 'border-color:var(--accent)' : '') + '">' +
      '<div style="flex:1;font-size:17px;font-weight:700">' + label + '</div>' +
      (on ? '<div style="color:var(--accent);font-size:20px">✓</div>' : '') + '</div>';
  }
  return '<div class="screen">' + topbar(t('lang.title'), t('lang.hint')) +
    opt('zh', '简体中文') + opt('en', 'English') + '</div>';
}

var CREDITS = [
  { name: 'EasyTier', author: 'EasyTier 项目 / contributors', license: 'LGPL-3.0', url: 'https://github.com/EasyTier/EasyTier', group: 'component',
    use: { zh: 'P2P 联机组网组件：免 TUN 的端口转发与虚拟网络。', en: 'P2P mesh networking: TUN-less port forwarding on a virtual network.' } },
  { name: 'Campfire', author: 'Xocio', license: 'GPL-3.0', url: 'https://github.com/Xocio/Campfire', group: 'inspiration',
    use: { zh: '联机方案参考：邀请码编码方式与免 TUN 组网思路；默认公共节点列表与传输方式取自其开源代码，节点列表服务 api.mccampfire.top 亦为其提供；未包含其程序代码。', en: 'Networking design reference: invite-code layout and TUN-less approach. The default public-node list and transports come from its open-source code; the node-list service api.mccampfire.top is theirs. No program code is included.' } },
  { name: 'Python', author: 'Python Software Foundation', license: 'PSF-2.0', url: 'https://www.python.org', group: 'component',
    use: { zh: '游戏规则引擎与服务器运行时。', en: 'Rules engine and server runtime.' } },
  { name: 'Chaquopy', author: 'Malcolm Smith', license: 'MIT', url: 'https://chaquo.com/chaquopy/', group: 'component',
    use: { zh: 'Android 内嵌 Python 运行时。', en: 'Embedded Python runtime on Android.' } },
  { name: 'Tcl/Tk', author: 'Tcl Core Team', license: 'BSD-style', url: 'https://www.tcl.tk', group: 'component',
    use: { zh: '电脑版图形界面。', en: 'Desktop user interface.' } },
  { name: 'sounddevice / PortAudio', author: 'Matthias Geier; PortAudio team', license: 'MIT', url: 'https://github.com/spatialaudio/python-sounddevice', group: 'component',
    use: { zh: '电脑版语音采集与播放。', en: 'Desktop voice capture and playback.' } },
  { name: 'NumPy', author: 'NumPy developers', license: 'BSD-3-Clause', url: 'https://numpy.org', group: 'component',
    use: { zh: '语音数据的数值处理。', en: 'Numeric processing of voice buffers.' } },
  { name: 'Pillow', author: 'Pillow contributors', license: 'MIT-CMU', url: 'https://python-pillow.org', group: 'component',
    use: { zh: '图标与头像绘制。', en: 'Icons and avatar rendering.' } }
];

var DEFAULT_FEED_URL = 'https://api.mccampfire.top/v1/nodes';

// Same nodes and transports as Campfire's built-in public list.
var BUILTIN_NODES = [
  { name: '上海 · 电信', uri: 'tcp://225284.xyz:11010' },
  { name: '厦门 · 电信', uri: 'tcp://easytier.weiai.org.cn:11010' },
  { name: '重庆 · 移动', uri: 'tcp://183.230.36.171:11010' },
  { name: '郑州 · BGP', uri: 'udp://et.basd1.de:11010' },
  { name: '上海 · BGP', uri: 'tcp://et.sumnight.top:11010', limited: true },
  { name: '北京 · EdgeOne', uri: 'wss://et.chinokou.cn' },
  { name: '昆明 · 联通', uri: 'https://et-public.lctn.top' },
  { name: '美国 · Cloudflare', uri: 'wss://et.xn--6kr850c.com' },
  { name: '美国 · Cloudflare 2', uri: 'https://etnode.zkitefly.eu.org/node2' }
];

function nodeUri(n) {
  if (n && n.uri) return n.uri;
  return 'tcp://' + ((n && n.host) || '') + ':' + ((n && n.port) || 11010);
}

function customNodes() {
  var list = S.profile.meshNodes;
  return Array.isArray(list) ? list : [];
}
function feedNodes() {
  var list = S.profile.nodeFeedNodes;
  return Array.isArray(list) ? list : [];
}
function allNodes() {
  var out = [], seen = {};
  [['builtin', BUILTIN_NODES], ['feed', feedNodes()], ['custom', customNodes()]].forEach(function (group) {
    group[1].forEach(function (n) {
      var key = nodeUri(n);
      if (seen[key]) return;
      seen[key] = 1;
      out.push({ name: n.name, host: n.host, port: n.port, uri: key, limited: !!n.limited, source: group[0] });
    });
  });
  return out;
}
function feedUrl() {
  var v = S.profile.nodeFeedUrl;
  var text = typeof v === 'string' ? v.trim() : '';
  return text || DEFAULT_FEED_URL;  // blank means "use the default list"
}
function feedIsDefault() {
  return feedUrl() === DEFAULT_FEED_URL;
}
function feedAge(ts) {
  if (!ts) return '—';
  var d = Math.max(0, Math.floor((Date.now() - ts) / 1000));
  if (d < 90) return S.lang === 'zh' ? '刚刚' : 'just now';
  var m = Math.floor(d / 60);
  if (m < 60) return S.lang === 'zh' ? m + ' 分钟前' : m + ' min ago';
  var h = Math.floor(m / 60);
  if (h < 48) return S.lang === 'zh' ? h + ' 小时前' : h + ' h ago';
  return S.lang === 'zh' ? Math.floor(h / 24) + ' 天前' : Math.floor(h / 24) + ' d ago';
}
function refreshNodeFeed() {
  var url = feedUrl().trim();
  var tip = document.getElementById('feedTip');
  if (!url) return;
  if (tip) { tip.textContent = t('nodes.feed_updating'); tip.style.color = 'var(--muted)'; }
  fetch(url, { cache: 'no-store' }).then(function (r) {
    if (!r.ok) throw new Error('HTTP ' + r.status);
    return r.json();
  }).then(function (data) {
    var items = Array.isArray(data) ? data : (data && (data.nodes || data.servers)) || [];
    var clean = [];
    items.forEach(function (n) {
      if (typeof n === 'string') n = { uri: n };
      if (!n) return;
      if (!n.uri && n.host) {
        var host0 = String(n.host).trim();
        var port0 = parseInt(n.port || 11010, 10);
        if (!host0 || /[\s\/]/.test(host0) || !(port0 > 0 && port0 < 65536)) return;
        n = { uri: 'tcp://' + host0 + ':' + port0 };
      }
      var uri = String(n.uri || '').trim();
      if (!/^(tcp|udp|ws|wss|http|https):\/\/[^\s\/]+/.test(uri)) return;
      if (clean.some(function (c) { return c.uri === uri; })) return;
      var label = n.name;
      if (!label && n.region) label = n.region.zh || n.region.en;
      if (!label) label = n.provider || uri;
      clean.push({ name: String(label).slice(0, 32), uri: uri, limited: !!n.limited });
    });
    if (!clean.length) throw new Error('empty list');
    S.profile.nodeFeedNodes = clean;
    S.profile.nodeFeedAt = Date.now();
    saveProfile();
    render();
    var box = document.getElementById('feedTip');
    if (box) { box.textContent = t('nodes.feed_ok', { n: clean.length }); box.style.color = 'var(--green,#3fbf8f)'; }
  }).catch(function (e) {
    var box = document.getElementById('feedTip');
    if (box) {
      box.textContent = t('nodes.feed_err', { err: String((e && e.message) || e).slice(0, 60) });
      box.style.color = 'var(--danger,#ff5d5d)';
    }
  });
}
function currentNodeName() {
  return S.profile.meshNode || (allNodes()[0] ? allNodes()[0].name : '');
}
function currentNodeUri() {
  var name = S.profile.meshNode;
  var list = allNodes();
  for (var i = 0; i < list.length; i++) {
    if (list[i].name === name) return nodeUri(list[i]);
  }
  return list.length ? nodeUri(list[0]) : '';
}
function meshReady() {
  try { return !!(BR.meshAvailable && BR.meshAvailable()); } catch (e) { return false; }
}
function openLink(url) {
  try {
    if (BR.openUrl) { BR.openUrl(url); return; }
  } catch (e) { /* fall through */ }
  try { window.open(url, '_blank'); } catch (e2) { /* ignore */ }
}

function viewCredits() {
  function group(g) {
    return CREDITS.filter(function (c) { return c.group === g; }).map(function (c) {
      return '<div class="card" style="margin-bottom:8px">' +
        '<div class="row between" style="align-items:center">' +
        '<div class="bold">' + esc(c.name) + '</div>' +
        '<div class="small muted">' + esc(c.license) + '</div></div>' +
        '<div class="small muted" style="margin-top:4px">' + t('credits.author') + ': ' + esc(c.author) + '</div>' +
        '<div class="small" style="margin-top:6px;line-height:1.5">' + esc(c.use[S.lang] || c.use.zh) + '</div>' +
        '<div class="small" style="margin-top:8px;color:var(--blue,#5aa9e6);text-decoration:underline" data-a="open-link" data-url="' +
        esc(c.url) + '">' + esc(c.url) + '</div>' +
        '</div>';
    }).join('');
  }
  return '<div class="screen">' + topbar(t('credits.title'), t('credits.intro')) +
    '<div class="small muted" style="margin:10px 2px 6px">' + t('credits.group_component') + '</div>' + group('component') +
    '<div class="small muted" style="margin:14px 2px 6px">' + t('credits.group_inspiration') + '</div>' + group('inspiration') +
    '</div>';
}

function viewNodes() {
  var current = currentNodeName();
  function row(n, custom) {
    var active = n.name === current;
    return '<div class="card" style="margin-bottom:8px;display:flex;align-items:center;gap:10px">' +
      '<div style="flex:1"><div class="bold">' + esc(n.name) + '</div>' +
      '<div class="small muted">' + esc(nodeUri(n)) + '</div></div>' +
      (active ? '<div class="small" style="color:var(--green,#3fbf8f)">' + t('nodes.in_use') + '</div>'
        : '<button class="btn ghost" style="padding:7px 10px;font-size:12px" data-a="node-use" data-n="' + esc(n.name) + '">' + t('nodes.use') + '</button>') +
      (custom ? '<button class="btn ghost" style="padding:7px 10px;font-size:12px" data-a="node-del" data-n="' + esc(n.name) + '">' + t('nodes.delete') + '</button>' : '') +
      '</div>';
  }
  var custom = customNodes();
  var merged = allNodes();
  function section(src, label) {
    var group = merged.filter(function (n) { return n.source === src; });
    if (!group.length) return '';
    return '<div class="small muted" style="margin:12px 2px 6px">' + label + '</div>' +
      group.map(function (n) { return row(n, src === 'custom'); }).join('');
  }
  var feedHref = feedUrl();
  var status = feedNodes().length
    ? t('nodes.feed_status', { age: feedAge(S.profile.nodeFeedAt), n: feedNodes().length })
    : t('nodes.feed_none');
  var useDefault = feedIsDefault();
  return '<div class="screen">' + topbar(t('nodes.title'), t('nodes.hint')) +
    '<div class="card" style="margin-bottom:10px">' +
    '<div class="bold">' + t('nodes.feed_title') + '</div>' +
    '<div class="small muted" style="margin:6px 0 8px;line-height:1.5">' + t('nodes.feed_hint') + '</div>' +
    '<input id="node-feed" class="input" placeholder="https://" value="' + esc(feedHref) + '">' +
    (useDefault ? '<div class="small" style="margin-top:6px;color:var(--gold,#f3c46b)">' + t('nodes.feed_default') + '</div>' : '') +
    '<div class="row" style="gap:8px;margin-top:8px">' +
    '<button class="btn ghost" style="flex:1" data-a="node-feed-save">' + t('nodes.feed_save') + '</button>' +
    '<button class="btn primary" style="flex:1" data-a="node-feed-refresh">' + t('nodes.feed_refresh') + '</button></div>' +
    '<div id="feedTip" class="small muted" style="margin-top:8px">' + status + '</div></div>' +
    section('builtin', t('nodes.builtin')) + section('feed', t('nodes.feed_section')) +
    '<div class="small muted" style="margin:14px 2px 6px">' + t('nodes.custom') + '</div>' +
    (custom.length ? '' : '<div class="small muted" style="margin:2px 2px 8px">' + t('nodes.empty') + '</div>') +
    '<div class="card"><div class="bold" style="margin-bottom:8px">' + t('nodes.add') + '</div>' +
    '<input id="node-host" class="input" placeholder="' + t('nodes.add_host') + '" style="margin-bottom:8px">' +
    '<div class="row" style="gap:8px;margin-bottom:8px">' +
    '<input id="node-port" class="input" inputmode="numeric" maxlength="5" value="11010" style="flex:1">' +
    '<input id="node-name" class="input" placeholder="' + t('nodes.add_name') + '" style="flex:2"></div>' +
    '<button class="btn primary wide" data-a="node-add">' + t('nodes.add') + '</button></div>' +
    '</div>';
}

function viewSettings() {
  var speech = false;
  try { speech = !!(BR.hasSpeech && BR.hasSpeech()); } catch (e) { speech = false; }
  return '<div class="screen">' + topbar(t('settings.title')) +
    '<div class="card" style="margin-bottom:10px">' +
    '<div class="muted small">' + t('settings.nick') + '</div>' +
    '<input id="nick" class="input" maxlength="12" value="' + esc(S.profile.nick) + '" style="margin-top:8px">' +
    '<button class="btn primary wide" style="margin-top:10px" data-a="save-nick">' + t('settings.save') + '</button>' +
    '<div id="saveTip" class="small" style="color:var(--green);height:16px;margin-top:6px"></div>' +
    '</div>' +
    '<div class="card" style="margin-bottom:10px">' +
    '<div class="row between"><div class="bold">' + t('settings.nat') + '</div>' +
    '<button class="btn ghost" style="padding:8px 12px;font-size:12px" data-a="toggle-nat">' +
    (S.profile.portMapping !== false ? t('settings.nat_on') : t('settings.nat_off')) + '</button></div>' +
    '<div class="muted small" style="margin-top:8px;line-height:1.5">' + t('settings.nat_hint') + '</div>' +
    '<div class="row" style="gap:8px;margin-top:10px">' +
    '<input id="fixport" class="input" inputmode="numeric" maxlength="5" placeholder="' + t('settings.port_ph') + '" value="' +
    (S.profile.fixedPort ? S.profile.fixedPort : '') + '" style="flex:1">' +
    '<button class="btn ghost" style="padding:8px 12px;font-size:12px" data-a="save-port">' + t('settings.save') + '</button>' +
    '</div>' +
    '<div class="muted small" style="margin-top:6px;line-height:1.5">' + t('settings.port_hint') + '</div>' +
    '</div>' +
    '<div class="card" style="margin-bottom:10px">' +
    '<div class="row between"><div class="bold">' + t('settings.mesh') + '</div>' +
    '<button class="btn ghost" style="padding:8px 12px;font-size:12px" data-a="toggle-mesh">' +
    (S.profile.meshEnabled !== false ? t('settings.mesh_on') : t('settings.mesh_off')) + '</button></div>' +
    '<div class="muted small" style="margin-top:8px;line-height:1.5">' + t('settings.mesh_hint') + '</div>' +
    '<div class="muted small" style="margin-top:6px">' + esc(currentNodeName()) + ' · ' + esc(currentNodeUri() || '—') + '</div>' +
    '</div>' +
    '<div class="card" data-a="open-nodes" style="margin-bottom:10px;cursor:pointer">' +
    '<div class="row between"><div class="bold">' + t('settings.nodes') + '</div>' +
    '<div style="color:var(--dim);font-size:20px">›</div></div>' +
    '<div class="small muted" style="margin-top:6px">' + t('settings.nodes_sub') + '</div></div>' +
    '<div class="card" style="margin-bottom:10px">' +
    '<div class="row between"><div class="bold">' + t('settings.log') + '</div>' +
    '<button class="btn ghost" style="padding:8px 12px;font-size:12px" data-a="share-log">' + t('settings.log_btn') + '</button></div>' +
    '<div class="muted small" style="margin-top:8px;line-height:1.5">' + t('settings.log_hint') + '</div>' +
    '</div>' +
    '<div class="card" data-a="open-credits" style="margin-bottom:10px;cursor:pointer">' +
    '<div class="row between"><div class="bold">' + t('settings.credits') + '</div>' +
    '<div style="color:var(--dim);font-size:20px">›</div></div>' +
    '<div class="small muted" style="margin-top:6px">' + t('settings.credits_sub') + '</div></div>' +
    '<div class="card" style="margin-bottom:10px">' +
    '<div class="row between"><div class="bold">' + t('settings.speech') + '</div>' +
    '<div class="small" style="color:' + (speech ? 'var(--green)' : 'var(--dim)') + '">' +
    (speech ? t('settings.speech_ok') : t('settings.speech_no')) + '</div></div>' +
    '</div>' +
    '<div class="card" style="margin-bottom:10px">' +
    '<div class="row between"><div class="bold">' + t('settings.data') + '</div>' +
    '<button class="btn ghost" style="padding:8px 12px;font-size:12px" data-a="clear">' + t('settings.clear') + '</button></div>' +
    '</div>' +
    '<div class="card" data-a="open-about" style="margin-bottom:10px;cursor:pointer">' +
    '<div class="row between"><div class="bold">' + t('settings.about') + '</div>' +
    '<div style="color:var(--dim);font-size:20px">›</div></div>' +
    '<div class="small muted" style="margin-top:6px">' + t('settings.about_sub') + '</div></div>' +
    '</div>';
}

function viewAbout() {
  var rows = [
    ['🤖', 'var(--gold)', t('about.model')],
    ['🧰', 'var(--blue)', t('about.tool')],
    ['✍️', 'var(--green)', t('about.author_title')]
  ].map(function (r) {
    return '<div class="role-row"><div class="lbl" style="width:26px">' + r[0] + '</div>' +
      '<div class="val" style="color:' + r[1] + ';font-weight:700">' + esc(r[2]) + '</div></div>';
  }).join('');
  return '<div class="screen">' + topbar(t('about.title')) +
    '<div class="card" style="margin-bottom:10px;text-align:center">' +
    '<div style="font-size:36px;line-height:1.2">🐺</div>' +
    '<div class="h2" style="margin-top:6px">' + t('app.title') + '</div>' +
    '<div class="small" style="color:var(--gold);margin-top:4px">' + t('about.version', { ver: VERSION }) + '</div>' +
    '<div class="small muted" style="margin-top:8px;line-height:1.6">' + t('about.tagline') + '</div>' +
    '</div>' +
    '<div class="card" style="margin-bottom:10px">' +
    '<div class="bold" style="margin-bottom:8px">' + t('about.ai_title') + '</div>' +
    '<div class="small muted" style="line-height:1.7">' + t('about.ai_body') + '</div>' +
    '<div style="margin-top:8px">' + rows + '</div>' +
    '</div>' +
    '<div class="card" style="margin-bottom:10px">' +
    '<div class="bold" style="margin-bottom:8px">' + t('about.tech_title') + '</div>' +
    '<div class="small muted" style="line-height:1.7">' + t('about.tech_body') + '</div>' +
    '</div>' +
    '<button class="btn ghost wide" data-a="open-credits">' + t('about.credits') + '</button>' +
    '</div>';
}

function roleGallery() {
  var tiles = Object.keys(ROLES).map(function (key) {
    var r = ROLES[key];
    var info = r[S.lang] || r.zh;
    return '<div class="role-tile" data-a="role-gallery" data-s="' + key + '">' +
      '<div class="rn" style="color:' + r.color + '">' + esc(info.name) + '</div>' +
      '<div class="rc">' + esc(info.camp) + '</div></div>';
  }).join('');
  return '<div class="role-grid">' + tiles + '</div>';
}

function viewTutorial() {
  var items = '';
  for (var i = 1; i <= 5; i++) {
    var body;
    if (i === 3) {
      body = '<div style="white-space:pre-line">' + t('tut.p3_body') + '</div>' +
        '<div class="small" style="color:var(--muted);margin-top:10px;font-weight:700">' + t('role.gallery') + '</div>' +
        '<div class="small dim" style="margin-top:2px">' + t('role.gallery_hint') + '</div>' + roleGallery();
    } else {
      body = esc(t('tut.' + i + '.b'));
    }
    items += '<div class="tut-item' + (i === 1 || i === 3 ? ' open' : '') + '" data-a="tut" data-s="' + i + '">' +
      '<div class="tut-head"><span>' + t('tut.' + i + '.t') + '</span><span class="muted">▾</span></div>' +
      '<div class="tut-body">' + body + '</div></div>';
  }
  return '<div class="screen">' + topbar(t('tut.title')) + items + '</div>';
}

function viewProfile() {
  var m = S.profile.matches || [];
  var wins = m.filter(function (x) { return x.win; }).length;
  var rate = m.length ? (wins / m.length * 100).toFixed(1) : '0.0';
  var hist = m.length ? m.map(function (x, idx) {
    var d = new Date(x.ts || 0);
    var date = (d.getMonth() + 1) + '-' + d.getDate() + ' ' + ('0' + d.getHours()).slice(-2) + ':' + ('0' + d.getMinutes()).slice(-2);
    var role = ROLES[x.role] ? ROLES[x.role][S.lang].name : x.role;
    var hasRp = !!x.replay;
    return '<div class="hist" data-a="history" data-s="' + idx + '" style="cursor:pointer">' +
      '<div class="small dim" style="width:76px">' + date + '</div>' +
      '<div style="flex:1"><div class="small bold">' + esc(role) + '</div>' +
      '<div class="small dim">' + (x.players || 0) + 'P' + (hasRp ? ' · ' + t('profile.replay_hint') : '') + '</div></div>' +
      '<div class="pill" style="color:' + (x.win ? 'var(--green)' : 'var(--accent)') + '">' + (x.win ? t('profile.win') : t('profile.lose')) + '</div>' +
      '<div class="bold" style="color:var(--gold);width:38px;text-align:right">' + Math.round(x.score || 0) + '</div>' +
      '</div>';
  }).join('') : '<div class="dim" style="padding:24px 0;text-align:center">' + t('profile.none') + '</div>';

  return '<div class="screen">' + topbar(t('profile.title')) +
    '<div class="stat-grid" style="margin-bottom:6px">' +
    '<div class="stat"><div class="k">' + t('profile.total') + '</div><div class="v">' + m.length + '</div></div>' +
    '<div class="stat"><div class="k">' + t('profile.wins') + '</div><div class="v" style="color:var(--green)">' + wins + '</div></div>' +
    '<div class="stat"><div class="k">' + t('profile.rate') + '</div><div class="v" style="color:var(--gold);font-size:20px">' + rate + '%</div></div>' +
    '</div>' +
    '<div class="spacer"></div>' +
    '<div class="small muted" style="margin:6px 2px">' + t('profile.history') + '</div>' +
    '<div class="card" style="padding:0;overflow:hidden">' + hist + '</div></div>';
}

function viewPlay() {
  return '<div class="screen">' + topbar(t('mp.title')) +
    '<div class="menu-item" data-a="nav" data-s="join"><div class="accent-line" style="background:var(--blue)"></div>' +
    '<div class="ico">🔑</div><div class="txt"><div class="name">' + t('mp.join') + '</div>' +
    '<div class="sub">' + t('mp.join_sub') + '</div></div><div class="arrow">›</div></div>' +
    '<div class="menu-item" data-a="nav" data-s="create"><div class="accent-line" style="background:var(--accent)"></div>' +
    '<div class="ico">🏠</div><div class="txt"><div class="name">' + t('mp.host') + '</div>' +
    '<div class="sub">' + t('mp.host_only') + '</div></div><div class="arrow">›</div></div>' +
    '<div class="spacer"></div>' +
    '<div class="card"><div class="small muted" style="line-height:1.7">' + t('mp.host_note') + '</div></div></div>';
}

function maxWolves(n) {
  // Wolves must stay a strict minority, otherwise the good side loses at dawn.
  return Math.max(1, Math.floor((n - 1) / 2));
}

function clampNewCfg() {
  var c = S.createCfg;
  c.players = Math.max(4, Math.min(15, c.players));
  c.wolves = Math.max(1, Math.min(maxWolves(c.players), c.wolves));
  c.gods = Math.max(1, Math.min(Math.min(5, c.players - c.wolves), c.gods));
  return c;
}

function cfgRow(label, key, value, action) {
  return '<div class="row between" style="padding:12px 0;border-bottom:1px solid var(--line)">' +
    '<div style="font-size:15px">' + label + '</div>' +
    '<div class="row" style="gap:8px">' +
    '<button class="chip" data-a="' + action + '" data-k="' + key + '" data-d="-1" style="min-width:44px">−</button>' +
    '<div style="width:42px;text-align:center;font-size:19px;font-weight:800">' + value + '</div>' +
    '<button class="chip" data-a="' + action + '" data-k="' + key + '" data-d="1" style="min-width:44px">+</button>' +
    '</div></div>';
}

function viewCreate() {
  var c = clampNewCfg();
  var v = c.players - c.wolves - c.gods;
  return '<div class="screen">' + topbar(t('create.title'), t('create.hint')) +
    '<div class="card" style="padding:6px 16px">' +
    cfgRow(t('create.players'), 'players', c.players, 'new-step') +
    cfgRow(t('create.wolves'), 'wolves', c.wolves, 'new-step') +
    cfgRow(t('create.gods'), 'gods', c.gods, 'new-step') +
    '<div class="small muted" style="padding:8px 0 10px">' +
    t('create.good_line', { good: c.players - c.wolves, gods: c.gods, villagers: v, max: maxWolves(c.players) }) +
    '</div>' +
    '<div class="row between" style="padding:12px 0"><div style="font-size:15px">' + t('create.villagers') + '</div>' +
    '<div style="font-size:19px;font-weight:800;color:var(--gold)">' + v + '</div></div>' +
    '</div>' +
    '<div class="small dim" style="margin:10px 2px">' + t('host.note') + '</div>' +
    '<div style="flex:1"></div>' +
    '<button class="btn primary wide" data-a="create-room"' + (S.hostStarting ? ' disabled' : '') + '>' +
    (S.hostStarting ? t('host.creating') : t('create.start')) + '</button></div>';
}

function viewJoin() {
  return '<div class="screen">' + topbar(t('join.title'), t('mp.join_sub')) +
    '<div class="card">' +
    '<div class="small muted" style="margin-bottom:8px">' + t('lobby.code') + '</div>' +
    '<input id="code" class="input code" autocomplete="off" autocapitalize="characters" spellcheck="false" placeholder="XXXX-XXXX-XXXX">' +
    '<button class="btn primary wide" style="margin-top:12px" data-a="join">' + t('join.btn') + '</button>' +
    '<div class="small dim" style="margin-top:10px;line-height:1.6">' + t('join.ph') + '</div>' +
    '</div></div>';
}

function viewLobby() {
  var room = S.room;
  if (!room) {
    return '<div class="screen">' + topbar(t('lobby.title')) +
      '<div class="center" style="flex:1;color:var(--muted)">' + t('lobby.connecting') + '</div>' +
      '<button class="btn ghost wide" data-a="leave-room">' + t('lobby.leave') + '</button></div>';
  }
  var cfg = room.config || {};
  var players = room.players || [];
  var isHost = !!room.you_are_host;
  var canKick = isHost && room.phase === 'lobby';
  var seats = players.map(function (p) {
    var cls = 'seat' + (p.name ? '' : ' empty') + (p.seat === room.you ? ' me' : '') + (p.host ? ' host' : '');
    var attrs = canKick && p.name && p.seat !== room.you ? ' data-a="kick" data-s="' + p.seat + '"' : '';
    var tag = p.host ? '<div class="nm" style="color:var(--gold);font-size:9px">' + t('room.host') + '</div>'
      : (p.seat === room.you ? '<div class="nm" style="color:var(--accent);font-size:9px">' + t('room.you') + '</div>' : '');
    return '<div class="' + cls + '"' + attrs + ' style="' + (attrs ? 'cursor:pointer' : '') + '">' +
      '<div class="sn">' + p.seat + '</div><div class="nm">' + (p.name ? esc(p.name) : '—') + '</div>' + tag + '</div>';
  }).join('');
  var specs = (room.spectators || []).map(function (b) {
    return '<div class="seat' + (b.name ? '' : ' empty') + '" style="min-height:46px;padding:6px"><div class="sn" style="font-size:12px">' +
      (b.name ? esc(b.name) : b.seat) + '</div></div>';
  }).join('');
  var filled = players.filter(function (p) { return p.name; }).length;
  var total = cfg.players || 0;
  var full = filled >= total;
  var note = full ? (isHost ? '' : t('lobby.waiting')) : t('lobby.need', { n: Math.max(0, total - filled) });

  var footer;
  if (isHost) {
    footer = '<button class="btn primary wide" style="margin-bottom:8px" data-a="start-game"' + (full ? '' : ' disabled') + '>' +
      (full ? t('room.start') : t('lobby.need', { n: Math.max(0, total - filled) })) + '</button>' +
      '<div class="row" style="gap:8px;margin-bottom:8px">' +
      '<button class="btn ghost" style="flex:1" data-a="host-config">' + t('room.settings') + '</button>' +
      '<button class="btn ghost" style="flex:1" data-a="open-chat">' + t('lobby.chat') + '</button></div>' +
      '<button class="btn wide" data-a="leave-room">' + t('lobby.leave') + '</button>';
  } else {
    footer = '<button class="btn ghost wide" style="margin-bottom:8px" data-a="open-chat">' + t('lobby.chat') + '</button>' +
      '<button class="btn wide" data-a="leave-room">' + t('lobby.leave') + '</button>';
  }

  var natState = room.nat_state || 'off';
  var wanCard = room.wan_code ?
    '<div class="card" style="display:flex;align-items:center;gap:10px;margin-bottom:10px">' +
    '<div><div class="small muted">' + t('lobby.wan') + '</div>' +
    '<div class="code-big" style="font-size:20px">' + esc(room.wan_code) + '</div></div>' +
    '<button class="btn ghost" style="margin-left:auto;padding:9px 12px;font-size:12px" data-a="copy-code">' + t('common.copy') + '</button>' +
    '</div>' : '';
  var natNote = '';
  var portNote = '';
  if (room.you_are_host) {
    var natKeys = {
      searching: 'lobby.nat_searching', mapped: 'lobby.nat_mapped', partial: 'lobby.nat_partial',
      failed: 'lobby.nat_failed', off: 'lobby.nat_off'
    };
    var natColors = { mapped: '#3fbf8f', partial: '#f3c46b', failed: '#ff5d5d' };
    natNote = '<div class="small" style="margin:-4px 2px 8px;color:' + (natColors[natState] || 'var(--muted)') + '">' +
      t(natKeys[natState] || 'lobby.nat_off') + '</div>';
    if (room.preferred_port) {
      portNote = room.port_fallback
        ? '<div class="small" style="margin:-4px 2px 8px;color:#f3c46b">' +
          t('lobby.port_fallback', { port: room.preferred_port, used: room.port }) + '</div>'
        : '<div class="small" style="margin:-4px 2px 8px;color:#3fbf8f">' +
          t('lobby.port_fixed', { port: room.preferred_port }) + '</div>';
    }
  }

  var meshNote = '';
  if (room.you_are_host && (S.mesh || S.meshState)) {
    var mState = S.meshState || 'starting';
    var mKeys = { starting: 'mesh.starting', up: 'mesh.up', failed: 'mesh.failed' };
    var mColors = { up: '#3fbf8f', failed: '#ff5d5d', starting: '#f3c46b' };
    meshNote = '<div class="small" style="margin:-4px 2px 8px;color:' + (mColors[mState] || 'var(--muted)') + '">' +
      t(mKeys[mState] || 'mesh.starting') + (S.mesh && S.mesh.node ? ' · ' + esc(S.mesh.node) : '') +
      (mState === 'up' && S.meshPeers ? ' · ' + t('mesh.peers', { n: S.meshPeers }) +
        (S.meshPeersText ? '：' + esc(S.meshPeersText) : '') : '') +
      (mState === 'starting' && !/^U\//i.test(room.code || '') ? '<br>' + t('mesh.starting_hint') : '') + '</div>';
  } else if (S.meshJoinPending) {
    meshNote = '<div class="small" style="margin:-4px 2px 8px;color:#f3c46b">' + t('mesh.joining') + '</div>';
  }

  return '<div class="screen">' + topbar(t('lobby.title'), t('lobby.config', {
    n: total, w: cfg.wolves || 0, g: cfg.gods || 0, v: cfg.villagers || 0
  })) +
    '<div class="card" style="display:flex;align-items:center;gap:10px;margin-bottom:10px">' +
    '<div><div class="small muted">' + t('lobby.code') + '</div>' +
    '<div class="code-big" style="font-size:20px">' + esc(room.code || '') + '</div></div>' +
    '<button class="btn ghost" style="margin-left:auto;padding:9px 12px;font-size:12px" data-a="copy-code">' + t('common.copy') + '</button>' +
    '</div>' + wanCard + ((S.mesh || S.meshState) ? '' : natNote) + portNote + meshNote +
    '<div class="small muted" style="margin:2px 2px 8px">' + t('lobby.players') + '</div>' +
    '<div class="seat-grid">' + seats + '</div>' +
    '<div class="small muted" style="margin:14px 2px 8px">' + t('lobby.specs') + '</div>' +
    '<div class="seat-grid" style="grid-template-columns:repeat(4,1fr)">' + specs + '</div>' +
    (note ? '<div class="muted small" style="margin:14px 2px">' + note + '</div>' : '<div style="height:6px"></div>') +
    '<div style="flex:1"></div>' + footer + '</div>';
}

function phaseLabel(s) {
  var p = s.phase;
  if (p === 'dawn') return t('game.dawn');
  if (p === 'discussion') return t('game.discussion');
  if (p === 'vote') return t('game.vote');
  if (p === 'last_words' || p === 'exile_words') return t('game.last_words');
  if (p === 'hunter') return t('game.hunter');
  if (p === 'end') return t('game.ended');
  return t('game.night');
}

function viewGame() {
  var s = S.snap;
  if (!s) {
    return '<div class="game"><div class="center" style="flex:1;color:var(--muted)">' + t('game.waiting') + '</div></div>';
  }
  var me = s.me || {};
  var night = ['guard', 'wolf', 'witch', 'seer', 'night'].indexOf(s.phase) >= 0;
  var roundTxt = night ? t('game.round_night', { n: s.round }) : t('game.round_day', { n: s.round });
  var cards = (s.players || []).map(function (p) {
    var cls = 'pc';
    if (!p.alive) cls += ' dead';
    if (p.seat === s.seat) cls += ' me';
    if (p.seat === s.speaker) cls += ' speak';
    var sub = '';
    if (p.role) sub = ROLES[p.role] ? ROLES[p.role][S.lang].name : p.role;
    else if (!p.alive) sub = t('game.out');
    else if (p.voted) sub = t('game.voted');
    else if (!p.connected) sub = 'offline';
    var votes = p.votes ? '<div class="votes">' + p.votes + '</div>' : '';
    var voted = p.voted && p.alive && !p.votes ? '<div class="voted">✓</div>' : '';
    return '<div class="' + cls + '">' + votes + voted +
      '<div class="sn">' + p.seat + '</div>' +
      '<div class="nm">' + esc(p.name || '') + '</div>' +
      (sub ? '<div class="sub">' + esc(sub) + '</div>' : '') + '</div>';
  }).join('');

  var status = '';
  if (s.spectator) status = t('game.spectator');
  else if (me.role && !me.alive) status = t('game.eliminated');

  return '<div class="game">' +
    '<div class="game-head">' +
    '<div><div class="phase">' + phaseLabel(s) + '</div><div class="small muted">' + roundTxt + '</div></div>' +
    '<div class="timer" id="timer">' + Math.ceil(S.timer) + 's</div>' +
    '<div style="margin-left:auto;display:flex;gap:8px">' +
    '<button class="backbtn" data-a="open-chat" style="font-size:16px">💬</button>' +
    '<button class="backbtn" data-a="leave-game" style="font-size:14px">✕</button>' +
    '</div></div>' +
    (status ? '<div class="banner" style="margin:8px 12px 0">' + status + '</div>' : '') +
    '<div class="board">' + cards + '</div>' +
    actionBar(s) +
    (me.role ? '<button class="fab" data-a="role">' +
      '<div class="k">' + t('game.role_card') + '</div><div class="v" style="color:' + (ROLES[me.role] ? ROLES[me.role].color : 'var(--accent)') + '">' +
      esc(roleName(me.role)) + '</div></button>' : '') +
    '</div>';
}

function targetChips(a) {
  return (a.targets || []).map(function (seat) {
    return '<button class="chip' + (S.picked === seat ? ' picked' : '') + '" data-a="pick" data-s="' + seat + '">' +
      t('game.seat', { n: seat }) + '</button>';
  }).join('');
}

function actionBar(s) {
  var me = s.me || {};
  if (s.over) return '<div class="actionbar"><div class="muted">' + t('game.ended') + '</div></div>';
  var a = s.action;
  if (!a) {
    if (me.alive && s.phase === 'discussion' && s.speaker === s.seat) {
      return '<div class="actionbar"><div class="bold" style="color:var(--gold);margin-bottom:8px">' + t('game.your_speech') + '</div>' +
        '<button class="btn primary wide" data-a="end-speak">' + t('game.end_speak') + '</button></div>';
    }
    var text = t('game.waiting');
    if (s.phase === 'discussion' && s.speaker) text = t('game.speaking', { n: s.speaker });
    if (s.phase === 'vote' && me.alive) text = t('game.vote_wait');
    return '<div class="actionbar"><div class="muted small">' + text + '</div></div>';
  }
  var sig = a.kind + ':' + (s.round || 0) + ':' + ((a.targets || []).length);
  if (sig !== S.actionSig) {
    S.actionSig = sig;
    S.picked = null;
    S.cupidPick = [];
    S.dayOff = '';
  }
  if (a.kind === 'witch') return witchBar(a);
  if (a.kind === 'gravekeeper') return graveBar(a);
  if (a.kind === 'cupid') return cupidBar(a);
  if (a.kind === 'knight' || a.kind === 'wwk') return dayPowerBar(s, a);
  var title = a.kind === 'vote' ? t('game.vote') : t('game.select');
  return '<div class="actionbar">' +
    '<div class="row between"><div class="bold" style="font-size:15px">' + title + '</div></div>' +
    '<div class="targets">' + targetChips(a) + '</div>' +
    '<div class="row">' +
    '<button class="btn primary" style="flex:1" data-a="confirm" ' + (S.picked ? '' : 'disabled') + '>' + t('game.confirm') + '</button>' +
    '<button class="btn ghost" style="flex:0 0 96px" data-a="skip">' + (a.kind === 'vote' ? t('game.abstain') : t('game.skip')) + '</button>' +
    '</div></div>';
}

function dayPowerBar(s, a) {
  var offKey = a.kind + ':' + (s.round || 0);
  if (S.dayOff === offKey) {
    return '<div class="actionbar"><div class="muted small">' + t('game.waiting') + '</div></div>';
  }
  var title = t(a.kind === 'knight' ? 'game.knight' : 'game.wwk');
  var hint = t(a.kind === 'knight' ? 'game.knight_hint' : 'game.wwk_hint');
  return '<div class="actionbar">' +
    '<div class="bold" style="font-size:15px;color:var(--gold)">' + title + '</div>' +
    '<div class="small muted" style="margin-top:4px">' + hint + '</div>' +
    '<div class="targets">' + targetChips(a) + '</div>' +
    '<div class="row">' +
    '<button class="btn primary" style="flex:1" data-a="confirm" ' + (S.picked ? '' : 'disabled') + '>' + t('game.confirm') + '</button>' +
    '<button class="btn ghost" style="flex:0 0 96px" data-a="day-dismiss">' + t('common.cancel') + '</button>' +
    '</div></div>';
}

function cupidChips(a) {
  var picked = S.cupidPick || [];
  return (a.targets || []).map(function (seat) {
    return '<button class="chip' + (picked.indexOf(seat) >= 0 ? ' picked' : '') + '" data-a="pick" data-s="' + seat + '">' +
      t('game.seat', { n: seat }) + '</button>';
  }).join('');
}

function cupidBar(a) {
  var targets = a.targets || [];
  S.cupidPick = (S.cupidPick || []).filter(function (seat) { return targets.indexOf(seat) >= 0; });
  var n = S.cupidPick.length;
  return '<div class="actionbar">' +
    '<div class="row between"><div class="bold" style="font-size:15px;color:var(--gold)">' + t('game.cupid') + '</div>' +
    '<div class="small muted">' + t('game.cupid_need', { n: n }) + '</div></div>' +
    '<div class="small muted" style="margin-top:4px">' + t('game.cupid_hint') + '</div>' +
    '<div class="targets">' + cupidChips(a) + '</div>' +
    '<button class="btn primary wide" data-a="confirm" ' + (n === 2 ? '' : 'disabled') + '>' + t('game.confirm') + '</button>' +
    '</div>';
}

function graveBar(a) {
  var info = a.info || null;
  var text = info === null ? t('role.grave_none')
    : (info.wolf ? t('role.grave_wolf') : t('role.grave_good'));
  var seat = info && info.seat ? t('game.seat', { n: info.seat }) : '';
  return '<div class="actionbar">' +
    '<div class="bold" style="font-size:15px;color:var(--gold)">' + t('game.gravekeeper') + '</div>' +
    '<div class="small" style="margin-top:8px;line-height:1.5">' +
    (seat ? '<span style="color:var(--muted)">' + seat + ' · </span>' : '') + esc(text) + '</div>' +
    '<button class="btn primary wide" style="margin-top:10px" data-a="grave-seen">' + t('game.grave_seen') + '</button>' +
    '</div>';
}

function witchBar(a) {
  var victim = a.victim;
  var info = victim ? t('game.witch_info', { n: victim }) : t('game.witch_none');
  var buttons = '';
  if (a.can_heal) buttons += '<button class="btn green" style="flex:1" data-a="witch-heal">' + t('game.witch_heal') + '</button>';
  if (a.poison_left > 0) buttons += '<button class="btn" style="flex:1;background:var(--purple);color:#fff" data-a="witch-poison">' + t('game.witch_poison') + '</button>';
  buttons += '<button class="btn ghost" style="flex:0 0 84px" data-a="witch-skip">' + t('game.skip') + '</button>';
  return '<div class="actionbar">' +
    '<div class="bold" style="color:var(--gold);margin-bottom:8px">' + info + '</div>' +
    '<div class="row">' + buttons + '</div></div>';
}

function viewResult() {
  var r = S.results;
  if (!r) return '<div class="screen center">' + t('result.title') + '</div>';
  var good = r.winner === 'good';
  var lovers = r.winner === 'lovers';
  var title = lovers ? t('game.win_lovers') : (good ? t('result.good') : t('result.wolf'));
  var titleColor = good ? 'var(--green)' : (lovers ? 'var(--purple)' : 'var(--accent)');
  var rows = (r.rows || []).map(function (row) {
    var isMvp = r.mvp === row.seat;
    return '<div class="result-row' + (isMvp ? ' mvp' : '') + '">' +
      '<div style="width:26px;text-align:center" class="small muted">' + row.seat + '</div>' +
      '<div class="result-main"><div class="result-name">' + esc(row.name) +
      (isMvp ? '  <span style="color:var(--gold);font-size:11px">★ ' + t('result.mvp') + '</span>' : '') + '</div>' +
      '<div class="result-dims">' + esc(roleName(row.role)) + ' · ' +
      (row.win ? '<span style="color:var(--green)">' + t('result.win') + '</span>' : '<span style="color:var(--accent)">' + t('result.lose') + '</span>') +
      ' · ' + Math.round(row.dims.win) + '/' + Math.round(row.dims.skill) + '/' + Math.round(row.dims.vote) + '/' + Math.round(row.dims.survive) + '/' + Math.round(row.dims.join) +
      '</div></div>' +
      '<div class="result-score">' + Math.round(row.score) + '</div></div>';
  }).join('');
  return '<div class="screen">' +
    '<div style="padding:14px 2px 6px"><div class="small muted">' + t('result.title') + '</div>' +
    '<div class="h1" style="color:' + titleColor + '">' + title + '</div></div>' +
    '<div class="card" style="padding:0;overflow:hidden;flex:1;min-height:0;overflow-y:auto">' + rows + '</div>' +
    '<div class="row" style="margin-top:12px">' +
    '<button class="btn ghost" style="flex:1" data-a="result-stay">' + t('result.stay') + '</button>' +
    ((r.replay) ? '<button class="btn" style="flex:1;background:var(--blue);color:#fff" data-a="open-replay">' + t('result.replay') + '</button>' : '') +
    '<button class="btn primary" style="flex:1" data-a="result-menu">' + t('result.menu') + '</button>' +
    '</div></div>';
}

/* ------------------------------------------------------------------- chat */
function chatLine(m) {
  if (m.__sys) {
    return '<div class="chat-line sys">· ' + esc(m.text) + '</div>';
  }
  var cls = 'chat-line' + (m.channel === 'dead' ? ' dead' : '');
  return '<div class="' + cls + '"><span class="who">' + esc(m.name || '') + ':</span>' + esc(m.text || '') + '</div>';
}

function addChat(m) {
  try { if (BR.logUi && !m.__sys) BR.logUi('CHAT', 'recv: ' + (m.name || '') + ': ' + (m.text || '')); } catch (e) { /* ignore */ }
  S.chats.push(m);
  if (S.chats.length > 200) S.chats.shift();
  var list = $('#chatList');
  if (list) {
    list.insertAdjacentHTML('beforeend', chatLine(m));
    list.scrollTop = list.scrollHeight;
  }
}

function addSystem(text) {
  addChat({ __sys: true, text: text });
}

function logText(entry) {
  var a = entry.a ? JSON.parse(JSON.stringify(entry.a)) : {};
  if (Array.isArray(a.seats)) a.seats = seatsText(a.seats);
  return t(entry.k, a);
}

function syncGameLog(s) {
  var log = s.log || [];
  for (var i = 0; i < log.length; i++) {
    var e = log[i];
    var key = (e.ts || 0) + '|' + e.k;
    if (!S._seenLog) S._seenLog = {};
    if (S._seenLog[key]) continue;
    S._seenLog[key] = 1;
    addSystem(logText(e));
  }
}

/* ------------------------------------------------------------------ sheet */
function openSheet(kind, role) {
  S.sheet = kind;
  S.sheetRole = (kind === 'role' && role) ? role : '';
  renderSheet();
}

function closeSheet() {
  if (S.voiceTalking) {
    S.voiceTalking = false;
    try { if (BR.voiceTalk) BR.voiceTalk(false); } catch (e) { /* ignore */ }
  }
  S.sheet = '';
  S.sheetRole = '';
  renderSheet();
}

function renderSheet() {
  var sheet = $('#sheet');
  var mask = $('#sheetMask');
  if (!sheet || !mask) return;
  if (!S.sheet) {
    sheet.classList.remove('open');
    mask.classList.remove('open');
    sheet.innerHTML = '';
    return;
  }
  var html = '';
  if (S.sheet === 'chat') {
    var title = S.screen === 'game'
      ? ((S.snap && S.snap.god_view) ? t('game.dead_chat') : t('game.chat'))
      : t('lobby.chat');
    var talkStyle = S.voiceTalking ? ';background:var(--accent);border-color:var(--accent)' : '';
    html = '<div class="sheet-head"><div class="h2">' + title + '</div>' +
      '<div class="row" style="gap:8px">' +
      '<button class="backbtn" data-a="talk-toggle" style="font-size:16px' + talkStyle + '">' +
      (S.voiceTalking ? '🔴' : '🎙') + '</button>' +
      '<button class="backbtn" data-a="close-sheet">✕</button></div></div>' +
      '<div class="sheet-body" style="flex:1;display:flex;flex-direction:column;min-height:0">' +
      '<div class="chat-list" id="chatList">' + S.chats.map(chatLine).join('') + '</div>' +
      '<div class="chat-input">' +
      '<input id="chatText" class="input" style="padding:11px" placeholder="' + t('game.chat') + '…">' +
      '<button class="btn primary" data-a="send-chat">' + t('game.send') + '</button>' +
      '<button class="btn green" data-a="speak" id="micBtn">🎤</button>' +
      '</div></div>';
  } else if (S.sheet === 'role') {
    var me = (S.snap && S.snap.me) || {};
    var live = !S.sheetRole;
    var role = S.sheetRole || me.role || 'villager';
    var info = ROLES[role] ? ROLES[role][S.lang] : { name: role, camp: '', intro: '', how: '', tips: '' };
    var extra = '';
    if (live && S.snap && S.snap.teammates && S.snap.teammates.length) {
      extra += '<div class="role-row"><div class="lbl">' + t('game.role.team') + '</div><div class="val">' + seatsText(S.snap.teammates) + '</div></div>';
    }
    if (live && S.snap && S.snap.checks && S.snap.checks.length) {
      extra += '<div class="role-row"><div class="lbl">' + t('game.role.checks') + '</div><div class="val">' +
        S.snap.checks.map(function (c) {
          return t(c.result === 'wolf' ? 'game.seer_wolf' : 'game.seer_good', { n: c.seat });
        }).join('；') + '</div></div>';
    }
    if (live && me.lovers && me.lovers.length) {
      extra += '<div class="role-row"><div class="lbl">' + t('role.lovers') + '</div><div class="val" style="color:var(--purple);font-weight:700">' +
        seatsText(me.lovers) + '</div></div>';
    }
    if (live && S.snap && S.snap.grave !== undefined) {
      var graveText = S.snap.grave === null ? t('role.grave_none')
        : (S.snap.grave ? t('role.grave_wolf') : t('role.grave_good'));
      extra += '<div class="role-row"><div class="lbl">' + t('game.gravekeeper') + '</div><div class="val" style="color:var(--gold)">' +
        esc(graveText) + '</div></div>';
    }
    if (live && me.role === 'knight' && me.duel_used) {
      extra += '<div class="small" style="color:var(--muted);margin-top:8px">' + t('role.duel_used') + '</div>';
    }
    if (live && me.role === 'white_wolf_king' && me.bomb_used) {
      extra += '<div class="small" style="color:var(--muted);margin-top:8px">' + t('role.bomb_used') + '</div>';
    }
    html = '<div class="sheet-head"><div class="h2" style="color:' + (ROLES[role] ? ROLES[role].color : 'var(--text)') + '">' +
      esc(info.name) + '</div><button class="backbtn" data-a="close-sheet">✕</button></div>' +
      '<div class="sheet-body"><div class="small" style="color:var(--muted);margin-bottom:8px">' + esc(info.camp) + '</div>' +
      '<div class="role-row"><div class="lbl">' + t('game.role.intro') + '</div><div class="val">' + esc(info.intro) + '</div></div>' +
      '<div class="role-row"><div class="lbl">' + t('game.role.how') + '</div><div class="val">' + esc(info.how) + '</div></div>' +
      '<div class="role-row"><div class="lbl">' + t('game.role.tips') + '</div><div class="val">' + esc(info.tips) + '</div></div>' +
      extra + '</div>';
  } else if (S.sheet === 'hostcfg') {
    var d = S.cfgDraft || {};
    var dv = (d.players || 0) - (d.wolves || 0) - (d.gods || 0);
    html = '<div class="sheet-head"><div class="h2">' + t('room.settings') + '</div>' +
      '<button class="backbtn" data-a="close-sheet">✕</button></div>' +
      '<div class="sheet-body">' +
      cfgRow(t('create.players'), 'players', d.players || 0, 'cfg-step') +
      cfgRow(t('create.wolves'), 'wolves', d.wolves || 0, 'cfg-step') +
      cfgRow(t('create.gods'), 'gods', d.gods || 0, 'cfg-step') +
      '<div class="row between" style="padding:12px 0"><div>' + t('create.villagers') + '</div>' +
      '<div style="font-size:19px;font-weight:800;color:var(--gold)">' + dv + '</div></div>' +
      '<button class="btn primary wide" style="margin-top:10px" data-a="cfg-save">' + t('common.confirm') + '</button>' +
      '</div>';
  }
  sheet.innerHTML = html;
  sheet.classList.add('open');
  mask.classList.add('open');
  if (S.sheet === 'chat') {
    var list = $('#chatList');
    if (list) list.scrollTop = list.scrollHeight;
  }
}

/* -------------------------------------------------------------------- net */
function send(obj) {
  try { if (BR.send) BR.send(JSON.stringify(obj)); } catch (e) { /* ignore */ }
}

function connectRoom(host, port, spectator) {
  S.link.host = host;
  S.link.port = port;
  S.leaving = false;
  var hello = { op: 'hello', name: S.profile.nick, token: S.token || null, spectator: !!spectator, key: S.roomKey || '' };
  try { BR.connect(host, port, JSON.stringify(hello)); } catch (e) { toast(t('err.net', { err: e.message })); }
}

function stopHosting() {
  if (!S.isHost && !S.hostInfo) return;
  try { if (BR.stopHost) BR.stopHost(); } catch (e) { /* ignore */ }
  try { if (BR.stopMesh) BR.stopMesh(); } catch (e) { /* ignore */ }
  S.isHost = false;
  S.hostInfo = null;
  S.mesh = null;
  S.meshState = '';
  S.meshError = '';
}

function cleanupNet() {
  S.leaving = true;
  try { BR.disconnect && BR.disconnect(); } catch (e) { /* ignore */ }
  try { if (BR.voiceStop) BR.voiceStop(); } catch (e) { /* ignore */ }
  try { if (BR.stopMesh) BR.stopMesh(); } catch (e) { /* ignore */ }
  stopHosting();
  S.meshJoinPending = false;
  S.viaMesh = false;
  S.roomKey = '';
  S.voiceReady = false;
  S.voiceTalking = false;
  S.voicePending = false;
  S.voiceInfo = null;
  S.token = null;
  S.room = null;
  S.snap = null;
  S.results = null;
  S.chats = [];
  S._seenLog = {};
  S.seat = null;
  S.spectator = false;
  S.host = false;
  S.link.attempts = 0;
  S.joining = false;
  if (S.joinTimer) { clearTimeout(S.joinTimer); S.joinTimer = null; }
  closeSheet();
}

function handle(m) {
  switch (m.op) {
    case 'welcome':
      S.token = m.token;
      S.seat = m.seat;
      S.spectator = !!m.spectator;
      S.host = !!m.host;
      S.link.attempts = 0;
      S.joining = false;
      if (S.joinTimer) { clearTimeout(S.joinTimer); S.joinTimer = null; }
      if (m.name && m.name !== S.profile.nick) {
        S.profile.nick = m.name;
        saveProfile();
      }
      if (m.voice_port && m.token && S.link.host) {
        var vHost = S.viaMesh && S.relayVoicePort ? '127.0.0.1' : S.link.host;
        var vPort = S.viaMesh && S.relayVoicePort ? S.relayVoicePort : m.voice_port;
        S.voiceInfo = { host: vHost, port: vPort, token: m.token };
      } else {
        S.voiceInfo = null;
      }
      break;
    case 'room':
      S.room = m;
      if (S.screen === 'lobby') render();
      break;
    case 'state':
      S.snap = m.snap;
      S.timer = Number(m.snap.remaining) || 0;
      if (S.screen !== 'game') {
        S._seenLog = {};
        syncGameLog(m.snap);
        go('game');
      } else {
        syncGameLog(m.snap);
        pruneChat();
        render();
      }
      break;
    case 'chat':
      addChat(m);
      break;
    case 'chat_history':
      S.chats = (m.items || []).slice();
      if (S.sheet === 'chat') renderSheet();
      break;
    case 'game_started':
      S.chats = [];
      S._seenLog = {};
      S.snap = null;
      S.results = null;
      go('game');
      break;
    case 'ended':
      S.results = m.results;
      recordResult(m.results);
      go('result');
      break;
    case 'back_to_room':
      go('lobby');
      break;
    case 'error':
      toast(t(m.key || 'err.generic'));
      if (m.key === 'err.full') {
        cleanupNet();
        go('join');
      }
      break;
    case 'kicked':
      toast(t('err.kicked'));
      cleanupNet();
      go('menu');
      break;
    case 'left':
    case 'closed':
      toast(t('err.closed'));
      cleanupNet();
      go('menu');
      break;
  }
}

function pruneChat() {
  if (!S.chats.length) return;
  S.chats = S.chats.slice(-200);
}

function recordResult(res) {
  if (!res || !S.seat || res.__recorded) return;
  res.__recorded = true;
  var row = (res.rows || []).filter(function (r) { return r.seat === S.seat; })[0];
  if (!row) return;
  var rec = {
    ts: Date.now(),
    role: row.role,
    win: !!row.win,
    score: row.score,
    players: (res.rows || []).length
  };
  if (res.replay) rec.replay = res.replay;
  S.profile.matches.unshift(rec);
  if (S.profile.matches.length > 200) S.profile.matches.length = 200;
  for (var i = 15; i < S.profile.matches.length; i++) {
    if (S.profile.matches[i].replay) delete S.profile.matches[i].replay;
  }
  saveProfile();
}

/* ---------------------------------------------------------------- replay */
function rpStop() {
  S.rpPlaying = false;
  if (S.rpTimer) {
    clearTimeout(S.rpTimer);
    S.rpTimer = null;
  }
}

function rpOpen(replay, from) {
  if (!replay || !(replay.events || []).length) {
    toast(t('profile.no_replay'));
    return;
  }
  S.replay = replay;
  S.rpEvents = [{ kind: 'start', round: 0 }].concat(replay.events || []);
  S.rpIndex = 0;
  S.rpFrom = from || 'profile';
  S.rpPlaying = false;
  go('replay');
}

function rpPlayersMap() {
  var map = {};
  ((S.replay && S.replay.players) || []).forEach(function (p) { map[p.seat] = p; });
  return map;
}

function rpName(seat) {
  var p = rpPlayersMap()[seat];
  if (!p) return t('game.seat', { n: seat });
  return S.lang === 'zh' ? p.name + '（' + seat + ' 号）' : p.name + ' (seat ' + seat + ')';
}

function rpDetail(votes) {
  var items = [];
  Object.keys(votes || {}).forEach(function (k) { items.push(k + '→' + votes[k]); });
  if (items.length > 8) { items = items.slice(0, 8); items.push('…'); }
  return items.join(S.lang === 'zh' ? '、' : ', ');
}

function winnerLabel(w) {
  if (w === 'wolf') return t('replay.winner_wolf');
  if (w === 'lovers') return t('replay.winner_lovers');
  return t('replay.winner_good');
}

function rpEventText(ev) {
  var k = ev.kind;
  if (k === 'start') return t('replay.start', { n: Object.keys(rpPlayersMap()).length });
  if (k === 'night') return t('replay.night', { n: ev.n || ev.round || 0 });
  if (k === 'dawn') return t('replay.dawn', { n: ev.round || 0 });
  if (k === 'guard') return t('replay.guard', { name: rpName(ev.seat), target: rpName(ev.target) });
  if (k === 'wolf') {
    var base = t('replay.wolf', { target: rpName(ev.target) });
    var d = rpDetail(ev.votes);
    return base + (d ? '  ·  ' + t('replay.wolf_votes', { detail: d }) : '');
  }
  if (k === 'knight') {
    return t(ev.hit ? 'replay.knight_hit' : 'replay.knight_miss', { name: rpName(ev.seat), target: rpName(ev.target) });
  }
  if (k === 'wwk') return t('replay.wwk', { name: rpName(ev.seat), target: rpName(ev.target) });
  if (k === 'cupid') {
    var lovers = ev.lovers || [];
    if (lovers.length === 2) return t('replay.cupid', { a: rpName(lovers[0]), b: rpName(lovers[1]) });
    return k;
  }
  if (k === 'grave') {
    var info = ev.info;
    var infoText = (info === null || info === undefined) ? '—'
      : t(info ? 'replay.grave_wolf' : 'replay.grave_good');
    return t('replay.grave', { info: infoText });
  }
  if (k === 'grief') return t('replay.grief', { a: rpName(ev.a), b: rpName(ev.b) });
  if (k === 'witch_save') return t('replay.witch_save', { target: rpName(ev.target) });
  if (k === 'witch_poison') return t('replay.witch_poison', { target: rpName(ev.target) });
  if (k === 'witch_pass') return t('replay.witch_pass');
  if (k === 'peace') return t('replay.peace');
  if (k === 'seer') {
    return t('replay.seer', {
      name: rpName(ev.seat), target: rpName(ev.target),
      result: t(ev.result === 'wolf' ? 'replay.result_wolf' : 'replay.result_good')
    });
  }
  if (k === 'deaths') {
    var seats = (ev.seats || []).map(rpName);
    return t('replay.deaths', { seats: seats.join(S.lang === 'zh' ? '、' : ', ') });
  }
  if (k === 'speech') return t('replay.speech', { name: rpName(ev.seat) });
  if (k === 'chat') return t('replay.chat', { name: ev.name || rpName(ev.seat), text: ev.text || '' });
  if (k === 'vote') {
    if (ev.result === 'tie') return t('replay.vote_tie');
    return t('replay.vote', { detail: rpDetail(ev.votes) }) + '  →  ' + t('replay.exile_target', { name: rpName(ev.target) });
  }
  if (k === 'exile') return t('replay.exile', { name: rpName(ev.seat) });
  if (k === 'idiot') return t('replay.idiot', { name: rpName(ev.seat) });
  if (k === 'hunter') return t('replay.hunter', { name: rpName(ev.seat), target: rpName(ev.target) });
  if (k === 'hunter_pass') return t('replay.hunter_pass', { name: rpName(ev.seat) });
  if (k === 'end') {
    return t('replay.end', { winner: winnerLabel(ev.winner) });
  }
  return k;
}

function rpAlive(index) {
  var alive = {};
  Object.keys(rpPlayersMap()).forEach(function (s) { alive[s] = true; });
  S.rpEvents.slice(0, index + 1).forEach(function (ev) {
    if (ev.kind === 'deaths') {
      (ev.seats || []).forEach(function (s) { alive[String(s)] = false; });
    } else if (ev.kind === 'exile') {
      alive[String(ev.seat)] = false;
    } else if (ev.kind === 'hunter' && ev.target != null) {
      alive[String(ev.target)] = false;
    } else if (ev.kind === 'knight') {
      var knightDead = ev.hit ? ev.target : ev.seat;
      if (knightDead != null) alive[String(knightDead)] = false;
    } else if (ev.kind === 'wwk') {
      if (ev.seat != null) alive[String(ev.seat)] = false;
      if (ev.target != null) alive[String(ev.target)] = false;
    } else if (ev.kind === 'grief' && ev.b != null) {
      alive[String(ev.b)] = false;
    }
  });
  return alive;
}

function rpGo(index) {
  var n = S.rpEvents.length;
  S.rpIndex = Math.max(0, Math.min(n - 1, index));
  render();
}

function rpTick() {
  if (!S.rpPlaying) return;
  if (S.rpIndex >= S.rpEvents.length - 1) { rpStop(); render(); return; }
  rpGo(S.rpIndex + 1);
  if (S.rpPlaying) S.rpTimer = setTimeout(rpTick, 1100);
}

function viewReplay() {
  var rep = S.replay || {};
  var players = (rep.players || []).slice().sort(function (a, b) { return a.seat - b.seat; });
  var alive = rpAlive(S.rpIndex);
  var ev = S.rpEvents[S.rpIndex] || {};
  var cfg = rep.config || {};
  var winnerColor = rep.winner === 'wolf' ? 'var(--accent)' : (rep.winner === 'lovers' ? 'var(--purple)' : 'var(--green)');
  var cards = players.map(function (p) {
    var dead = !alive[String(p.seat)];
    var role = ROLES[p.role] ? ROLES[p.role][S.lang] : { name: p.role };
    var color = ROLES[p.role] ? ROLES[p.role].color : 'var(--muted)';
    return '<div class="rp-card' + (dead ? ' dead' : '') + '">' +
      '<div class="rp-seat">' + p.seat + '</div>' +
      '<div class="rp-name">' + esc(p.name) + '</div>' +
      '<div class="rp-role" style="color:' + color + '">' + esc(role.name) + '</div>' +
      (dead ? '<div class="rp-dead">' + t('replay.dead') + '</div>' : '') +
      '</div>';
  }).join('');
  var rows = S.rpEvents.map(function (e, i) {
    var text = rpEventText(e);
    return '<div class="rp-row' + (i === S.rpIndex ? ' on' : '') + '" data-a="rp-jump" data-s="' + i + '">' +
      esc(text) + '</div>';
  }).join('');
  return '<div class="screen replay-screen" style="padding-bottom:calc(8px + env(safe-area-inset-bottom))">' +
    '<div class="topbar"><button class="backbtn" data-a="back">‹</button>' +
    '<div style="flex:1;min-width:0"><div class="title">' + t('replay.title') + '</div>' +
    '<div class="small muted">' + t('replay.meta', {
      n: cfg.players || players.length, w: cfg.wolves || 0, g: cfg.gods || 0, r: rep.rounds || 0
    }) + '</div></div>' +
    '<div class="small bold" style="color:' + winnerColor + '">' +
    winnerLabel(rep.winner) + '</div></div>' +
    '<div class="rp-grid">' + cards + '</div>' +
    '<div class="rp-detail">' + esc(rpEventText(ev)) + '</div>' +
    '<div class="rp-ctrl">' +
    '<button class="btn ghost" data-a="rp-prev"' + (S.rpIndex <= 0 ? ' disabled' : '') + '>‹</button>' +
    '<button class="btn primary" data-a="rp-play" style="flex:1">' +
    t(S.rpPlaying ? 'replay.pause' : 'replay.play') + '</button>' +
    '<button class="btn ghost" data-a="rp-next"' + (S.rpIndex >= S.rpEvents.length - 1 ? ' disabled' : '') + '>›</button>' +
    '<div class="small muted" style="width:64px;text-align:center">' + (S.rpIndex + 1) + ' / ' + S.rpEvents.length + '</div>' +
    '</div>' +
    '<div class="rp-list">' + rows + '</div>' +
    '</div>';
}

/* ----------------------------------------------------------------- actions */
function saveNickFrom(inputSel) {
  var el = $(inputSel);
  var v = (el && el.value ? el.value : '').trim();
  if (v.length < 1 || v.length > 12) { toast(t('settings.err')); return; }
  S.profile.nick = v;
  saveProfile();
  if (S.screen === 'nickname') { go('menu'); return; }
  toast(t('settings.saved'));
  if ($('#saveTip')) $('#saveTip').textContent = t('settings.saved');
}

function askConfirm(message, onYes) {
  var wrap = document.createElement('div');
  wrap.className = 'modal';
  wrap.innerHTML = '<div class="modal-box"><div class="modal-msg">' + esc(message) + '</div>' +
    '<div class="row" style="gap:10px;margin-top:16px">' +
    '<button class="btn ghost" data-c="no" style="flex:1">' + t('common.cancel') + '</button>' +
    '<button class="btn primary" data-c="yes" style="flex:1">' + t('common.confirm') + '</button>' +
    '</div></div>';
  wrap.addEventListener('click', function (e) {
    var btn = e.target.closest('[data-c]');
    if (!btn) return;
    var yes = btn.getAttribute('data-c') === 'yes';
    if (wrap.parentNode) wrap.parentNode.removeChild(wrap);
    if (yes && onYes) onYes();
  });
  document.body.appendChild(wrap);
}

function confirmLeaveRoom() {
  askConfirm(t('game.leave_room_ask'), leaveRoom);
}
function confirmLeaveGame() {
  askConfirm(t('game.leave_ask'), leaveRoom);
}
function leaveRoom() {
  try { send({ op: 'leave' }); } catch (e) { /* ignore */ }
  cleanupNet();
  go('menu');
}

function doJoin() {
  var el = $('#code');
  var raw = el ? String(el.value || '').trim() : '';
  if (/^U\//i.test(raw)) { joinMesh(raw); return; }
  var addr = decodeCode(raw);
  if (!addr) { toast(t('join.invalid')); return; }
  S.link.host = addr.host;
  S.link.port = addr.port;
  S.link.attempts = 0;
  S.token = null;
  S.room = null;
  S.snap = null;
  S.chats = [];
  S._seenLog = {};
  S.joining = true;
  go('lobby');
  connectRoom(addr.host, addr.port, false);
  if (S.joinTimer) clearTimeout(S.joinTimer);
  S.joinTimer = setTimeout(function () {
    if (S.joining) {
      S.joining = false;
      toast(t('join.timeout'));
      cleanupNet();
      go('join');
    }
  }, 9000);
}

function joinMesh(raw) {
  S.link.host = '127.0.0.1';
  S.link.port = 0;
  S.link.attempts = 0;
  S.token = null;
  S.room = null;
  S.snap = null;
  S.chats = [];
  S._seenLog = {};
  S.joining = true;
  S.meshJoinPending = true;
  go('lobby');
  try {
    if (!BR.joinMesh) throw new Error('mesh unavailable');
    BR.joinMesh(raw, currentNodeUri());
  } catch (e) {
    S.joining = false;
    S.meshJoinPending = false;
    toast(t('mesh.join_fail', { err: e.message || '' }));
    go('join');
    return;
  }
  if (S.joinTimer) clearTimeout(S.joinTimer);
  S.joinTimer = setTimeout(function () {
    if (S.joining) {
      S.joining = false;
      S.meshJoinPending = false;
      toast(t('join.timeout'));
      cleanupNet();
      go('join');
    }
  }, 36000);
}

function createRoom() {
  if (S.hostStarting) return;
  var c = clampNewCfg();
  S.hostStarting = true;
  S.mesh = null;
  S.meshState = '';
  S.meshError = '';
  render();
  var node = currentNodeUri();
  var useMesh = S.profile.meshEnabled !== false && !!node && meshReady();
  try {
    if (useMesh && BR.startHostMesh) {
      BR.startHostMesh(c.players, c.wolves, c.gods, node, S.profile.portMapping !== false, S.profile.fixedPort || 0);
    } else if (!BR.startHost) {
      throw new Error('hosting unavailable');
    } else if (BR.startHostOpts) {
      BR.startHostOpts(c.players, c.wolves, c.gods, S.profile.portMapping !== false, S.profile.fixedPort || 0);
    } else if (BR.startHostNat) {
      BR.startHostNat(c.players, c.wolves, c.gods, S.profile.portMapping !== false);
    } else {
      BR.startHost(c.players, c.wolves, c.gods);
    }
  } catch (e) {
    S.hostStarting = false;
    toast(t('host.fail', { err: e.message || '' }));
    render();
  }
}

function onHostResult(payload) {
  S.hostStarting = false;
  var r = null;
  try { r = JSON.parse(payload); } catch (e) { r = { ok: false, error: 'parse' }; }
  if (!r || !r.ok) {
    toast(t('host.fail', { err: (r && r.error) || '' }));
    render();
    return;
  }
  S.isHost = true;
  S.hostInfo = r;
  S.mesh = r.mesh ? { code: r.mesh_code || '', node: r.mesh_node || '', instance: r.mesh_instance || '' } : null;
  S.roomKey = r.mesh ? (r.mesh_key || '') : '';
  S.meshState = r.mesh ? 'starting' : '';
  S.meshError = r.mesh_error || '';
  S.token = null;
  S.room = null;
  S.snap = null;
  S.results = null;
  S.chats = [];
  S._seenLog = {};
  S.link.attempts = 0;
  go('lobby');
  connectRoom('127.0.0.1', r.port, false);
  if (r.mesh_error) toast(t('mesh.fail', { err: r.mesh_error }));
  else toast(t('host.created'));
}

function pick(seat) {
  var a = currentAction();
  if (a && a.kind === 'cupid') {
    var list = S.cupidPick || [];
    var idx = list.indexOf(seat);
    if (idx >= 0) list.splice(idx, 1);
    else if (list.length < 2) list.push(seat);
    S.cupidPick = list;
  } else {
    S.picked = seat;
  }
  render();
}

function sendAction(action) {
  send({ op: 'action', action: action });
  S.picked = null;
  S.cupidPick = [];
  render();
}

function currentAction() {
  return (S.snap && S.snap.action) || null;
}

function confirmAction() {
  var a = currentAction();
  if (!a) return;
  if (a.kind === 'cupid') {
    var pair = S.cupidPick || [];
    if (pair.length !== 2) return;
    sendAction({ type: 'cupid', lovers: pair.slice() });
    return;
  }
  if (!S.picked) return;
  if (a.kind === 'vote') sendAction({ type: 'vote', target: S.picked });
  else if (a.kind === 'hunter') sendAction({ type: 'hunter', target: S.picked });
  else sendAction({ type: a.kind, target: S.picked });
}

function skipAction() {
  var a = currentAction();
  if (!a) return;
  if (a.kind === 'vote') sendAction({ type: 'vote', target: null });
  else if (a.kind === 'hunter') sendAction({ type: 'hunter', target: null });
  else sendAction({ type: a.kind, target: null });
}

function sendChat() {
  var el = $('#chatText');
  var text = (el ? el.value : '').trim();
  if (!text) return;
  send({ op: 'chat', text: text });
  try { if (BR.logUi) BR.logUi('CHAT', 'send: ' + text); } catch (e) { /* ignore */ }
  if (el) el.value = '';
}

function speak() {
  if (!BR.hasSpeech || !BR.hasSpeech()) { toast(t('settings.speech_no')); return; }
  S.speechBusy = true;
  var btn = $('#micBtn');
  if (btn) { btn.textContent = '…'; btn.disabled = true; }
  try { BR.speech(S.lang === 'zh' ? 'zh-CN' : 'en-US'); } catch (e) { S.speechBusy = false; }
}

/* ------------------------------------------------------------------ events */
document.addEventListener('click', function (e) {
  var el = e.target.closest('[data-a]');
  if (!el) return;
  var a = el.getAttribute('data-a');
  var v = el.getAttribute('data-s');

  switch (a) {
    case 'back': back(); break;
    case 'nav':
      if (v === 'play') go('play');
      else if (v === 'lang') go('lang');
      else if (v === 'settings') go('settings');
      else if (v === 'tutorial') go('tutorial');
      else if (v === 'profile') go('profile');
      else if (v === 'join') go('join');
      else if (v === 'create') go('create');
      break;
    case 'new-step': {
      var c = clampNewCfg();
      var d = parseInt(el.getAttribute('data-d'), 10);
      var k = el.getAttribute('data-k');
      if (k === 'players') c.players += d;
      else if (k === 'wolves') c.wolves += d;
      else if (k === 'gods') c.gods += d;
      clampNewCfg();
      render();
      break;
    }
    case 'create-room': createRoom(); break;
    case 'start-game': send({ op: 'start' }); break;
    case 'host-config':
      S.cfgDraft = {
        players: (S.room && S.room.config.players) || 8,
        wolves: (S.room && S.room.config.wolves) || 2,
        gods: (S.room && S.room.config.gods) || 2
      };
      openSheet('hostcfg');
      break;
    case 'cfg-step': {
      if (!S.cfgDraft) break;
      var dd = parseInt(el.getAttribute('data-d'), 10);
      var kk = el.getAttribute('data-k');
      if (kk === 'players') S.cfgDraft.players += dd;
      else if (kk === 'wolves') S.cfgDraft.wolves += dd;
      else if (kk === 'gods') S.cfgDraft.gods += dd;
      S.cfgDraft.players = Math.max(4, Math.min(15, S.cfgDraft.players));
      S.cfgDraft.wolves = Math.max(1, Math.min(maxWolves(S.cfgDraft.players), S.cfgDraft.wolves));
      S.cfgDraft.gods = Math.max(1, Math.min(Math.min(5, S.cfgDraft.players - S.cfgDraft.wolves), S.cfgDraft.gods));
      renderSheet();
      break;
    }
    case 'cfg-save':
      if (S.cfgDraft) {
        send({ op: 'config', players: S.cfgDraft.players, wolves: S.cfgDraft.wolves, gods: S.cfgDraft.gods });
      }
      closeSheet();
      break;
    case 'kick': {
      var ks = parseInt(v, 10);
      var target = null;
      ((S.room && S.room.players) || []).forEach(function (p) { if (p.seat === ks) target = p; });
      if (target && target.name) {
        askConfirm(t('room.kick_ask', { name: target.name }), function () {
          send({ op: 'kick', seat: ks });
        });
      }
      break;
    }
    case 'lang':
      S.lang = v === 'en' ? 'en' : 'zh';
      saveProfile();
      go('menu');
      break;
    case 'save-nick': saveNickFrom('#nick'); break;
    case 'clear':
      askConfirm(t('settings.clear_ask'), function () {
        S.profile.matches = [];
        saveProfile();
        toast(t('settings.saved'));
        render();
      });
      break;
    case 'toggle-nat':
      // true -> false -> true; the profile default is on
      S.profile.portMapping = S.profile.portMapping === false;
      saveProfile();
      render();
      break;
    case 'toggle-mesh':
      S.profile.meshEnabled = S.profile.meshEnabled === false;
      saveProfile();
      if (S.profile.meshEnabled && !meshReady()) toast(t('mesh.unavailable'));
      render();
      break;
    case 'save-port': {
      var portEl = $('#fixport');
      var pv = portEl ? parseInt(portEl.value, 10) : 0;
      if (isNaN(pv)) pv = 0;
      if (pv === 0 || (pv >= 1024 && pv <= 65535)) {
        S.profile.fixedPort = pv;
        saveProfile();
        toast(t('settings.port_saved'));
        render();
      } else {
        toast(t('settings.port_err'));
      }
      break;
    }
    case 'share-log':
      try {
        if (BR.shareLog) BR.shareLog();
        else toast(t('log.fail'));
      } catch (e) { toast(t('log.fail')); }
      break;
    case 'open-nodes': go('nodes'); break;
    case 'open-credits': go('credits'); break;
    case 'open-about': go('about'); break;
    case 'open-link': openLink(v || ''); break;
    case 'node-use': {
      // the row button carries data-n (node name); data-s is unused here
      S.profile.meshNode = el.getAttribute('data-n') || v || '';
      saveProfile();
      toast(t('nodes.selected', { name: S.profile.meshNode }));
      go('nodes');
      break;
    }
    case 'node-del': {
      var delName = el.getAttribute('data-n') || v;
      S.profile.meshNodes = customNodes().filter(function (n) { return n.name !== delName; });
      if (S.profile.meshNode === delName) S.profile.meshNode = '';
      saveProfile();
      go('nodes');
      break;
    }
    case 'node-feed-save': {
      var url = ((document.getElementById('node-feed') || {}).value || '').trim();
      if (url && !/^https?:\/\//.test(url)) {
        var tip0 = document.getElementById('feedTip');
        if (tip0) { tip0.textContent = t('nodes.feed_bad'); tip0.style.color = 'var(--danger,#ff5d5d)'; }
        break;
      }
      // blank (or the default address itself) both mean "use the default"
      if (!url || url === DEFAULT_FEED_URL) delete S.profile.nodeFeedUrl;
      else S.profile.nodeFeedUrl = url;
      saveProfile();
      refreshNodeFeed();
      break;
    }
    case 'node-feed-refresh': refreshNodeFeed(); break;
    case 'node-add': {
      var hostEl = $('#node-host');
      var portEl = $('#node-port');
      var nameEl = $('#node-name');
      var host = hostEl ? String(hostEl.value || '').trim() : '';
      var port = portEl ? parseInt(portEl.value, 10) : 11010;
      var nm = nameEl ? String(nameEl.value || '').trim() : '';
      if (!host || /\s/.test(host) || port < 1 || port > 65535) { toast(t('nodes.err')); break; }
      var loc = { name: nm || host, host: host, port: port };
      S.profile.meshNodes = customNodes().concat([loc]);
      saveProfile();
      toast(t('nodes.added') || t('nodes.add'));
      go('nodes');
      break;
    }
    case 'tut': {
      var item = el.classList.contains('tut-item') ? el : el.closest('.tut-item');
      if (item) item.classList.toggle('open');
      break;
    }
    case 'join': doJoin(); break;
    case 'copy-code':
      try {
        var code = (S.room && (S.room.wan_code || S.room.code)) || '';
        if (navigator.clipboard) navigator.clipboard.writeText(code);
        toast(t('common.copied'));
      } catch (err) { /* ignore */ }
      break;
    case 'leave-room': confirmLeaveRoom(); break;
    case 'leave-game': confirmLeaveGame(); break;
    case 'open-chat': openSheet('chat'); break;
    case 'close-sheet': closeSheet(); break;
    case 'talk-toggle':
      if (!S.voiceInfo) { toast(t('voice.fail')); break; }
      if (!S.voiceReady) {
        S.voicePending = true;
        toast(t('voice.connecting'));
        try { if (BR.voiceStart) BR.voiceStart(S.voiceInfo.host, S.voiceInfo.port, S.voiceInfo.token); } catch (err) { /* ignore */ }
        break;
      }
      S.voiceTalking = !S.voiceTalking;
      try { if (BR.voiceTalk) BR.voiceTalk(S.voiceTalking); } catch (err) { /* ignore */ }
      renderSheet();
      break;
    case 'send-chat': sendChat(); break;
    case 'speak': speak(); break;
    case 'pick': pick(parseInt(v, 10)); break;
    case 'confirm': confirmAction(); break;
    case 'skip': skipAction(); break;
    case 'day-dismiss': {
      var da = currentAction();
      if (da && S.snap) S.dayOff = da.kind + ':' + (S.snap.round || 0);
      render();
      break;
    }
    case 'grave-seen': sendAction({ type: 'gravekeeper' }); break;
    case 'role-gallery': openSheet('role', v); break;
    case 'end-speak': sendAction({ type: 'end_speak' }); break;
    case 'witch-heal': sendAction({ type: 'witch', heal: true, poison: null }); break;
    case 'witch-poison': {
      var list = (currentAction() && currentAction().targets) || [];
      S.sheet = '';
      var bar = document.querySelector('.actionbar');
      if (bar) {
        bar.innerHTML = '<div class="bold" style="color:var(--purple);margin-bottom:8px">' + t('game.poison_target') + '</div>' +
          '<div class="targets">' + list.map(function (seat) {
            return '<button class="chip" data-a="witch-poison-at" data-s="' + seat + '">' + t('game.seat', { n: seat }) + '</button>';
          }).join('') + '</div>' +
          '<button class="btn ghost" data-a="back-action">' + t('common.back') + '</button>';
      }
      break;
    }
    case 'witch-poison-at': sendAction({ type: 'witch', heal: false, poison: parseInt(v, 10) }); break;
    case 'witch-skip': sendAction({ type: 'witch', heal: false, poison: null }); break;
    case 'back-action': render(); break;
    case 'role': openSheet('role'); break;
    case 'open-replay':
      if (S.results && S.results.replay) rpOpen(S.results.replay, 'result');
      else toast(t('profile.no_replay'));
      break;
    case 'history': {
      var hi = parseInt(v, 10);
      var rec = (S.profile.matches || [])[hi];
      if (rec && rec.replay) rpOpen(rec.replay, 'profile');
      else toast(t('profile.no_replay'));
      break;
    }
    case 'rp-jump': rpStop(); rpGo(parseInt(v, 10)); break;
    case 'rp-prev': rpStop(); rpGo(S.rpIndex - 1); break;
    case 'rp-next': rpStop(); rpGo(S.rpIndex + 1); break;
    case 'rp-play':
      if (S.rpPlaying) { rpStop(); render(); }
      else { S.rpPlaying = true; render(); S.rpTimer = setTimeout(rpTick, 900); }
      break;
    case 'result-stay': go('lobby'); break;
    case 'result-menu': leaveRoom(); break;
    default: break;
  }
});

document.addEventListener('keydown', function (e) {
  if (e.key === 'Enter' && S.sheet === 'chat' && document.activeElement && document.activeElement.id === 'chatText') {
    sendChat();
  }
});

/* ------------------------------------------------ preview data (demo only) */
function applyDemo() {
  var m = /[?&]demo=([a-z]+)/.exec(location.search || '');
  if (!m) return false;
  var kind = m[1] || 'menu';
  S.profile.nick = S.profile.nick || '夜行者';
  var names = ['夜行者', '老猎人', '小女巫', '阿狼', '村民甲', '守卫老张', '白痴', '预言家', '村民乙', '村民丙', '村民丁', '村民戊'];
  S.room = {
    code: 'K7M2-QP4X-9D', ip: '192.168.1.23', port: 51234, phase: 'lobby',
    config: { players: 12, wolves: 3, gods: 4, villagers: 5 },
    players: names.map(function (n, i) {
      return { seat: i + 1, name: i < 8 ? n : '', connected: true, host: i === 0 };
    }),
    spectators: [{ seat: 1, name: '观众小美', connected: true }, { seat: 2, name: '', connected: false },
      { seat: 3, name: '', connected: false }, { seat: 4, name: '', connected: false }],
    can_start: false, you: 1, you_are_host: true
  };
  var roles = ['wolf', 'wolf', 'wolf', 'seer', 'witch', 'hunter', 'guard', 'villager', 'villager', 'villager', 'villager', 'villager'];
  S.snap = {
    phase: 'wolf', round: 2, remaining: 21, over: false, winner: null, seat: 1, speaker: null,
    god_view: false, acted: [1], dead_tonight: [], vote_result: null, mvp: null,
    players: names.map(function (n, i) {
      return { seat: i + 1, name: n, alive: i !== 2 && i !== 6, connected: true, host: i === 0, voted: i < 3, votes: 0,
        role: (i === 2 || i === 6) ? roles[i] : null };
    }),
    log: [
      { k: 'ev.night', a: { n: 2 }, ts: 1 },
      { k: 'ev.dawn', a: { n: 1 }, ts: 2 },
      { k: 'ev.deaths', a: { seats: [3, 7] }, ts: 3 },
      { k: 'ev.speaking', a: { name: '阿狼', seat: 4 }, ts: 4 }
    ],
    me: { role: 'wolf', alive: true, can_vote: true, heal_left: 1, poison_left: 1, guard_last: null },
    teammates: [2, 3],
    action: { kind: 'wolf', targets: [4, 5, 6, 8, 9, 10, 11, 12], self: false }
  };
  S.chats = [
    { channel: 'day', name: '预言家', text: '我昨晚查验了 6 号，是狼。' },
    { channel: 'day', name: '守卫老张', text: '先听 4 号怎么说，别急着冲。' }
  ];
  S.results = {
    winner: 'wolf', mvp: 1, rounds: 3,
    rows: names.map(function (n, i) {
      return { seat: i + 1, name: n, role: roles[i], side: i < 3 ? 'wolf' : 'good',
        alive: i < 4, win: i < 3, score: 82 - i * 3,
        dims: { win: i < 3 ? 40 : 0, skill: 20, vote: 9, survive: 8, join: 4 } };
    })
  };
  S.timer = 21;
  if (kind === 'replay') {
    var roles = ['wolf', 'wolf', 'wolf', 'seer', 'witch', 'hunter', 'guard', 'villager', 'villager', 'villager', 'villager', 'villager'];
    var pl = names.map(function (n, i) { return { seat: i + 1, name: n, role: roles[i] }; });
    var evs = [
      { kind: 'night', round: 1, n: 1 },
      { kind: 'wolf', round: 1, target: 4, votes: { '1': 4, '2': 4, '3': 4 } },
      { kind: 'witch_pass', round: 1 },
      { kind: 'seer', round: 1, seat: 4, target: 1, result: 'wolf' },
      { kind: 'deaths', round: 1, seats: [4] },
      { kind: 'speech', round: 1, seat: 5 },
      { kind: 'vote', round: 1, votes: { '1': 9, '2': 9, '3': 9, '5': 9, '6': 9 }, result: 'exile', target: 9 },
      { kind: 'exile', round: 1, seat: 9 },
      { kind: 'night', round: 2, n: 2 },
      { kind: 'wolf', round: 2, target: 8, votes: { '1': 8, '2': 8, '3': 8 } },
      { kind: 'seer', round: 2, seat: 8, target: 2, result: 'wolf' },
      { kind: 'deaths', round: 2, seats: [8] },
      { kind: 'end', round: 2, winner: 'wolf' }
    ];
    S.replay = {
      version: 1, config: { players: 12, wolves: 3, gods: 4 }, winner: 'wolf', rounds: 2,
      players: pl, events: evs
    };
    S.rpEvents = [{ kind: 'start', round: 0 }].concat(evs);
    S.rpIndex = 5;
    S.rpFrom = 'profile';
    S.screen = 'replay';
    return true;
  }
  if (kind === 'lobby') { S.screen = 'lobby'; }
  else if (kind === 'result') { S.screen = 'result'; }
  else if (kind === 'menu') { S.screen = 'menu'; }
  else if (kind === 'create') { S.screen = 'create'; }
  else if (kind === 'chat' || kind === 'role') { S.screen = 'game'; S._demoSheet = kind; }
  else { S.screen = 'game'; }
  return true;
}

/* ------------------------------------------------------------------- boot */
loadProfile();
applyDemo();
BR.onNet = function (line) {
  var m;
  try { m = JSON.parse(line); } catch (e) { return; }
  handle(m);
};
BR.onLink = function (state, reason) {
  S.link.connecting = false;
  if (state === 'open') {
    S.joining = false;
    S.link.attempts = 0;
    if (S.joinTimer) { clearTimeout(S.joinTimer); S.joinTimer = null; }
    return;
  }
  if (S.leaving) return;
  if (S.joining) {
    S.joining = false;
    toast(t('join.timeout'));
    cleanupNet();
    go('join');
    return;
  }
  if (S.screen === 'lobby' || S.screen === 'game') {
    if (S.token && S.link.attempts < 15) {
      S.link.attempts++;
      toast(t('game.reconnect'));
      setTimeout(function () {
        if (S.token && !S.leaving) connectRoom(S.link.host, S.link.port, S.spectator);
      }, 1500);
    } else {
      toast(t('err.closed'));
      cleanupNet();
      go('menu');
    }
  }
};
BR.onSpeechStart = function () {
  var btn = $('#micBtn');
  if (btn) btn.textContent = '…';
};
BR.onSpeech = function (ok, text, err) {
  S.speechBusy = false;
  var btn = $('#micBtn');
  if (btn) { btn.textContent = '🎤'; btn.disabled = false; }
  if (ok && text) {
    var el = $('#chatText');
    if (el) el.value = text;
    sendChat();
  } else {
    toast(t('game.asr_fail'));
  }
};
window.WH_back = function () { back(); };
window.WH_closeSheet = function () { closeSheet(); };
BR.onLogShared = function (ok, msg) {
  toast(ok ? t('log.shared') : t('log.fail'));
};
BR.onHostResult = function (payload) { onHostResult(payload); };
BR.onMesh = function (state, msg, peers, addrs) {
  S.meshState = String(state || '');
  S.meshError = String(msg || '');
  S.meshPeers = Number(peers) || 0;
  S.meshPeersText = String(addrs || '');
  if (state === 'failed') toast(t('mesh.fail', { err: S.meshError }));
  if (S.screen === 'lobby') render();
};
BR.onMeshJoin = function (ok, port, msg, key, voicePort) {
  S.meshJoinPending = false;
  S.relayVoicePort = Number(voicePort) || 0;
  if (!ok) {
    S.joining = false;
    if (S.joinTimer) { clearTimeout(S.joinTimer); S.joinTimer = null; }
    toast(t('mesh.join_fail', { err: msg || '' }));
    cleanupNet();
    go('join');
    return;
  }
  S.roomKey = String(key || '');
  connectRoom('127.0.0.1', port, false);
  S.viaMesh = true;
};
BR.onVoice = function (ok, msg) {
  S.voiceReady = !!ok;
  if (ok && S.voicePending) {
    S.voicePending = false;
    S.voiceTalking = true;
    try { if (BR.voiceTalk) BR.voiceTalk(true); } catch (e) { /* ignore */ }
  }
  if (!ok) {
    S.voiceTalking = false;
    S.voicePending = false;
    if (msg && msg !== 'permission') toast(t('voice.fail'));
  }
  if (S.sheet === 'chat') renderSheet();
};

/* timer */
setInterval(function () {
  if (S.screen !== 'game' || !S.snap || S.snap.over) return;
  if (S.timer > 0) S.timer = Math.max(0, S.timer - 0.25);
  var el = $('#timer');
  if (el) el.textContent = Math.ceil(S.timer) + 's';
}, 250);

function syncTimer() {
  var el = $('#timer');
  if (el) el.textContent = Math.ceil(S.timer) + 's';
}

/* splash tap */
document.addEventListener('pointerdown', function (e) {
  if (S.screen === 'splash' && S.splashReady) {
    go(S.profile.nick ? 'menu' : 'nickname');
  }
});

render();

if (S._demoSheet) {
  var sheetKind = S._demoSheet;
  S._demoSheet = '';
  setTimeout(function () { openSheet(sheetKind); }, 40);
}

if (/[?&]metrics=1/.test(location.search)) {
  setTimeout(function () {
    var d = document.documentElement;
    document.title = 'vw=' + window.innerWidth + ' vh=' + window.innerHeight +
      ' scrollW=' + d.scrollWidth + ' scrollH=' + d.scrollHeight + ' dpr=' + (window.devicePixelRatio || 1);
  }, 300);
}
