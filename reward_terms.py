from __future__ import annotations


def compute_centering_reward(
    lane_offset: float,
    heading_error: float,
    lane_weight: float,
    heading_weight: float,
) -> tuple[float, float]:
    centering_reward = lane_weight / (1.0 + 1.6 * lane_offset * lane_offset)
    heading_reward = heading_weight / (1.0 + 6.0 * heading_error * heading_error)
    return centering_reward, heading_reward


def compute_stability_penalty(
    lat_speed: float,
    yaw_rate: float,
    lat_speed_weight: float,
    yaw_rate_weight: float,
) -> float:
    return lat_speed_weight * abs(lat_speed) + yaw_rate_weight * abs(yaw_rate)


def compute_blocked_bonus(
    prev_blocked: bool,
    curr_blocked: bool,
    blocked_release_bonus: float,
) -> float:
    if prev_blocked and not curr_blocked:
        return blocked_release_bonus
    return 0.0
