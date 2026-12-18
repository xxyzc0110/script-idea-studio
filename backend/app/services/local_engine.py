"""本地规则引擎：未配置大模型 API Key 时的确定性兜底实现。

它不做语义理解，只保证“结构完整、字段可执行、结果可复现”，
用于跑通链路和离线演示。配置 LLM_API_KEY 后由 ai.py 优先调用大模型。
"""
from __future__ import annotations

import hashlib
import math
import re
from collections import Counter

FUNCTION_TAGS = [
    "开场钩子", "日常铺垫", "激励事件", "第一次转折", "中点",
    "危机", "高潮", "收束", "悬念钩子",
]

ART_STYLES: dict[str, list[str]] = {
    "写实电影感": ["高动态范围", "低饱和", "浅景深", "胶片颗粒", "自然光逻辑"],
    "日系动画": ["高明度", "柔光", "平涂加柔和阴影", "暖色偏移", "空气感"],
    "国漫厚涂": ["厚涂笔触", "强对比", "边缘光", "饱和色块", "东方奇幻质感"],
    "水墨写意": ["留白构图", "墨色浓淡", "纸纹质感", "克制设色"],
    "赛博霓虹": ["青紫主色", "镜面反射", "湿地面", "体积光", "霓虹点缀"],
    "复古胶片": ["暖黄", "低对比", "暗角", "明显噪点", "旧镜头光晕"],
}

STOP_NAMES = {
    "他们", "她们", "我们", "你们", "自己", "什么", "这个", "那个", "已经", "突然",
    "然后", "但是", "因为", "所以", "只是", "还是", "没有", "知道", "看着", "说道",
    "低声", "轻声", "回头", "一声", "一下", "两人", "众人", "对方", "男人", "女人",
    "老人", "孩子", "声音", "门外", "屋里", "时候", "地方", "东西", "事情", "眼睛",
    "手里", "这里", "那里", "不过", "其实", "于是", "接着", "真的", "可能", "不会",
    "现在", "刚才", "一直", "只要", "如果", "因为", "所以", "看到", "听见", "觉得",
}

SCENE_KEYWORDS: dict[str, str] = {
    "公寓": "室内", "走廊": "室内", "房间": "室内", "卧室": "室内", "客厅": "室内",
    "储物间": "室内", "办公室": "室内", "公司": "室内", "学校": "室内", "教室": "室内",
    "医院": "室内", "病房": "室内", "大厅": "室内", "餐厅": "室内", "酒吧": "室内",
    "车厢": "室内", "电梯": "室内", "地下室": "室内", "仓库": "室内", "厂房": "室内",
    "街道": "室外", "巷子": "室外", "巷": "室外", "天台": "室外", "山": "室外",
    "河": "室外", "森林": "室外", "码头": "室外", "广场": "室外", "村": "室外",
    "雨夜": "室外", "雨中": "室外",
}

HEADING_RE = re.compile(
    r"^\s*(?:#{1,3}\s*.+|第[0-9一二三四五六七八九十百零〇两]+[章节回卷回].*|Chapter\s+\d+.*)$",
    re.I,
)


def _seed(*parts) -> int:
    raw = "|".join(str(p) for p in parts)
    return int(hashlib.md5(raw.encode("utf-8")).hexdigest()[:8], 16)


def _pick(seq, seed: int):
    return seq[seed % len(seq)]


def _clamp(n: int, low: int, high: int) -> int:
    return max(low, min(high, n))


def split_chapters(text: str) -> list[tuple[str, str]]:
    lines = text.splitlines()
    chapters: list[tuple[str, str]] = []
    cur_title: str | None = None
    cur: list[str] = []

    def flush():
        nonlocal cur_title, cur
        body = "\n".join(cur).strip()
        if body:
            chapters.append((cur_title or f"第{len(chapters) + 1}章", body))
        cur = []

    for line in lines:
        s = line.strip()
        if HEADING_RE.match(line) and len(s) <= 40:
            flush()
            cur_title = s.lstrip("#").strip() or None
        else:
            cur.append(line)
    flush()

    if not chapters:
        paras = [p.strip() for p in re.split(r"\n\s*\n", text.strip()) if p.strip()]
        if not paras and text.strip():
            paras = [text.strip()]
        group: list[str] = []
        for p in paras:
            group.append(p)
            if len(group) >= 4:
                chapters.append((f"第{len(chapters) + 1}章", "\n\n".join(group)))
                group = []
        if group:
            chapters.append((f"第{len(chapters) + 1}章", "\n\n".join(group)))

    if not chapters:
        chapters = [("第1章", text.strip() or "（空）")]
    return chapters


def split_sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[。！？!?…])\s*|\n+", text)
    return [p.strip() for p in parts if p and p.strip()]


