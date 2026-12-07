"""Role definitions, flavoured text and camp metadata.

Every description must match what :mod:`wolfgame.engine` actually does — the
role card is the only rulebook players get during a match.
"""

from __future__ import annotations

ROLES: dict[str, dict] = {
    "wolf": {
        "team": "wolf",
        "color": "#e2455c",
        "zh": {
            "name": "狼人",
            "camp": "狼人阵营",
            "intro": "白天混在人群里，夜里睁眼选择猎物。你要做的不是证明自己无辜，而是让别人比你更像狼。",
            "how": (
                "每晚与所有狼队友（含白狼王）一起睁眼，各自选一名目标，多数票的目标被击杀，平票随机。"
                "你们互相看得见身份。白天没有技能，只能靠发言、带票和伪装活下去。"
            ),
            "tips": "刀口优先神职，其次才是平民；白天别急着抢话，先看谁在认真听逻辑。",
        },
        "en": {
            "name": "Werewolf",
            "camp": "Wolf camp",
            "intro": "By day you blend in; by night you pick the prey. Your job is not to look innocent — it is to make someone else look guiltier.",
            "how": (
                "Each night every wolf (including the White Wolf King) picks a target; the majority choice dies, ties are broken at random. "
                "Wolves see each other's identity. You have no day power — only speech, votes and disguise."
            ),
            "tips": "Kill gods first, villagers second. Do not rush to talk; watch who argues real logic.",
        },
    },
    "white_wolf_king": {
        "team": "wolf",
        "color": "#ff4d6d",
        "zh": {
            "name": "白狼王",
            "camp": "狼人阵营 · 特殊狼",
            "intro": "狼群里唯一敢在白天掀桌子的那个。你随时可以自爆，而爆炸声里必须带走一个好人。",
            "how": (
                "每晚和白狼一起参与刀人，互相可见。白天讨论阶段可以自爆（整局一次）：你立刻出局，"
                "并指定带走一名存活玩家。自爆后本日继续正常投票。若你先被投票、毒杀或决斗杀死，就再也无法自爆。"
            ),
            "tips": "自爆是被查杀时的止损手段——带走预言家或女巫，比被投出去划算得多。",
        },
        "en": {
            "name": "White Wolf King",
            "camp": "Wolf camp · Special wolf",
            "intro": "The only wolf bold enough to flip the table in daylight. You may self-destruct at any time — and the blast must take a good player with it.",
            "how": (
                "You kill alongside the wolves each night and see them. During the day's discussion you may detonate once: you die immediately "
                "and name one living player to die with you. The day's vote still happens. If you are exiled, poisoned or killed in a duel first, you lose the blast."
            ),
            "tips": "Detonating is the play when you have been checked — taking the seer or witch with you beats being voted out.",
        },
    },
    "villager": {
        "team": "villager",
        "color": "#7fc7ff",
        "zh": {
            "name": "平民",
            "camp": "好人阵营",
            "intro": "没有技能，只有一张嘴和一票。可正是这些普通人的判断，决定了村子能不能活到天亮。",
            "how": (
                "没有任何夜间行动，夜晚全程闭眼。白天依次发言、互相盘逻辑，然后投票放逐一人；"
                "平民也会被女巫毒、被猎人枪、被骑士决斗带走，所以位置和发言要稳。"
            ),
            "tips": "认真听逻辑，别被人带节奏；弃票等于把主动权送给狼人。",
        },
        "en": {
            "name": "Villager",
            "camp": "Good camp",
            "intro": "No powers — just a voice and a vote. Yet it is ordinary judgement that decides whether the village sees another dawn.",
            "how": (
                "No night action: your eyes stay shut. By day you speak in turn, argue the logic, then vote to exile one player. "
                "You can still be poisoned, shot or killed in a duel, so keep your position credible."
            ),
            "tips": "Listen for logic instead of noise, and never abstain — that hands the initiative to the wolves.",
        },
    },
    "seer": {
        "team": "god",
        "color": "#f3c46b",
        "zh": {
            "name": "预言家",
            "camp": "好人阵营 · 神职",
            "intro": "每晚可以看清一个人的灵魂颜色。你是好人阵营的眼睛，也是狼人第一个想除掉的人。",
            "how": (
                "每晚查验一名存活玩家，结果只有「狼人」或「好人」两种（神职与平民都算好人，看不出具体身份）。"
                "查验结果只有你自己能看到，白天报不报、报多少由你决定。"
            ),
            "tips": "首夜查验信息很关键；报查杀时要给出清晰的发言逻辑，否则容易被当成悍跳狼。",
        },
        "en": {
            "name": "Seer",
            "camp": "Good camp · God",
            "intro": "Each night you see the colour of one soul. You are the village's eyes — and the first head the wolves want on a pike.",
            "how": (
                "Inspect one living player each night; the answer is only 'Werewolf' or 'good' (gods and villagers both read as good, you never see the exact role). "
                "Only you see the result — how much you reveal by day is your call."
            ),
            "tips": "Night-one information is gold. When you call a wolf, explain your reasoning or you will be read as a fake claim.",
        },
    },
    "witch": {
        "team": "god",
        "color": "#a06bf0",
        "zh": {
            "name": "女巫",
            "camp": "好人阵营 · 神职",
            "intro": "一瓶解药，一瓶毒药，一夜只能用一瓶。你握着整个村子的生死，也握着狼人最忌惮的底牌。",
            "how": (
                "每晚得知狼人刀了谁，然后二选一：用解药救下他，或用毒药毒杀任意一名存活玩家（也可以都不用）。"
                "解药、毒药各只有一瓶，同一晚只能用其中一瓶。解药只在首夜可以救自己，之后不能自救。"
            ),
            "tips": "首夜通常救人；毒药要留给确定的狼，毒错一个好人往往直接崩盘。",
        },
        "en": {
            "name": "Witch",
            "camp": "Good camp · God",
            "intro": "One antidote, one poison, only one per night. You hold the village's life in your hands — and the wolves know it.",
            "how": (
                "Each night you learn who the wolves attacked, then choose one: save them with the antidote, or poison any living player "
                "(or do nothing). You own one dose of each and may use only one per night. The antidote may save you on night one only."
            ),
            "tips": "Save on night one as a rule; keep the poison for a confirmed wolf — a bad poison can lose the game outright.",
        },
    },
    "hunter": {
        "team": "god",
        "color": "#ff8b5c",
        "zh": {
            "name": "猎人",
            "camp": "好人阵营 · 神职",
            "intro": "枪里有最后一颗子弹。狼人不怕你活着，怕的是你倒下时还拉着一个人一起走。",
            "how": (
                "只有被狼人击杀、或被投票放逐时可以开枪，带走一名存活玩家（也可以不开枪）。"
                "被女巫毒杀、被骑士决斗带走、或情侣殉情时，枪打不响。"
            ),
            "tips": "枪口要对着最像狼的人；被人怀疑时，威慑力本身就是你的武器。",
        },
        "en": {
            "name": "Hunter",
            "camp": "Good camp · God",
            "intro": "One bullet left in the chamber. Wolves do not fear your life — they fear who you take with you.",
            "how": (
                "You may shoot one living player (or hold fire) only when the wolves kill you or the vote exiles you. "
                "If you are poisoned, killed in a duel, or die of grief for a lover, the gun stays silent."
            ),
            "tips": "Aim at your strongest wolf read; while alive, the threat alone is a weapon.",
        },
    },
    "guard": {
        "team": "god",
        "color": "#5ad3a0",
        "zh": {
            "name": "守卫",
            "camp": "好人阵营 · 神职",
            "intro": "每夜守在一扇门外。你不知道门后是谁，但你知道狼人今晚会来。",
            "how": (
                "每晚守护一名存活玩家（可以守自己），使其当夜免于狼刀。不能连续两晚守护同一个人。"
                "如果守卫和女巫的解药同时作用在同一个人身上（同守同救），这个人依然会死；守卫只挡狼刀，挡不住女巫的毒。"
            ),
            "tips": "守人不守口，别把守护对象说出去；关键回合守住预言家或女巫。",
        },
        "en": {
            "name": "Guard",
            "camp": "Good camp · God",
            "intro": "Every night you stand outside a door. You do not know who is behind it — only that the wolves are coming.",
            "how": (
                "Protect one living player each night (yourself included) from the wolf kill. You cannot guard the same player twice in a row. "
                "If the witch also saves that target, the double save fails and they still die. Guards stop knives, not poison."
            ),
            "tips": "Never reveal who you guarded. Shield the seer or witch on critical nights.",
        },
    },
    "idiot": {
        "team": "god",
        "color": "#c47bf0",
        "zh": {
            "name": "白痴",
            "camp": "好人阵营 · 神职",
            "intro": "被冤枉时翻开底牌，全村都看清了你的身份——包括狼人。活着，但再也投不了票。",
            "how": (
                "被投票放逐时自动翻开身份牌，免于这次放逐并继续存活，但从此永久失去投票权（仍可发言）。"
                "被狼人击杀、被毒杀、被决斗带走时正常死亡，翻牌救不了你。整局只触发一次。"
            ),
            "tips": "翻牌等于暴露自己，但能保住一个好人轮次；翻牌后依然可以发言带票。",
        },
        "en": {
            "name": "Idiot",
            "camp": "Good camp · God",
            "intro": "When the mob turns on you, flip your card. Everyone sees who you are — including the wolves. You live, but never vote again.",
            "how": (
                "If the vote exiles you, your card flips automatically: you survive that exile but lose your vote for the rest of the game (you may still talk). "
                "A wolf kill, poison or duel still kills you. Triggers once."
            ),
            "tips": "Revealing costs your vote but saves a good-side round; you can still talk and steer the vote.",
        },
    },
    "knight": {
        "team": "god",
        "color": "#6fd0ff",
        "zh": {
            "name": "骑士",
            "camp": "好人阵营 · 神职",
            "intro": "白天的剑比夜晚的刀更快。你敢当众决斗，赌的是自己看人的眼光。",
            "how": (
                "白天讨论阶段可以翻牌决斗一名存活玩家（整局一次）：对方是狼人，对方立刻出局；"
                "对方是好人，你自己立刻出局。决斗结算后当天投票照常进行。决斗不触发猎人的枪。"
            ),
            "tips": "只在你真的确定时才拔剑；决斗错一个好人，等于白送狼人一个轮次。",
        },
        "en": {
            "name": "Knight",
            "camp": "Good camp · God",
            "intro": "The blade is faster by day than the knife is by night. You duel in public and bet on your read.",
            "how": (
                "During the day's discussion you may challenge one living player (once per game): if they are a wolf, they die at once; "
                "if they are good, you die at once. The vote that day still happens. A duel does not trigger the hunter's gun."
            ),
            "tips": "Only draw when you are certain; duelling a good player hands the wolves a free round.",
        },
    },
    "gravekeeper": {
        "team": "god",
        "color": "#b9a6d8",
        "zh": {
            "name": "守墓人",
            "camp": "好人阵营 · 神职",
            "intro": "你替村子记住每一个被埋掉的人。坟土不会说谎，说谎的是活着的人。",
            "how": (
                "每晚得知「上一轮被投票放逐的玩家是不是狼人」，答案只有是或否（第一夜没有信息）。"
                "这是纯信息技能，不需要选择目标，也无法验证被刀、被毒的人。"
            ),
            "tips": "墓里出来的答案是铁证：放逐的是狼，说明好人那一天投对了；放逐的是好人，就要回头查带票的人。",
        },
        "en": {
            "name": "Gravekeeper",
            "camp": "Good camp · God",
            "intro": "You remember everyone the village buries. Grave soil does not lie — the living do.",
            "how": (
                "Each night you learn whether the player exiled by the previous vote was a werewolf — yes or no (no information on night one). "
                "Pure information: no target to pick, and it says nothing about players killed at night."
            ),
            "tips": "The grave is hard evidence: a wolf exile means the village read right; a good exile means check who pushed the vote.",
        },
    },
    "cupid": {
        "team": "god",
        "color": "#ff9ad5",
        "zh": {
            "name": "丘比特",
            "camp": "好人阵营 · 神职",
            "intro": "第一夜你射出的两支箭，会把两个陌生人的命绑在一起。他们可能至死都不知道是谁牵的线。",
            "how": (
                "只在第一夜行动：选择两名玩家（可以包含自己）结为情侣。情侣中任何一人死亡，另一人立刻殉情。"
                "若情侣分属不同阵营，且场上最后只剩他们两人，则情侣单独获胜；否则按各自阵营正常结算。情侣互相知道对方身份。"
            ),
            "tips": "别把情侣连成狼+狼或神+神却毫无收益；连到狼时，你等于给自己也埋了一个殉情陷阱。",
        },
        "en": {
            "name": "Cupid",
            "camp": "Good camp · God",
            "intro": "Two arrows on the first night tie two strangers' lives together. They may never learn who pulled the string.",
            "how": (
                "First night only: pick two players (yourself included) as lovers. When one lover dies, the other dies of grief at once. "
                "If the lovers are from different camps and they are the last two alive, the lovers win alone; otherwise normal camp victory applies. "
                "Lovers know each other's identity."
            ),
            "tips": "Do not waste the link on wolf+wolf or god+god with no upside; pairing a wolf also plants a grief trap for yourself.",
        },
    },
}


def role_name(role: str, lang: str) -> str:
    return ROLES[role][lang]["name"]


def role_text(role: str, lang: str) -> dict:
    return ROLES[role][lang]


def role_color(role: str) -> str:
    return ROLES[role]["color"]


def team_label(role: str, lang: str) -> str:
    return ROLES[role][lang]["camp"]


def all_roles() -> list[str]:
    return list(ROLES)
