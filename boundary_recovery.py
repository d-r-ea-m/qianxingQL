def apply_boundary_recovery(
    ste_wheel,
    lon_acc,
    lane_offset,
    left_boundary,
    right_boundary,
    soft_limit,
    hard_limit,
    emergency_dec_action,
):
    left_soft_risk = lane_offset > 0.5
    left_hard_risk = lane_offset > 0.25
    right_soft_risk = lane_offset < -0.5
    right_hard_risk = lane_offset < -0.25

    if left_boundary < hard_limit and left_hard_risk:
        recovery_mag = 1.5
        ste_wheel = min(ste_wheel, -recovery_mag)
        lon_acc = min(lon_acc, emergency_dec_action)
    elif left_boundary < soft_limit and left_soft_risk:
        recovery_mag = 1.0 + 0.3 * lane_offset
        ste_wheel = min(ste_wheel, -recovery_mag)
        lon_acc = min(lon_acc, -1.5)

    if right_boundary < hard_limit and right_hard_risk:
        recovery_mag = 1.5
        ste_wheel = max(ste_wheel, recovery_mag)
        lon_acc = min(lon_acc, emergency_dec_action)
    elif right_boundary < soft_limit and right_soft_risk:
        recovery_mag = 1.0 + 0.3 * (-lane_offset)
        ste_wheel = max(ste_wheel, recovery_mag)
        lon_acc = min(lon_acc, -1.5)

    return ste_wheel, lon_acc