def summarize(text: str, max_len: int = 70) -> str:
    cleaned = re.sub(r"\s+", " ", text or "").strip()
    if not cleaned:
        return ""
    sents = split_sentences(cleaned)
    s = sents[0] if sents else cleaned
    if len(s) > max_len:
        s = s[:max_len] + "……"
    return s


NAME_PATTERNS = [
    re.compile(
        r"([\u4e00-\u9fa5]{2,4})(?:说|道|问|答|喊|叫|低声|轻声|沉声|冷笑|笑|哭|点头|摇头|皱眉|转身|看着|望向|盯着|走过来|抬起头|开口)"
    ),
    re.compile(r"(?m)^\s*([\u4e00-\u9fa5]{2,4})\s*[:：]"),
]


def extract_names(text: str) -> list[str]:
    counter: Counter[str] = Counter()
    for pat in NAME_PATTERNS:
        for m in pat.findall(text):
            if 2 <= len(m) <= 4 and m not in STOP_NAMES:
                counter[m] += 1
    return [n for n, _ in counter.most_common(8)]


def _tag_for(i: int, total: int) -> str:
    if total <= 1:
        return "开场钩子"
    if i == 0:
        return "开场钩子"
    if i == total - 1:
        return "悬念钩子"
    mid = ["日常铺垫", "激励事件", "第一次转折", "中点", "危机", "高潮", "收束"]
    return mid[min(len(mid) - 1, int(i / max(1, total - 1) * len(mid)))]


def _character_card(name: str, role: str, seed: int, genre: str, others: list[str]) -> dict:
    age = _pick(["三十出头", "二十七八", "三十五六", "四十上下", "二十五六", "四十出头"], seed)
    appearance = (
        f"{age}，{_pick(['瘦，肩窄', '高挑清瘦', '中等身材，肩背挺直', '微壮，行动利落'], seed)}，"
        f"{_pick(['气质克制', '神情疲惫', '眼神警觉', '带着疏离感'], seed)}，"
        f"常穿{_pick(['深灰衬衫，袖口挽到小臂', '洗旧的夹克', '素色针织衫', '剪裁利落的深色外套'], seed)}。"
    )
    expression = (
        f"常态：{_pick(['眉毛压低、视线偏下', '面色平静、嘴角放松', '神情温和、眼神不聚焦', '始终带一点审视'], seed)}；"
        f"被触发时：{_pick(['先眨眼两次再抬眼', '下颌收紧，喉结动一下', '笑了一下但眼睛没动', '视线移开又迅速收回'], seed)}。"
    )
    body_language = (
        f"{_pick(['说话时右手拇指反复摩挲食指侧面', '站立时重心总在一只脚上', '坐下时双手交叠放在膝上', '习惯把背靠向墙面'], seed)}；"
        f"{_pick(['紧张时后脚跟离地', '思考时会用指节敲桌沿', '说谎时会摸耳后', '被逼问时肩膀微微前倾'], seed)}。"
    )
    physical = (
        f"{_pick(['连轴三天后说话尾音发虚', '长期睡眠不足，眼下泛青', '旧伤遇冷会发紧', '体力尚可但耐力一般'], seed)}；"
        f"{_pick(['上楼到三层开始用嘴呼吸', '安静坐着时呼吸很浅', '情绪起伏时先屏息再长吐', '走路久了会不自觉放慢半步'], seed)}。"
    )
    psychology = (
        f"{_pick(['想把事情控制在自己手里', '想让对方留下', '想证明自己没有错', '想尽快摆脱这段关系'], seed)}，"
        f"但{_pick(['每句话都在把人往外推', '从不把真正的需求说出口', '习惯用沉默代替解释', '越在意越表现得冷淡'], seed)}。"
    )
    targets = [o for o in others if o != name][:2] or ["对手"]
    relations = [
        {
            "target": t,
            "relation": _pick(["互为同盟但各有保留", "表面合作、暗中试探", "旧识，信任已经破裂", "彼此需要又互相提防"], seed + idx),
            "info_gap": _pick(["知道对方的一部分过去", "掌握对方不知道的线索", "并不知道对方真正的目的", "对同一件事的理解完全不同"], seed + idx + 3),
        }
        for idx, t in enumerate(targets)
    ]
    arc = [
        {"stage": "起点", "state": _pick(["被动卷入", "试图维持现状", "带着旧伤前行", "迫切想得到答案"], seed + 1)},
        {"stage": "转折点", "state": _pick(["被迫承认隐瞒", "做出第一次真正选择", "失去最重要的倚仗", "发现信任的对象并不可靠"], seed + 2)},
        {"stage": "终点", "state": _pick(["学会承担代价", "与过去和解但不再回头", "守住秘密却失去关系", "从被推着走变成主动选择"], seed + 3)},
    ]
    return {
        "name": name,
        "alias": "",
        "role": role,
        "age": age,
        "appearance": appearance,
        "expression": expression,
        "body_language": body_language,
        "physical": physical,
        "psychology": psychology,
        "arc": arc,
        "relations": relations,
        "snapshot": {
            "episode": 1,
            "location": "未知",
            "known": "只掌握表面信息",
            "body": "疲惫但尚可行动",
            "emotion": "克制",
        },
    }


