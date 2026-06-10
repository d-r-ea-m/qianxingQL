from dataclasses import dataclass
from typing import Dict, Optional

from rule_config import DrivingConfig
from rule_utils import clip

ACTION_KEEP = 0
ACTION_ACCEL = 1
ACTION_DECEL = 2
ACTION_LEFT = 3
ACTION_RIGHT = 4

ACTION_NAMES = {
    ACTION_KEEP: "保持",
    ACTION_ACCEL: "加速",
    ACTION_DECEL: "减速",
    ACTION_LEFT: "左换道",
    ACTION_RIGHT: "右换道",
}


@dataclass
class NeighborVehicle:
    gap: float
    rel_speed: float
    ttc: float
    speed: float
    dist: float
    lateral: float
    lane_relation: str


@dataclass
class RuleDecision:
    action_id: int
    ste_wheel: float
    lon_acc: float
    idm_acc: float
    lane_change_allowed: bool
    lane_change_reason: str
    target_lane: str


class RuleBasedDrivingPolicy:
    def __init__(self, config: DrivingConfig):
        self.config = config

    def is_front_blocked(self, info: Dict[str, float], lead: Optional[NeighborVehicle]) -> bool:
        if lead is None:
            return False
        return lead.gap <= self.config.lane_change_blocked_gap or lead.ttc <= self.config.lane_change_blocked_ttc

    def lane_keep_steer(self, info: Dict[str, float]) -> float:
        steer = -self.config.lane_keep_kp * info["lane_offset"] - self.config.lane_keep_kd * info["heading_error"]
        steer *= self.config.steer_sign
        return clip(steer, -self.config.max_ste_wheel, self.config.max_ste_wheel)

    def compute_idm_acceleration(self, ego_speed: float, lead: Optional[NeighborVehicle]) -> float:
        desired_speed = max(self.config.idm_desired_speed, 0.1)
        free_term = (ego_speed / desired_speed) ** self.config.idm_delta
        if lead is None:
            acc = self.config.idm_max_accel * (1.0 - free_term)
            return clip(acc, -self.config.max_lon_acc, self.config.max_lon_acc)
        if lead.gap > self.config.idm_follow_gap and lead.ttc > self.config.idm_follow_ttc:
            acc = self.config.idm_max_accel * (1.0 - free_term)
            return clip(acc, -self.config.max_lon_acc, self.config.max_lon_acc)

        gap = max(lead.gap, 0.1)
        closing_speed = max(lead.rel_speed, 0.0)
        desired_gap = (
            self.config.idm_min_gap
            + ego_speed * self.config.idm_time_headway
            + (ego_speed * closing_speed)
            / max(2.0 * (self.config.idm_max_accel * self.config.idm_comfort_decel) ** 0.5, 1e-6)
        )
        interaction_term = (desired_gap / gap) ** 2
        acc = self.config.idm_max_accel * (1.0 - free_term - interaction_term)
        return clip(acc, -self.config.max_lon_acc, self.config.max_lon_acc)

    def is_lane_change_safe(self, front: Optional[NeighborVehicle], rear: Optional[NeighborVehicle]) -> bool:
        if front is not None:
            if front.gap < self.config.min_front_gap_for_lane_change:
                return False
            if front.ttc < self.config.min_ttc_for_lane_change:
                return False
        if rear is not None:
            if rear.gap < self.config.min_rear_gap_for_lane_change:
                return False
            if rear.ttc < self.config.min_ttc_for_lane_change:
                return False
            rear_required_brake = max(0.0, rear.rel_speed ** 2 / max(2.0 * rear.gap, 1e-6))
            if rear_required_brake > self.config.mobil_safe_brake:
                return False
        return True

    def compute_mobil_incentive(self, ego_speed: float, current_front, target_front, target_rear) -> float:
        current_acc = self.compute_idm_acceleration(ego_speed, current_front)
        target_acc = self.compute_idm_acceleration(ego_speed, target_front)
        rear_penalty = 0.0
        if target_rear is not None:
            rear_penalty = max(0.0, target_rear.rel_speed ** 2 / max(2.0 * target_rear.gap, 1e-6))
        return target_acc - current_acc - self.config.mobil_politeness * rear_penalty

    def evaluate_lane_change(self, direction: str, info: Dict[str, float], neighbors: Dict[str, Optional[NeighborVehicle]], cooldown_steps: int):
        if info.get("lane_change_in_progress_direction") == direction:
            return True, "in_progress", 0.0
        if cooldown_steps > 0:
            return False, "cooldown", 0.0
        if info["speed"] < self.config.lane_change_min_speed:
            return False, "low_speed", 0.0
        if direction == "left" and not info.get("allow_left_lane_change", self.config.default_allow_left_lane_change):
            return False, "lane_mark_restricted", -1.0
        if direction == "right" and not info.get("allow_right_lane_change", self.config.default_allow_right_lane_change):
            return False, "lane_mark_restricted", -1.0
        if not self.is_front_blocked(info, neighbors.get("current_front")):
            return False, "front_not_blocked", 0.0
        if direction == "left":
            front = neighbors.get("left_front")
            rear = neighbors.get("left_rear")
        else:
            front = neighbors.get("right_front")
            rear = neighbors.get("right_rear")
        if not self.is_lane_change_safe(front, rear):
            return False, "unsafe", -1.0
        incentive = self.compute_mobil_incentive(info["speed"], neighbors.get("current_front"), front, rear)
        if incentive <= self.config.mobil_threshold:
            return False, "low_incentive", incentive
        return True, "beneficial", incentive

    def decide(self, requested_action: int, info: Dict[str, float], neighbors: Dict[str, Optional[NeighborVehicle]], cooldown_steps: int):
        base_steer = self.lane_keep_steer(info)
        idm_acc = self.compute_idm_acceleration(info["speed"], neighbors.get("current_front"))
        ste_wheel = base_steer
        lon_acc = idm_acc
        lane_change_allowed = False
        lane_change_reason = "keep_lane"
        target_lane = "current"

        if requested_action == ACTION_ACCEL:
            lon_acc += self.config.accel_bias
        elif requested_action == ACTION_DECEL:
            lon_acc += self.config.decel_bias
        elif requested_action == ACTION_LEFT:
            # step() 已经通过 evaluate_lane_change 确认可以换道，这里直接执行
            allowed, reason, _ = self.evaluate_lane_change("left", info, neighbors, cooldown_steps)
            lane_change_allowed = allowed
            lane_change_reason = reason
            if allowed:
                ste_wheel = base_steer + self.config.steer_sign * self.config.lane_change_steer
                target_lane = "left"
            else:
                requested_action = ACTION_KEEP
        elif requested_action == ACTION_RIGHT:
            allowed, reason, _ = self.evaluate_lane_change("right", info, neighbors, cooldown_steps)
            lane_change_allowed = allowed
            lane_change_reason = reason
            if allowed:
                ste_wheel = base_steer - self.config.steer_sign * self.config.lane_change_steer
                target_lane = "right"
            else:
                requested_action = ACTION_KEEP

        lon_acc = clip(lon_acc, -self.config.max_lon_acc, self.config.max_lon_acc)
        ste_wheel = clip(ste_wheel, -self.config.max_ste_wheel, self.config.max_ste_wheel)
        return RuleDecision(
            action_id=requested_action,
            ste_wheel=ste_wheel,
            lon_acc=lon_acc,
            idm_acc=idm_acc,
            lane_change_allowed=lane_change_allowed,
            lane_change_reason=lane_change_reason,
            target_lane=target_lane,
        )
