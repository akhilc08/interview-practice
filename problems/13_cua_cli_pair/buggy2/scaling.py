"""Screenshot size limits and coordinate mapping."""
from __future__ import annotations

import math

MAX_LONG_EDGE = 2576
MAX_VISUAL_TOKENS = 4784
PATCH = 28


def visual_tokens(width: int, height: int) -> int:
    return math.ceil(width / PATCH) * math.ceil(height / PATCH)


def get_scale_factor(width: int, height: int) -> float:
    scale = min(
        1.0,
        MAX_LONG_EDGE / max(width, height),
        math.sqrt(MAX_VISUAL_TOKENS * PATCH * PATCH / (width * height)),
    )
    while scale < 1.0 and visual_tokens(int(width * scale), int(height * scale)) > MAX_VISUAL_TOKENS:
        scale -= 0.001
    return scale


def scaled_size(width: int, height: int) -> tuple[int, int]:
    scale = get_scale_factor(width, height)
    return int(width * scale), int(height * scale)


def to_viewport(x: float, y: float, scale: float, dpr: float) -> tuple[float, float]:
    return x / scale / dpr, y / scale / dpr