def _scene_card(name: str, genre: str, seed: int, chapter_id=None) -> dict:
    elements = {
        "空间尺度": _pick(["挑高六米的旧厂房，纵深四十米", "八十平米的旧公寓客厅，层高不足三米", "三十米长的楼道，两侧有四扇门", "半开放的旧仓库，堆货区与通道分明"], seed),
        "时间与天气": _pick(["梅雨季傍晚，雨刚停，地面反光", "深夜，窗外有零星雨声", "阴天午后，光线灰白", "冬日凌晨，天还没亮"], seed + 1),
        "光源": _pick(["唯一光源是顶部两排钠灯，色温 2200K", "走廊声控灯忽明忽暗", "窗户漏进冷白的天光", "台灯放在桌面左侧，形成硬阴影"], seed + 2),
        "材质与陈设": _pick(["水泥地、锈蚀货架、墙角堆着防潮纸箱", "旧木地板、脱漆的柜子、墙上留有钉子孔", "瓷砖墙面、不锈钢台面、积水反光", "裸露砖墙、折叠桌椅、散落的旧报纸"], seed + 3),
        "声音": _pick(["远处滴水声，偶尔有金属热胀的爆响", "楼下传来隐约的车流声", "旧空调外机的低频嗡鸣", "雨点敲在铁皮雨棚上，时密时疏"], seed + 4),
        "气味与温度": _pick(["潮湿、机油味，体感偏冷", "灰尘味，闷热", "消毒水味，空气干冷", "淡淡的烟味，体感微凉"], seed + 5),
        "色彩基调": _pick(["青灰为主，唯一暖色来自钠灯", "冷白与深棕对比，低饱和", "灰绿主调，局部橙红点缀", "暖黄为主，暗部偏青"], seed + 6),
        "可拍性提示": _pick(["实景改造优先，否则用棚拍加后期", "可在现有室内景完成，注意轴线一致", "需控制反光与雨效，建议实拍加后期", "空间较小，优先使用中近景与过肩"], seed + 7),
    }
    tags = [genre, _pick(["室内", "室外"], seed), _pick(["悬疑", "压抑", "温情", "紧张"], seed + 1)]
    variants = [
        {"name": "白天", "overrides": {"时间与天气": "白天，光线充足", "光源": "自然光从窗户进入", "色彩基调": "中性偏冷"}},
        {"name": "事发后", "overrides": {"材质与陈设": "陈设被翻动，地面留有痕迹", "声音": "环境安静，只剩低频电流声"}},
    ]
    return {
        "name": name,
        "chapter_id": chapter_id,
        "tags": tags,
        "elements": elements,
        "variants": variants,
    }


def _prop_card(name: str, seed: int, genre: str, characters: list[str]) -> dict:
    return {
        "name": name,
        "alias": _pick(["", "旧物", "那件东西"], seed),
        "appearance": _pick(["巴掌大的黄铜钥匙，齿纹磨损严重", "一封没有署名的旧信，纸边泛黄", "一只黑色录音笔，外壳有划痕", "半张被撕掉的门禁卡，照片模糊"], seed),
        "material_size": _pick(["黄铜，长约 6 厘米", "纸张，A5 大小，三页", "塑料与金属，长约 12 厘米", "卡片大小，8.5×5.4 厘米"], seed + 1),
        "function": _pick(["打开某个上锁的空间，证明一段被隐瞒的过去", "记录一段无法当面说出的证词", "指向失踪者最后出现的地点"], seed + 2),
        "narrative_role": _pick(["线索", "信物", "干扰项", "武器"], seed + 3),
        "first_appearance": _pick(["第1章，雨夜敲门之后", "第2章，旧钥匙出现时", "第1章，门缝下被塞进来"], seed + 4),
        "state_sequence": [
            {"at": "首次出现", "state": "完整但被刻意藏起"},
            {"at": "第一次使用", "state": "暴露出与旧事有关的线索"},
            {"at": "回收", "state": "指向真正的核心秘密"},
        ],
        "related_characters": characters[:3] or ["主角"],
    }


