import json

SYSTEM = (
    "你是短剧与漫剧行业的资深策划、编剧和分镜师。你熟悉剧作结构、人物表演和镜头语言。"
    "你必须只输出合法 JSON，不要输出 Markdown 代码块、解释或额外文字。"
    "所有字段都要写成可直接交给演员、美术、分镜师执行的描述，避免空泛的形容词。"
)


def _dump(payload: dict) -> str:
    return json.dumps(payload, ensure_ascii=False, indent=2)


def build_messages(kind: str, payload: dict) -> tuple[str, str]:
    if kind == "decompose":
        return SYSTEM, f"""请把下面的素材做结构化拆解，返回如下 JSON：
{{
  "summary": "整体摘要",
  "chapters": [{{"title": "章节标题", "summary": "章节摘要", "time_span": "时间跨度", "main_event": "主要事件", "content": "该章原文"}}],
  "beats": [{{"function_tag": "开场钩子|日常铺垫|激励事件|第一次转折|中点|危机|高潮|收束|悬念钩子", "title": "情节点标题", "trigger_event": "可拍可演的具体事件", "conflict_escalation": "冲突如何升级", "motivation": "人物动机", "cost": "代价", "impact": "后续影响", "payoff": "伏笔动作", "score": 80, "risk": "风险"}}],
  "characters": [{{"name": "姓名", "role": "主角|对手|盟友|配角", "age": "年龄感", "appearance": "形容描述", "expression": "神态", "body_language": "肢体", "physical": "体感", "psychology": "心理感受", "arc": [{{"stage": "起点|转折点|终点", "state": "状态"}}], "relations": [{{"target": "对方", "relation": "关系", "info_gap": "信息差"}}], "snapshot": {{"episode": 1, "location": "位置", "known": "已知信息", "body": "身体状态", "emotion": "情绪"}}}}],
  "scenes": [{{"name": "场景名", "tags": ["室内", "悬疑"], "elements": {{"空间尺度": "", "时间与天气": "", "光源": "", "材质与陈设": "", "声音": "", "气味与温度": "", "色彩基调": "", "可拍性提示": ""}}, "variants": [{{"name": "变体名", "overrides": {{}}}}]}}],
  "props": [{{"name": "道具名", "alias": "别称", "appearance": "外观", "material_size": "材质与尺寸", "function": "功能用途", "narrative_role": "线索|信物|武器|干扰项", "first_appearance": "首次出现位置", "state_sequence": [{{"at": "阶段", "state": "状态"}}], "related_characters": ["人物"]}}]
}}
要求：chapters 保留原文切分；每个 chapter 对应至少一个 beat；function_tag 做合理分布。
素材标题：{payload.get('title', '')}
已知人物：{payload.get('known_names', [])}
素材内容：
{payload.get('text', '')}"""

    if kind == "predict":
        return SYSTEM, f"""根据上下文推演 {payload.get('count', 3)} 条候选剧情走向，返回：
{{"candidates": [{{"title": "走向标题", "trigger_event": "触发事件", "conflict_escalation": "冲突升级方式", "motivation": "人物动机", "cost": "代价（必填，写清谁失去什么）", "impact": "后续影响", "payoff": "伏笔动作", "score": 0-100, "risk": "风险与重复度提示"}}]}}
要求：每条都要有明确代价；走向之间差异足够大；遵守限定条件；结合已用桥段避免相似。
上下文：
{_dump(payload)}"""

    if kind == "characters":
        return SYSTEM, f"""根据项目上下文生成 {payload.get('count', 3)} 个人物卡，返回：
{{"characters": [{{"name": "姓名", "role": "主角|对手|盟友|配角", "age": "年龄感", "appearance": "形容描述：外形、年龄感、体型、气质、常穿服饰与配色", "expression": "神态：常态表情基线与被触发时的微表情", "body_language": "肢体：习惯动作、站坐姿态、走路方式、手部小动作", "physical": "体感：疲惫、疼痛、冷热、呼吸节奏、体力", "psychology": "心理感受：动机、隐藏需求、不愿说出口的部分", "arc": [{{"stage": "起点|转折点|终点", "state": "状态"}}], "relations": [{{"target": "对方", "relation": "关系", "info_gap": "信息差"}}], "snapshot": {{"episode": 1, "location": "位置", "known": "已知信息", "body": "身体状态", "emotion": "情绪"}}}}]}}
上下文：
{_dump(payload)}"""

    if kind == "scenes":
        return SYSTEM, f"""根据上下文生成 {payload.get('count', 2)} 个场景卡，返回：
{{"scenes": [{{"name": "场景名", "tags": ["类型", "时代", "氛围", "拍摄难度"], "elements": {{"空间尺度": "决定景别与调度", "时间与天气": "决定光线与人物状态", "光源": "光位、色温", "材质与陈设": "质感与线索埋点", "声音": "环境声场", "气味与温度": "演员体感依据", "色彩基调": "画风与调色方向", "可拍性提示": "实拍或生成的实现方式"}}, "variants": [{{"name": "状态变体名", "overrides": {{"要素名": "变化后的值"}}}}]}}]}}
要求：场景要与当前人物、事件匹配，可直接用于分镜。
上下文：
{_dump(payload)}"""

    if kind == "props":
        return SYSTEM, f"""根据上下文生成 {payload.get('count', 2)} 个道具卡，返回：
{{"props": [{{"name": "道具名", "alias": "别称", "appearance": "外观描述", "material_size": "材质与尺寸", "function": "功能用途", "narrative_role": "线索|信物|武器|干扰项", "first_appearance": "首次出现位置", "state_sequence": [{{"at": "阶段", "state": "状态变化"}}], "related_characters": ["人物"]}}]}}
要求：每件道具都要承担叙事功能，说明它如何推动剧情。
上下文：
{_dump(payload)}"""

    if kind == "shots":
        return SYSTEM, f"""根据场景、人物、道具生成 {payload.get('count', 6)} 个分镜，返回：
{{"shots": [{{"shot_no": "S01-01", "duration": 3, "shot_size": "远景|全景|中景|近景|特写|大特写", "camera_angle": "平视|俯拍|仰拍|过肩|主观视角", "movement": "固定|推|拉|摇|移|跟|升降", "lens": "广角 24mm|标准 35mm|中长焦 50mm|中长焦 85mm", "depth": "深焦|浅焦及焦点转移", "lighting": "光位、光比、色温", "composition": "三分|对称|框中框|引导线", "description": "画面里发生什么，动作起点与落点", "dialogue": "本镜台词", "sfx": "音效", "prompt_positive": "正向提示词，包含画风关键参数", "prompt_negative": "负向提示词"}}]}}
要求：同一场景保持轴线一致；情绪转折优先用景别变化；台词密集处减少运镜；单镜 2-6 秒。
上下文：
{_dump(payload)}"""

    if kind == "body":
        beat = payload.get("beat", {})
        return SYSTEM, f"""根据项目上下文与已锁定的剧情事件点，写出这个事件点对应的剧本正文，返回 JSON：
{{"body": "正文内容"}}
写作要求：
1. 正文用简体中文，不少于 500 字（硬性要求：绝对不能少于 400 字）；
2. 从事件点的触发事件入戏，把冲突升级、人物动机、代价、后续影响和伏笔动作落到具体的动作、神态、对白与环境细节里，不要写成要点罗列或分镜表；
3. 必须使用上下文中已有人物的姓名和已有场景，不新增突兀设定；人物说话要符合其动机与当前处境；
4. 只输出连续的小说化剧本正文，可含少量对白，不要写标题、小标题、编号、解释或 Markdown；
5. 结尾停在事件点完成、并引出下一件事的钩子上；
6. 不要复述事件点字段名，直接写正文。
事件点：
{_dump(beat)}
上下文：
{_dump({k: v for k, v in payload.items() if k != "beat"})}"""

    if kind == "reconstruct":
        return SYSTEM, f"""对素材做结构层重构（只复用结构与模式，不复制原文表述），返回：
{{"new_title": "新标题", "logline": "一句话故事", "character_map": [{{"from": "原人物", "to": "新角色", "role": "角色功能"}}], "outline": [{{"chapter": 1, "function_tag": "功能标签", "summary": "新版本概要"}}], "beats": [{{"title": "走向标题", "trigger_event": "", "conflict_escalation": "", "motivation": "", "cost": "", "impact": "", "payoff": "", "score": 80, "risk": ""}}], "similarity": 0.0, "copyright_note": "版权提示"}}
重构方式：{payload.get('mode')}；补充要求：{payload.get('instruction', '')}
素材：
{payload.get('text', '')}"""

    raise ValueError(f"unknown prompt kind: {kind}")
