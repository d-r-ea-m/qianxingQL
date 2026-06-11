from __future__ import annotations

from collections import deque
import math
from typing import Any

import numpy as np

from rule_utils import clip


def build_continuous_observation(
    info: dict[str, Any],
    *,
    lane_width: float,
    max_speed: float,
    action_history: deque[tuple[float, float]] | list[tuple[float, float]],
) -> np.ndarray:
    history = list(reversed(list(action_history)))
    while len(history) < 3:
        history.append((0.0, 0.0))
    return np.array(
        [
            clip(float(info.get("speed", 0.0)) / 25.0, -2.0, 2.0),
            clip(float(info.get("lat_speed", 0.0)) / 8.0, -2.0, 2.0),
            clip(float(info.get("yaw_rate", 0.0)) / 1.0, -2.0, 2.0),
            clip(float(info.get("acc", 0.0)) / 5.0, -2.0, 2.0),
            clip(float(info.get("heading_error", 0.0)) / math.pi, -1.0, 1.0),
            clip(float(info.get("lane_offset", 0.0)) / lane_width, -2.0, 2.0),
            clip(float(info.get("forward_distance_from_start", 0.0)) / 300.0, -2.0, 3.0),
            clip(float(info.get("total_forward_progress", 0.0)) / 300.0, 0.0, 3.0),
            clip(float(info.get("left_boundary", 0.0)) / lane_width, 0.0, 3.0),
            clip(float(info.get("right_boundary", 0.0)) / lane_width, 0.0, 3.0),
            clip(float(info.get("front_gap", 100.0)) / 80.0, 0.0, 2.0),
            clip(float(info.get("front_ttc", 10.0)) / 10.0, 0.0, 2.0),
            clip(float(info.get("front_rel_speed", 0.0)) / 20.0, -2.0, 2.0),
            clip(float(info.get("left_gap", 100.0)) / 50.0, 0.0, 2.0),
            clip(float(info.get("left_ttc", 10.0)) / 10.0, 0.0, 2.0),
            clip(float(info.get("right_gap", 100.0)) / 50.0, 0.0, 2.0),
            clip(float(info.get("right_ttc", 10.0)) / 10.0, 0.0, 2.0),
            clip(float(info.get("speed", 0.0)) / max(max_speed, 0.1), 0.0, 2.0),
            history[0][0],
            history[0][1],
            history[1][0],
            history[1][1],
            history[2][0],
            history[2][1],
        ],
        dtype=np.float32,
    )