def decompose(text: str, title: str = "", known_names: list[str] | None = None, genre: str = "都市") -> dict:
    chapters_raw = split_chapters(text or "")
    names = extract_names(text or "")
    if known_names:
        names = list(dict.fromkeys(list(known_names) + names))
    names = names[:8]

    chapters: list[dict] = []
    beats: list[dict] = []
    total = len(chapters_raw)
    for i, (ctitle, body) in enumerate(chapters_raw):
        sents = split_sentences(body)
        first = sents[0] if sents else ctitle
        chapters.append(
            {
                "title": ctitle or f"第{i + 1}章",
                "content": body,
                "summary": summarize(body, 90),
                "time_span": _pick(["夜晚", "黄昏", "傍晚", "清晨", "午后", "深夜"], _seed(text, i)),
                "main_event": first[:80],
            }
        )
        tag = _tag_for(i, total)
        lead = names[0] if names else "主角"
        other = names[1] if len(names) > 1 else "关键人物"
        s = _seed(text, i, tag)
        beats.append(
            {
                "chapter_index": i,
                "order_index": len(beats),
                "function_tag": tag,
                "title": f"{ctitle}：{first[:24]}",
                "trigger_event": first[:140],
                "conflict_escalation": _pick(
                    [f"围绕“{first[:18]}”这一事件，{lead}与{other}的立场被摆上明面，冲突在两到三个节拍内升级。",
                     f"{lead}试图压下这件事，但{other}的反常反应让冲突迅速扩大。"],
                    s,
                ),
                "motivation": f"{lead}因为{_pick(['不愿旧事重提', '害怕失去现有的一切', '想弄清真相', '必须保护某个人'], s + 1)}而做出选择。",
                "cost": f"{lead}会失去{_pick(['对局面的掌控', '重要之人的信任', '唯一的退路', '一段关系的稳定'], s + 2)}。",
                "impact": _pick(["为下一章埋下新的悬念，并改变人物关系。", "打开新的信息入口，迫使主角重新判断。", "让主要人物之间的信息差扩大。"], s + 3),
                "payoff": _pick(["回收前文关于旧物的伏笔", "埋下与失踪事件相关的新伏笔", "让一句看似无关的台词在此处生效"], s + 4),
                "score": 60 + _seed(text, i, "score") % 35,
                "risk": "本地规则引擎生成，建议作者确认后再进入下游。",
                "status": "selected",
                "source_type": "decompose",
            }
        )

    if not names:
        names = ["主角", "关键人物"]
    roles = ["主角", "对手", "盟友", "关键配角", "次要人物", "线索人物", "旁观者", "引路人"]
    characters = [
        _character_card(n, roles[min(i, len(roles) - 1)], _seed(n, genre, i), genre, names)
        for i, n in enumerate(names[:6])
    ]

    scene_names: list[str] = []
    for kw, _kind in SCENE_KEYWORDS.items():
        if kw in (text or "") and kw not in scene_names:
            scene_names.append(kw)
        if len(scene_names) >= 3:
            break
    scene_names = scene_names or [f"{title or '故事'}·主场景"]
    scenes = [_scene_card(n, genre, _seed(n, genre, i)) for i, n in enumerate(scene_names)]

    props = [_prop_card(p, _seed(p, genre), genre, names[:3]) for p in ["旧钥匙", "录音笔"][: max(1, min(2, total))]]

    summary = summarize((text or "").replace("\n", " "), 140)
    return {
        "summary": summary,
        "chapters": chapters,
        "beats": beats,
        "characters": characters,
        "scenes": scenes,
        "props": props,
    }


