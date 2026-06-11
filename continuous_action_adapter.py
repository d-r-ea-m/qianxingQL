from __future__ import annotations

from dataclasses import dataclass

from rule_utils import clip


@dataclass(frozen=True)
class ContinuousActionConfig:
    residual_steer_scale: float = 0.30
    lane_change_steer_scale: float = 0.55
    steer_deadzone: float = 0.04
    steer_rate_limit: float = 0.18
    acc_rate_limit: float = 0.75
    steer_filter_alpha: float = 0.55
    acc_filter_alpha: float = 0.40


def _rate_limit(target: float, previous: float, limit: float) -> float:
    return clip(target, previous - limit, previous + limit)


def _low_pass(previous: float, target: float, alpha: float) -> float:
    return alpha * previous + (1.0 - alpha) * target


def adapt_continuous_action(
    *,
    raw_action: tuple[float, float],
    previous_action: tuple[float, float],
    base_steer: float,
    front_blocked: bool,
    max_ste_wheel: float,
    max_lon_acc: float,
    config: ContinuousActionConfig | None = None,
) -> tuple[float, float]:
    cfg = config or ContinuousActionConfig()
    raw_steer, raw_acc = raw_action
    prev_steer, prev_acc = previous_action
    if abs(raw_steer) < cfg.steer_deadzone:
        raw_steer = 0.0
    steer_scale = cfg.lane_change_steer_scale if front_blocked else cfg.residual_steer_scale
    target_steer = base_steer + raw_steer * steer_scale * max(max_ste_wheel, 1e-6)
    target_acc = raw_acc * max(max_lon_acc, 1e-6)
    target_steer = clip(target_steer, -max_ste_wheel, max_ste_wheel)
    target_acc = clip(target_acc, -max_lon_acc, max_lon_acc)
    target_steer = _rate_limit(target_steer, prev_steer, cfg.steer_rate_limit)
    target_acc = _rate_limit(target_acc, prev_acc, cfg.acc_rate_limit)
    steer = _low_pass(prev_steer, target_steer, cfg.steer_filter_alpha)
    acc = _low_pass(prev_acc, target_acc, cfg.acc_filter_alpha)
    return (
        clip(steer, -max_ste_wheel, max_ste_wheel),
        clip(acc, -max_lon_acc, max_lon_acc),
    )
