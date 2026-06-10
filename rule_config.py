from dataclasses import dataclass


@dataclass(frozen=True)
class DrivingConfig:
    lane_width: float = 3.5
    max_speed: float = 20.0
    target_speed: float = 16.0
    max_ste_wheel: float = 4.0
    max_lon_acc: float = 5.0
    emergency_dec_action: float = -5.0
    lane_keep_kp: float = 1.2
    lane_keep_kd: float = 2.0
    lane_change_steer: float = 1.5
    steer_sign: float = 1.0

    idm_desired_speed: float = 18.0
    idm_min_gap: float = 5.0
    idm_time_headway: float = 1.0
    idm_max_accel: float = 1.5
    idm_comfort_decel: float = 2.0
    idm_delta: float = 4.0
    idm_follow_gap: float = 22.0
    idm_follow_ttc: float = 3.0

    mobil_politeness: float = 0.3
    mobil_threshold: float = 0.2
    mobil_safe_brake: float = 2.5
    lane_change_fallback_min_acc_gain: float = 0.05
    lane_change_cooldown_steps: int = 15
    obstacle_lane_threshold: float = 1.8
    min_front_gap_for_lane_change: float = 8.0
    min_rear_gap_for_lane_change: float = 6.0
    min_ttc_for_lane_change: float = 2.5
    lane_change_blocked_gap: float = 12.0
    lane_change_blocked_ttc: float = 2.5
    lane_change_min_speed: float = 1.0
    lane_change_complete_offset_ratio: float = 0.35
    default_allow_left_lane_change: bool = True
    default_allow_right_lane_change: bool = True

    accel_bias: float = 0.8
    decel_bias: float = -1.0