def predict_candidates(context: dict, count: int = 3, novelty: int = 50) -> list[dict]:
    names = context.get("names") or ["主角", "关键人物"]
    lead = names[0]
    other = names[1] if len(names) > 1 else "关键人物"
    conflict = context.get("core_conflict") or context.get("genre") or "当前困局"
    used_tags = context.get("used_tags") or []
    genre = context.get("genre") or "都市"
    seed = _seed(conflict, novelty, lead, other, len(used_tags))

    templates = [
        {
            "key": "reveal",
            "title": f"信息揭露：{lead}发现被隐瞒的真相",
            "trigger_event": f"{lead}在一次看似平常的接触中，发现一份不该存在的记录，记录指向{other}一直在隐瞒的事。",
            "conflict_escalation": f"{lead}试探性追问，{other}先否认，随后用一个更大的谎言圆场；第三个节拍里，证据被摆到明面。",
            "motivation": f"{lead}一直怀疑事情另有隐情，这次终于抓住可验证的线头。",
            "cost": f"{lead}将失去对{other}的信任，也可能暴露自己曾经隐瞒的部分。",
            "impact": f"让第 {context.get('episode', 1) + 1} 集的信息差彻底翻转，打开新的对峙空间。",
            "payoff": "回收前文“监控缺失”或“旧物”的伏笔，同时埋下新的疑问。",
        },
        {
            "key": "reversal",
            "title": f"关系反转：{other}站到了{lead}的对立面",
            "trigger_event": f"在{conflict}的关键选择上，{other}没有站在{lead}这边，而是公开站到了对立面。",
            "conflict_escalation": f"两人先以沉默对峙，{other}亮出一件只有自己知道的旧事，{lead}被迫在众人面前表态。",
            "motivation": f"{other}并不想伤害{lead}，但{_pick(['自己的处境已经不允许再退', '有必须保护的人', '被更早的承诺绑住'], seed)}。",
            "cost": f"{lead}失去最后的盟友，必须独自承担{conflict}的后果。",
            "impact": "把两人的关系从同盟推向破裂，为后续和解或彻底决裂留下空间。",
            "payoff": "回收两人早期一次未兑现的承诺，并让旁观者重新评估立场。",
        },
        {
            "key": "price",
            "title": f"代价升级：为了保住{lead}最在意的东西，必须接受交易",
            "trigger_event": f"{other}提出一个看似温和的条件：只要{lead}交出{_pick(['一份旧记录', '一个名字', '一处地址'], seed)}，就能保住眼前的局面。",
            "conflict_escalation": f"{lead}先拒绝，对方随即拿出一个更小的让步试探；当{lead}松口，条件又加码到无法接受。",
            "motivation": f"{lead}害怕失去{_pick(['唯一能证明自己的东西', '重要之人', '好不容易稳住的局面'], seed)}，因此愿意冒险。",
            "cost": f"{lead}会失去{_pick(['最后的退路', '重要之人的信任', '对自己的评价'], seed)}，且代价不可逆。",
            "impact": "让主角第一次真正为选择付出代价，把冲突从外部压力转成内部撕裂。",
            "payoff": "回收前文关于“交易”或“旧账”的暗示。",
        },
        {
            "key": "visitor",
            "title": "意外来客：一个不该出现的人带来了新线索",
            "trigger_event": f"一个与旧事有关的人突然出现在{lead}面前，带着只有当事人知道的细节，直接指向{conflict}的源头。",
            "conflict_escalation": f"来客先只肯说一半，{other}的反应却证明两人早有联系；第三拍里，来客留下一个无法拒绝的期限。",
            "motivation": f"来客不是来帮忙的，而是来取回{_pick(['一件东西', '一个说法', '一个身份'], seed)}。",
            "cost": f"{lead}会因此暴露自己的位置，并欠下一个必须偿还的人情。",
            "impact": "引入新的变量，让原有的人物关系网被迫重新排位。",
            "payoff": "回收前文被忽略的路人或不合理细节，让它们获得新的解释。",
        },
        {
            "key": "olddebt",
            "title": "旧账回收：三年前的选择被人重新翻出",
            "trigger_event": f"前文中被刻意淡化的“{_pick(['那把钥匙', '那次缺席', '那张照片', '那句没有说完的话'], seed)}”被人当众提起，{lead}不得不面对三年前的选择。",
            "conflict_escalation": f"提旧账的人先给出台阶，{lead}否认；对方随后拿出物证，第三拍里{other}被迫站队。",
            "motivation": f"{lead}一直相信只要不提，旧事就会过去；这次退无可退。",
            "cost": f"{lead}将失去{_pick(['苦心维持的名声', '重要之人的信任', '解释自己的机会'], seed)}。",
            "impact": "把过去与现在扣在一起，让当前冲突获得更深的动机层。",
            "payoff": "完成一次明确的前后呼应，并改变观众对主角的判断。",
        },
    ]

    n = max(3, min(5, int(count or 3)))
    used_penalty = 6 if used_tags else 0
    results = []
    for k in range(n):
        t = templates[(seed + k) % len(templates)]
        score = _clamp(50 + round((novelty - 50) * 0.2) + (k * 3) - used_penalty + (seed % 7), 35, 95)
        if novelty >= 70:
            risk = "新颖度偏高：可能偏离类型惯例，需确认设定自洽。"
        elif novelty <= 30:
            risk = "新颖度偏低：稳妥但可能与已用桥段重复。"
        else:
            risk = "结构与类型惯例基本平衡，注意与已用桥段比对。"
        if used_tags:
            risk += f" 已使用标签：{'、'.join(used_tags[:4])}。"
        item = {k2: v for k2, v in t.items() if k2 != "key"}
        item["score"] = score
        item["risk"] = risk
        results.append(item)
    results.sort(key=lambda x: x["score"], reverse=True)
    return results


def generate_characters(context: dict, count: int = 0) -> list[dict]:
    genre = context.get("genre") or "都市"
    existing = set(context.get("existing_names") or [])
    pool = ["沈砚", "顾晚", "陈默", "陆沉", "苏晚", "顾行舟", "白露", "周烬", "秦念", "江辞", "温言", "程野"]
    candidates = [n for n in pool if n not in existing]
    if not candidates:
        candidates = [f"新角色{i + 1}" for i in range(5)]
    roles = ["主角", "对手", "盟友", "关键配角"]
    n = count or min(3, len(candidates))
    names = candidates[:n]
    return [
        _character_card(nm, roles[min(i, len(roles) - 1)], _seed(nm, genre, i), genre, names)
        for i, nm in enumerate(names)
    ]


