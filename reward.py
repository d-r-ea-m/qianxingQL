from __future__ import annotations

from dataclasses import dataclass
import math

from reward_terms import compute_blocked_bonus, compute_centering_reward, compute_stability_penalty


@dataclass(frozen=True)
class RewardConfig:
    progress_weight: float = 2.0
    speed_weight: float = 0.4
    lane_weight: float = 0.22
    heading_weight: float = 0.16
    control_weight: float = 0.03
    smooth_weight: float = 0.12
    lat_speed_weight: float = 0.06
    yaw_rate_weight: float = 0.10
    safety_weight: float = 0.35
    blocked_bonus_weight: float = 0.0
    blocked_release_bonus: float = 0.8
    collision_penalty: float = -20.0
    offroad_penalty: float = -15.0
    stuck_penalty: float = -8.0
    blocked_front_gap: float = 18.0
    blocked_front_ttc: float = 2.5
    safe_front_gap: float = 10.0
    safe_front_ttc: float = 1.5
    safe_boundary: float = 0.8
    target_speed: float = 16.0
    max_speed: float = 20.0


class RewardCalculator:
    def __init__(self, config: RewardConfig | None = None):
        self.config = config or RewardConfig()

    def is_blocked(self, info: dict) -> bool:
        speed = float(info.get("speed", 0.0))
        front_gap = float(info.get("front_gap", 100.0))
        front_ttc = float(info.get("front_ttc", math.inf))
        return (
            front_gap < self.config.blocked_front_gap
            or front_ttc < self.config.blocked_front_ttc
            or (speed < 0.75 * self.config.target_speed and front_gap < 25.0)
        )

    def compute(
        self,
        *,
        prev_info: dict,
        info: dict,
        raw_action: tuple[float, float],
        executed_action: tuple[float, float],
        prev_executed_action: tuple[float, float],
        terminated: bool,
        truncated: bool,
    ) -> tuple[float, dict[str, float]]:
        progress_reward = self.config.progress_weight * max(float(info.get("forward_progress", 0.0)), 0.0)

        speed = float(info.get("speed", 0.0))
        speed_tracking = 1.0 - abs(speed - self.config.target_speed) / max(self.config.target_speed, 1e-6)
        if speed > self.config.max_speed:
            speed_tracking -= (speed - self.config.max_speed) / max(self.config.max_speed, 1e-6)
        speed_reward = self.config.speed_weight * speed_tracking

        lane_offset = float(info.get("lane_offset", 0.0))
        heading_error = float(info.get("heading_error", 0.0))
        center_reward, heading_reward = compute_centering_reward(
            lane_offset,
            heading_error,
            self.config.lane_weight,
            self.config.heading_weight,
        )

        steer_norm, acc_norm = executed_action
        prev_steer_norm, prev_acc_norm = prev_executed_action
        control_penalty = self.config.control_weight * (steer_norm * steer_norm + acc_norm * acc_norm)
        smooth_penalty = self.config.smooth_weight * (
            abs(steer_norm - prev_steer_norm) + abs(acc_norm - prev_acc_norm)
        )
        stability_penalty = compute_stability_penalty(
            float(info.get("lat_speed", 0.0)),
            float(info.get("yaw_rate", 0.0)),
            self.config.lat_speed_weight,
            self.config.yaw_rate_weight,
        )

        front_gap = float(info.get("front_gap", 100.0))
        front_ttc = float(info.get("front_ttc", math.inf))
        left_boundary = float(info.get("left_boundary", 10.0))
        right_boundary = float(info.get("right_boundary", 10.0))
        safety_penalty = 0.0
        if front_gap < self.config.safe_front_gap:
            safety_penalty += (self.config.safe_front_gap - front_gap) / max(self.config.safe_front_gap, 1e-6)
        if front_ttc < self.config.safe_front_ttc:
            safety_penalty += (self.config.safe_front_ttc - front_ttc) / max(self.config.safe_front_ttc, 1e-6)
        if left_boundary < self.config.safe_boundary:
            safety_penalty += (self.config.safe_boundary - left_boundary) / max(self.config.safe_boundary, 1e-6)
        if right_boundary < self.config.safe_boundary:
            safety_penalty += (self.config.safe_boundary - right_boundary) / max(self.config.safe_boundary, 1e-6)
        safety_penalty *= self.config.safety_weight

        prev_blocked = self.is_blocked(prev_info)
        curr_blocked = self.is_blocked(info)
        blocked_bonus = compute_blocked_bonus(prev_blocked, curr_blocked, self.config.blocked_release_bonus)

        terminal_reward = 0.0
        if terminated or truncated:
            done_reason = str(info.get("done_reason"))
            if done_reason == "collision":
                terminal_reward += self.config.collision_penalty
            elif done_reason == "offroad":
                terminal_reward += self.config.offroad_penalty
            elif done_reason == "stuck":
                terminal_reward += self.config.stuck_penalty

        reward = (
            progress_reward
            + speed_reward
            + center_reward
            + heading_reward
            + blocked_bonus
            - control_penalty
            - smooth_penalty
            - stability_penalty
            - safety_penalty
            + terminal_reward
        )

        components = {
            "progress_reward": progress_reward,
            "speed_reward": speed_reward,
            "center_reward": center_reward,
            "heading_reward": heading_reward,
            "blocked_bonus": blocked_bonus,
            "lane_penalty": self.config.lane_weight * abs(lane_offset),
            "heading_penalty": self.config.heading_weight * abs(heading_error),
            "control_penalty": control_penalty,
            "smooth_penalty": smooth_penalty,
            "stability_penalty": stability_penalty,
            "safety_penalty": safety_penalty,
            "terminal_reward": terminal_reward,
            "reward_total": reward,
            "raw_steer_action": raw_action[0],
            "raw_acc_action": raw_action[1],
            "executed_steer_action": steer_norm,
            "executed_acc_action": acc_norm,
        }
        return float(reward), components
