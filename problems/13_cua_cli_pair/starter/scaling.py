"""Level 1: screenshot size limits and coordinate mapping.

The computer toolset does NOT downscale images for you; it rejects ones that
are too big. For the toolset models the limits are:
  - 2576 px on the long edge
  - 4784 visual tokens, where visual tokens = ceil(w / 28) * ceil(h / 28)
"""
from __future__ import annotations

MAX_LONG_EDGE = 2576
MAX_VISUAL_TOKENS = 4784
PATCH = 28


def visual_tokens(width: int, height: int) -> int:
    raise NotImplementedError


def get_scale_factor(width: int, height: int) -> float:
    """Largest factor <= 1.0 such that (int(w * s), int(h * s)) is within both limits."""
    raise NotImplementedError


def scaled_size(width: int, height: int) -> tuple[int, int]:
    raise NotImplementedError


def to_viewport(x: float, y: float, scale: float, dpr: float) -> tuple[float, float]:
    """Map a point in screenshot pixels (what Claude sees) to CSS pixels (what Playwright clicks).

    The screenshot was captured at device pixels (CSS * dpr) and then resized by `scale`.
    """
    raise NotImplementedError