def generate_scenes(context: dict, count: int = 0) -> list[dict]:
    genre = context.get("genre") or "都市"
    title = context.get("title") or "故事"
    existing = [s.get("name") for s in context.get("existing_scenes", []) if s.get("name")]
    base_names = context.get("scene_names") or [
        f"{title}·主场景", f"{title}·第二场景", f"{title}·第三场景", f"{title}·第四场景"
    ]
    names = [n for n in base_names if n not in existing]
    if not names:
        names = [f"{title}·场景{i}" for i in range(len(existing) + 1, len(existing) + 6)]
    n = count or min(2, len(names))
    return [
        _scene_card(nm, genre, _seed(nm, genre, i), context.get("chapter_id"))
        for i, nm in enumerate(names[:n])
    ]


def generate_props(context: dict, count: int = 0) -> list[dict]:
    genre = context.get("genre") or "都市"
    names = context.get("names") or ["主角"]
    base = ["旧钥匙", "录音笔", "旧照片", "信封", "病历本", "车票", "怀表", "奖章"]
    existing = set(context.get("existing_names") or [])
    pool = [p for p in base if p not in existing] or base
    n = count or 2
    return [_prop_card(p, _seed(p, genre), genre, names[:3]) for p in pool[:n]]


def _style_prompt(art_style: str) -> str:
    params = ART_STYLES.get(art_style, ART_STYLES["写实电影感"])
    return "，".join(params)


