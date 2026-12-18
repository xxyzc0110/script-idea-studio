from typing import Any, Optional

from pydantic import BaseModel, Field


class ProjectCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    genre: str = "都市"
    episode_count: int = 1
    episode_minutes: int = 3
    art_style: str = "写实电影感"
    synopsis: str = ""
    novelty: int = 50


class ProjectUpdate(BaseModel):
    title: Optional[str] = None
    genre: Optional[str] = None
    episode_count: Optional[int] = None
    episode_minutes: Optional[int] = None
    art_style: Optional[str] = None
    synopsis: Optional[str] = None
    novelty: Optional[int] = None


class MaterialCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    content: str = ""
    format: str = "txt"
    copyright_source: str = "team"


class MaterialTextUpdate(BaseModel):
    content: Optional[str] = None
    name: Optional[str] = None
    copyright_source: Optional[str] = None


class PredictionRequest(BaseModel):
    anchor_beat_id: Optional[int] = None
    core_conflict: str = ""
    constraints: str = ""
    novelty: int = 50
    count: int = 3
    extra_context: str = ""


class ChooseRequest(BaseModel):
    candidate_index: int = 0


class ReconstructRequest(BaseModel):
    mode: str = "structure_reuse"
    instruction: str = ""


class CharacterPayload(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    alias: str = ""
    role: str = ""
    age: str = ""
    appearance: str = ""
    expression: str = ""
    body_language: str = ""
    physical: str = ""
    psychology: str = ""
    arc: Optional[list[Any]] = None
    relations: Optional[list[Any]] = None
    snapshot: Optional[dict[str, Any]] = None


class CharacterUpdate(BaseModel):
    name: Optional[str] = None
    alias: Optional[str] = None
    role: Optional[str] = None
    age: Optional[str] = None
    appearance: Optional[str] = None
    expression: Optional[str] = None
    body_language: Optional[str] = None
    physical: Optional[str] = None
    psychology: Optional[str] = None
    arc: Optional[list[Any]] = None
    relations: Optional[list[Any]] = None
    snapshot: Optional[dict[str, Any]] = None


class ScenePayload(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    chapter_id: Optional[int] = None
    tags: list[str] = Field(default_factory=list)
    elements: dict[str, Any] = Field(default_factory=dict)
    variants: list[Any] = Field(default_factory=list)
    is_library: bool = False


class SceneUpdate(BaseModel):
    name: Optional[str] = None
    chapter_id: Optional[int] = None
    tags: Optional[list[str]] = None
    elements: Optional[dict[str, Any]] = None
    variants: Optional[list[Any]] = None
    is_library: Optional[bool] = None


class PropPayload(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    alias: str = ""
    appearance: str = ""
    material_size: str = ""
    function: str = ""
    narrative_role: str = "线索"
    first_appearance: str = ""
    state_sequence: list[Any] = Field(default_factory=list)
    related_characters: list[Any] = Field(default_factory=list)


class PropUpdate(BaseModel):
    name: Optional[str] = None
    alias: Optional[str] = None
    appearance: Optional[str] = None
    material_size: Optional[str] = None
    function: Optional[str] = None
    narrative_role: Optional[str] = None
    first_appearance: Optional[str] = None
    state_sequence: Optional[list[Any]] = None
    related_characters: Optional[list[Any]] = None


class ShotUpdate(BaseModel):
    scene_id: Optional[int] = None
    shot_no: Optional[str] = None
    duration: Optional[float] = None
    shot_size: Optional[str] = None
    camera_angle: Optional[str] = None
    movement: Optional[str] = None
    lens: Optional[str] = None
    depth: Optional[str] = None
    lighting: Optional[str] = None
    composition: Optional[str] = None
    description: Optional[str] = None
    dialogue: Optional[str] = None
    sfx: Optional[str] = None
    prompt_positive: Optional[str] = None
    prompt_negative: Optional[str] = None


class GenerateRequest(BaseModel):
    instruction: str = ""
    count: int = 0
    scene_id: Optional[int] = None
    beat_id: Optional[int] = None


class VersionRequest(BaseModel):
    label: str = ""


class BeatPayload(BaseModel):
    chapter_id: Optional[int] = None
    function_tag: str = "日常铺垫"
    title: str = ""
    trigger_event: str = ""
    conflict_escalation: str = ""
    motivation: str = ""
    cost: str = ""
    impact: str = ""
    payoff: str = ""
    score: int = 0
    risk: str = ""
    body: str = ""
    source_type: str = "manual"


class BeatUpdate(BaseModel):
    chapter_id: Optional[int] = None
    function_tag: Optional[str] = None
    title: Optional[str] = None
    trigger_event: Optional[str] = None
    conflict_escalation: Optional[str] = None
    motivation: Optional[str] = None
    cost: Optional[str] = None
    impact: Optional[str] = None
    payoff: Optional[str] = None
    score: Optional[int] = None
    risk: Optional[str] = None
    body: Optional[str] = None
    status: Optional[str] = None


class PromptGroupPayload(BaseModel):
    kind: str = Field(pattern="^(scene|character)$")
    name: str = Field(min_length=1, max_length=200)
    summary: str = Field(default="", max_length=500)
    prompt: str = Field(min_length=1)
    negative: str = ""
    pair_desc: str = ""
