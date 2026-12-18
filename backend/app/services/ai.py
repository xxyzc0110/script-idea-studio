"""AI 能力编排：优先调用大模型，失败或未配置时回退本地规则引擎。"""
from __future__ import annotations

from . import local_engine
from .llm import chat_json, llm_available
from .prompts import build_messages


def _first_list(data: dict, keys: list[str]) -> list:
    for k in keys:
        v = data.get(k)
        if isinstance(v, list) and v:
            return v
    if isinstance(data.get("items"), list) and data["items"]:
        return data["items"]
    return []


async def decompose(text: str, title: str = "", known_names: list[str] | None = None, genre: str = "都市"):
    if llm_available():
        try:
            data = await chat_json(
                *build_messages(
                    "decompose",
                    {"text": text[:30000], "title": title, "known_names": known_names or []},
                )
            )
            if data.get("chapters") and data.get("beats"):
                data.setdefault("characters", [])
                data.setdefault("scenes", [])
                data.setdefault("props", [])
                data.setdefault("summary", local_engine.summarize(text, 140))
                return data, "llm"
        except Exception:
            pass
    return local_engine.decompose(text, title=title, known_names=known_names, genre=genre), "local"


async def predict(context: dict, count: int = 3, novelty: int = 50):
    if llm_available():
        try:
            data = await chat_json(
                *build_messages(
                    "predict",
                    {
                        "count": count,
                        "novelty": novelty,
                        "core_conflict": context.get("core_conflict", ""),
                        "constraints": context.get("constraints", ""),
                        "genre": context.get("genre", ""),
                        "episode": context.get("episode", 1),
                        "names": context.get("names", []),
                        "recent_summaries": context.get("recent_summaries", []),
                        "character_states": context.get("character_states", []),
                        "open_payoffs": context.get("open_payoffs", []),
                        "used_tags": context.get("used_tags", []),
                        "extra_context": context.get("extra_context", ""),
                    },
                )
            )
            cands = _first_list(data, ["candidates"])
            if cands:
                for c in cands:
                    c["cost"] = c.get("cost") or "未写明代价（低分）"
                    c.setdefault("score", 60)
                return cands, "llm"
        except Exception:
            pass
    return local_engine.predict_candidates(context, count=count, novelty=novelty), "local"


async def write_body(context: dict, min_chars: int = 400):
    """根据事件点生成正文，保证不少于 min_chars 字；优先大模型，失败回退本地引擎。"""
    if llm_available():
        try:
            data = await chat_json(*build_messages("body", context))
            body = (data.get("body") or data.get("content") or "").strip()
            if body:
                if len(body) < min_chars:
                    body = local_engine.extend_body(body, context, min_chars)
                return body, "llm"
        except Exception:
            pass
    return local_engine.write_body(context, min_chars=min_chars), "local"


async def generate_characters(context: dict, count: int = 0):
    n = count or len(context.get("names") or []) or 3
    if llm_available():
        try:
            data = await chat_json(*build_messages("characters", {**context, "count": n}))
            items = _first_list(data, ["characters"])
            if items:
                return items, "llm"
        except Exception:
            pass
    return local_engine.generate_characters(context, count=count), "local"


async def generate_scenes(context: dict, count: int = 0):
    n = count or 2
    if llm_available():
        try:
            data = await chat_json(*build_messages("scenes", {**context, "count": n}))
            items = _first_list(data, ["scenes"])
            if items:
                return items, "llm"
        except Exception:
            pass
    return local_engine.generate_scenes(context, count=count), "local"


async def generate_props(context: dict, count: int = 0):
    n = count or 2
    if llm_available():
        try:
            data = await chat_json(*build_messages("props", {**context, "count": n}))
            items = _first_list(data, ["props"])
            if items:
                return items, "llm"
        except Exception:
            pass
    return local_engine.generate_props(context, count=count), "local"


async def generate_shots(context: dict, count: int = 6):
    n = count or 6
    if llm_available():
        try:
            data = await chat_json(*build_messages("shots", {**context, "count": n}))
            items = _first_list(data, ["shots"])
            if items:
                return items, "llm"
        except Exception:
            pass
    return local_engine.generate_shots(context, count=count), "local"


async def reconstruct(text: str, mode: str, instruction: str = "", title: str = ""):
    if llm_available():
        try:
            data = await chat_json(
                *build_messages(
                    "reconstruct",
                    {"text": text, "mode": mode, "instruction": instruction, "title": title},
                )
            )
            if data.get("outline"):
                data.setdefault("beats", [])
                data.setdefault("character_map", [])
                data.setdefault("similarity", 0.5)
                data.setdefault("copyright_note", "仅复用结构与功能位，发布前请人工确认版权。")
                data["mode"] = mode
                data["mode_label"] = local_engine.reconstruct(text, mode, instruction, title)["mode_label"]
                data["engine"] = "llm"
                return data, "llm"
        except Exception:
            pass
    return local_engine.reconstruct(text, mode=mode, instruction=instruction, title=title), "local"