def generate_shots(context: dict, count: int = 6) -> list[dict]:
    scene = context.get("scene") or {}
    elements = scene.get("elements") or {}
    scene_name = scene.get("name") or "主场景"
    characters = context.get("names") or ["主角"]
    lead = characters[0]
    other = characters[1] if len(characters) > 1 else "对手"
    art_style = context.get("art_style") or "写实电影感"
    ep = int(context.get("episode", 1))
    seed = _seed(scene_name, art_style, lead, ep)

    sizes = ["远景", "全景", "中景", "近景", "特写", "大特写"]
    angles = ["平视", "俯拍", "仰拍", "过肩", "主观视角"]
    moves = ["固定", "缓推", "缓拉", "横摇", "跟移", "升降"]
    lenses = ["广角 24mm", "标准 35mm", "中长焦 50mm", "中长焦 85mm"]
    comps = ["三分构图", "对称构图", "框中框", "引导线构图"]
    actions = [
        f"{lead}停在门口，视线落在门把手，迟疑半拍才伸手。",
        f"{lead}与{other}隔着一步距离对视，谁都没有先开口。",
        f"{lead}低头看见地上的痕迹，呼吸明显变浅。",
        f"{other}把一件东西推到桌面中央，手指没有立刻收回。",
        f"{lead}转身看向光源，侧脸被阴影切出一道边。",
        f"镜头从空处落到{lead}的手上，手部动作暴露情绪。",
    ]
    dialogue = ["（无）", "“你到底还瞒了我什么？”", "“有些事，知道了就回不去了。”", "（停顿）", "“给我一个理由。”", "（无）"]
    n = max(1, min(12, count or 6))
    shots = []
    duration_cycle = [3, 4, 2, 5, 3, 6]
    for i in range(n):
        ss = seed + i * 7
        shot = {
            "order_index": i,
            "shot_no": f"S{scene.get('id', 1):02d}-{i + 1:02d}",
            "duration": duration_cycle[i % len(duration_cycle)],
            "shot_size": sizes[(seed // 7 + i) % len(sizes)],
            "camera_angle": angles[(seed // 11 + i) % len(angles)],
            "movement": moves[(seed // 13 + i) % len(moves)],
            "lens": lenses[(seed // 17 + i) % len(lenses)],
            "depth": _pick(["深焦", "浅焦，焦点在人物眼睛", "浅焦，焦点由手转到脸"], ss),
            "lighting": f"{elements.get('光源', '自然光')}；色温与色彩基调遵循“{elements.get('色彩基调', '中性')}”。",
            "composition": comps[(seed // 19 + i) % len(comps)],
            "description": actions[i % len(actions)],
            "dialogue": dialogue[i % len(dialogue)],
            "sfx": elements.get("声音", "环境底噪"),
            "prompt_positive": (
                f"{art_style}风格，{scene_name}，{elements.get('时间与天气', '')}，"
                f"{actions[i % len(actions)]}，{sizes[(seed // 7 + i) % len(sizes)]}，"
                f"{elements.get('光源', '')}，{_style_prompt(art_style)}，电影分镜，高细节"
            ),
            "prompt_negative": "低清晰度，多余手指，肢体畸形，文字水印，过曝，构图混乱",
        }
        shots.append(shot)
    return shots


def reconstruct(text: str, mode: str = "structure_reuse", instruction: str = "", title: str = "") -> dict:
    labels = {
        "structure_reuse": "结构复用",
        "conflict_swap": "冲突替换",
        "relation_reorder": "关系重排",
    }
    chapters = split_chapters(text or "")
    names = extract_names(text or "")
    lead = names[0] if names else "主角"
    other = names[1] if len(names) > 1 else "对手"
    seed = _seed(text, mode, instruction)

    if mode == "conflict_swap":
        premise = f"保留{lead}与{other}的关系骨架，把核心冲突替换为“{_pick(['身份隐瞒', '旧案追责', '利益分配失衡', '记忆错位'], seed)}”，让同一组事件产生不同后果。"
    elif mode == "relation_reorder":
        premise = f"不改变事件顺序，只重新分配{lead}与{other}的信息差与立场，使原本的盟友变成局中的变量。"
    else:
        premise = f"保留原作的情节点顺序与功能位，把人物、时代与场景整体替换，生成结构相同、表层不同的新故事。"
    if instruction:
        premise += f" 补充限定：{instruction}"

    outline = []
    total = len(chapters)
    for i, (ctitle, body) in enumerate(chapters):
        tag = _tag_for(i, total)
        first = (split_sentences(body) or [ctitle])[0]
        outline.append(
            {
                "chapter": i + 1,
                "function_tag": tag,
                "summary": f"以“{first[:36]}”为核心事件的新版本，人物与场景已替换，功能位保持不变。",
            }
        )
    new_title = f"《{title or '新作'}·{labels.get(mode, '重构')}》"
    beats = predict_candidates(
        {
            "names": names or ["主角", "对手"],
            "core_conflict": premise,
            "genre": "重构",
            "used_tags": [o["function_tag"] for o in outline][:4],
        },
        count=3,
        novelty=60,
    )
    return {
        "mode": mode,
        "mode_label": labels.get(mode, mode),
        "new_title": new_title,
        "logline": premise,
        "character_map": [
            {"from": n, "to": f"新角色{i + 1}", "role": "主角" if i == 0 else "关键人物"} for i, n in enumerate(names[:4])
        ] or [{"from": "原作人物", "to": "新角色", "role": "主角"}],
        "outline": outline,
        "beats": beats,
        "similarity": round(0.35 + (seed % 30) / 100, 2),
        "copyright_note": "本结果只复用结构与功能位，不复制原文表达；入库素材须为公版、已授权或团队自有作品，发布前请人工确认。",
        "engine": "local",
    }


def _names_from_context(context: dict) -> list[str]:
    beat = context.get("beat") or {}
    names = [
        str(c.get("name")).strip()
        for c in (context.get("characters") or [])
        if str(c.get("name") or "").strip()
    ]
    if not names:
        names = extract_names(
            " ".join(str(beat.get(k, "")) for k in ("title", "trigger_event", "conflict_escalation", "motivation"))
        )
    if not names:
        names = ["主角", "对手"]
    elif len(names) == 1:
        names = names + ["对手"]
    return names


def _body_fillers(context: dict, seed: int) -> list[str]:
    beat = context.get("beat") or {}
    project = context.get("project") or {}
    names = _names_from_context(context)
    lead, other = names[0], names[1]
    scenes = context.get("scenes") or []
    scene = scenes[0] if scenes else {}
    sname = scene.get("name") or f"{project.get('genre') or '都市'}的街角"
    elems = scene.get("elements") or {}
    weather = elems.get("时间与天气") or _pick(["夜色压在窗外", "风从门缝里钻进来", "空气里带着潮气", "光线昏沉"], seed)
    light = elems.get("光源") or _pick(["一盏灯在头顶轻轻晃着", "冷白的光落在地面", "远处的招牌一闪一闪"], seed)
    sound = elems.get("声音") or _pick(["远处传来模糊的声响", "四周安静得能听见呼吸", "雨声断断续续"], seed)
    dlg1 = _pick(["事情到了这一步，已经不由你说了算。", "这件事，你还要瞒多久？", "你确定自己扛得住接下来的后果吗？"], seed)
    dlg2 = _pick(["我没有想瞒你，只是现在说还太早。", "你要的答案，我早就给过了。", "如果你一定要听真话，那就别后悔。"], seed + 1)
    return [
        f"{lead}没有立刻接话。{weather}，{light}，{sound}，把这一刻拉得很长。",
        f"{other}往后退了半步，又停住。这个细微的动作落在{lead}眼里，比任何解释都更清楚。",
        f"“{dlg1}”{lead}终于开口，声音比预想中平静。{other}抬眼看他，像在确认这句话到底有几分是真。",
        f"屋里安静了几秒。{lead}想起之前那些被忽略的细节，它们一件件浮上来，拼成完整的轮廓。",
        f"{lead}的手停在半空，随后慢慢收紧。既然已经走到这一步，他只剩一个选择——把话说到底，把真相摆到明面上。",
        f"“{dlg2}”{other}回应，语气里带着一丝试探。{lead}没有避开，反而向前一步，把两个人的距离重新拉近。",
        f"窗外光影晃了一下，{sname}又恢复了安静。可谁都知道，从这一刻起，事情已经不一样了。",
        f"{lead}深吸一口气，把心里翻涌的情绪压下去。他清楚，接下来每一个决定，都会把局面推向无法回头的方向。",
    ]


def write_body(context: dict, min_chars: int = 400) -> str:
    """根据已锁定的事件点生成一段可读的剧本正文，并保证不少于 min_chars 字。"""
    beat = context.get("beat") or {}
    project = context.get("project") or {}
    names = _names_from_context(context)
    lead, other = names[0], names[1]
    chars = context.get("characters") or []
    scenes = context.get("scenes") or []
    scene = scenes[0] if scenes else {}
    sname = scene.get("name") or f"{project.get('genre') or '都市'}的街角"
    elems = scene.get("elements") or {}
    title = (beat.get("title") or "这一幕").strip()
    trigger = (beat.get("trigger_event") or "").strip()
    escalation = (beat.get("conflict_escalation") or "").strip()
    motivation = (beat.get("motivation") or "").strip()
    cost = (beat.get("cost") or "").strip()
    impact = (beat.get("impact") or "").strip()
    payoff = (beat.get("payoff") or "").strip()
    seed = _seed(title, trigger, lead, other, sname, len(chars))
    weather = elems.get("时间与天气") or _pick(["暮色慢慢沉下来", "天色阴沉", "夜已经很深了"], seed)
    light = elems.get("光源") or _pick(["一盏灯在头顶轻轻晃着", "昏黄的光落在地面", "远处的霓虹忽明忽暗"], seed)
    sound = elems.get("声音") or _pick(["远处传来模糊的声响", "四周安静得能听见呼吸", "风从门缝里钻进来"], seed)
    lead_char = chars[0] if chars else {}
    other_char = chars[1] if len(chars) > 1 else {}
    lead_exp = (lead_char.get("expression") or "").strip()
    lead_lang = (lead_char.get("body_language") or "").strip()
    other_exp = (other_char.get("expression") or "").strip()

    paras = [
        f"{weather}，{sname}里只剩下一个人的呼吸声。{light}，{sound}，像是有什么事情正在悄悄逼近。",
        trigger or f"一件意料之外的事突然找上{lead}，把原本平静的节奏彻底打乱。",
        f"{lead + lead_exp if lead_exp else lead + '没有马上开口'}。{lead_lang or '手指不自觉地收紧，又很快松开'}。"
        f"{other}就站在对面，{other_exp + '，' if other_exp else ''}两人之间隔着几步的距离，谁都没有先让开。",
        f"“{_pick(['事情到了这一步，已经不由你说了算。', '这件事，你还要瞒多久？', '你确定自己扛得住接下来的后果吗？'], seed)}”"
        f"{lead}把话说出口，声音压得很低，却字字清楚。{other}沉默了一瞬，才缓缓抬起眼。",
    ]
    for part in (escalation, motivation, cost, impact, payoff):
        if part:
            paras.append(part)
    core = "\n\n".join(paras)
    hook = f"{sname}外忽然传来一声轻响，{lead}抬头看过去——这件事，还没有结束。"
    fillers = _body_fillers(context, seed)
    text = core
    i = 0
    while len(text) + len(hook) + 2 < min_chars and i < 200:
        text = text + "\n\n" + fillers[i % len(fillers)]
        i += 1
    return text + "\n\n" + hook


def extend_body(body: str, context: dict, min_chars: int = 400) -> str:
    """大模型正文不足 min_chars 字时，用本地段落补齐到要求字数。"""
    body = (body or "").strip()
    if len(body) >= min_chars:
        return body
    seed = _seed(body, (context.get("beat") or {}).get("title", ""))
    fillers = _body_fillers(context, seed)
    names = _names_from_context(context)
    lead = names[0]
    tail = f"屋子里的安静持续了很久，{lead}知道，下一场风波已经在路上了。"
    text = body
    i = 0
    while len(text) < min_chars and i < 200:
        text = text + "\n\n" + fillers[i % len(fillers)]
        i += 1
    if len(text) < min_chars:
        text = text + "\n\n" + tail
    return text

