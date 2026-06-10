import math
from typing import Dict, Optional

from rule_config import DrivingConfig
from rule_policy import NeighborVehicle
from rule_utils import clip, safe_float, to_plain


def parse_obstacles(perception_res, ego_x, ego_y, ego_heading, ego_speed, config: DrivingConfig, lane_reference_points=None):
    d = to_plain(perception_res)
    obstacles = []
    default_ttc = float("inf")
    component_keys = {
        "relative_position", "position", "center", "pose", "location",
        "relative_velocity", "velocity", "speed_vector", "vel", "moving_info", "base_info", "point",
    }

    def first_number(obj, keys):
        if not isinstance(obj, dict):
            return None
        for k in keys:
            if k in obj:
                value = safe_float(obj.get(k), None)
                if value is not None:
                    return value
        return None

    def first_dict(obj, keys):
        if not isinstance(obj, dict):
            return None
        for k in keys:
            value = obj.get(k)
            if isinstance(value, dict):
                return value
        return None

    def has_any_key(obj, keys):
        if not isinstance(obj, dict):
            return False
        return any(k in obj for k in keys)

    def longitudinal_from_xy(x, y):
        if x is None or y is None:
            return None
        c = math.cos(ego_heading)
        s = math.sin(ego_heading)
        return c * x + s * y

    def world_from_relative(dist, lateral):
        dx = math.cos(ego_heading) * dist - math.sin(ego_heading) * lateral
        dy = math.sin(ego_heading) * dist + math.cos(ego_heading) * lateral
        return ego_x + dx, ego_y + dy

    def reference_distance(x, y, points):
        if not points or len(points) < 2:
            return None
        best = None
        for idx in range(len(points) - 1):
            x1, y1 = points[idx]
            x2, y2 = points[idx + 1]
            vx = x2 - x1
            vy = y2 - y1
            seg_len2 = vx * vx + vy * vy
            if seg_len2 < 1e-6:
                continue
            wx = x - x1
            wy = y - y1
            t = clip((wx * vx + wy * vy) / seg_len2, 0.0, 1.0)
            px = x1 + t * vx
            py = y1 + t * vy
            dist = math.hypot(x - px, y - py)
            if best is None or dist < best:
                best = dist
        return best

    def classify_lane_relation(ob):
        wx = ob.get("world_x")
        wy = ob.get("world_y")
        if lane_reference_points and wx is not None and wy is not None:
            candidates = []
            for relation in ["current", "left", "right"]:
                points = lane_reference_points.get(relation)
                distance = reference_distance(wx, wy, points)
                if distance is not None:
                    candidates.append((distance, relation))
            if candidates:
                candidates.sort(key=lambda item: item[0])
                match_threshold = max(config.obstacle_lane_threshold, 0.85 * config.lane_width)
                best_distance, best_relation = candidates[0]
                if best_distance <= match_threshold:
                    return best_relation
        lat = ob["lateral"]
        if abs(lat) < config.obstacle_lane_threshold:
            return "current"
        if lat >= config.obstacle_lane_threshold:
            return "left"
        return "right"

    def parse_velocity(obj, velocity):
        scalar_speed = first_number(obj, ["speed"])
        if scalar_speed is None and velocity is not None:
            scalar_speed = first_number(velocity, ["speed"])

        rel_velocity = first_dict(obj, ["relative_velocity"])
        longitudinal_rel_velocity = None
        if rel_velocity is not None:
            longitudinal_rel_velocity = first_number(
                rel_velocity,
                [
                    "relative_s",
                    "rel_s",
                    "longitudinal_velocity",
                    "longitudinal_speed",
                    "relative_longitudinal_velocity",
                    "relative_longitudinal_speed",
                    "u",
                    "vx",
                ],
            )
            if longitudinal_rel_velocity is None:
                rvx = first_number(rel_velocity, ["x"])
                rvy = first_number(rel_velocity, ["y"])
                longitudinal_rel_velocity = longitudinal_from_xy(rvx, rvy)

        absolute_longitudinal_speed = None
        absolute_velocity = first_dict(obj, ["moving_info", "velocity", "speed_vector", "vel"])
        if absolute_velocity is not None:
            absolute_longitudinal_speed = first_number(
                absolute_velocity,
                [
                    "u",
                    "longitudinal_velocity",
                    "longitudinal_speed",
                    "vx",
                ],
            )
            if absolute_longitudinal_speed is None:
                vx = first_number(absolute_velocity, ["x"])
                vy = first_number(absolute_velocity, ["y"])
                absolute_longitudinal_speed = longitudinal_from_xy(vx, vy)

        object_longitudinal_speed = absolute_longitudinal_speed
        if object_longitudinal_speed is None and scalar_speed is not None:
            object_longitudinal_speed = scalar_speed
        if longitudinal_rel_velocity is not None:
            plus_candidate = ego_speed + longitudinal_rel_velocity
            minus_candidate = ego_speed - longitudinal_rel_velocity
            if object_longitudinal_speed is None:
                object_longitudinal_speed = plus_candidate
            else:
                if abs(plus_candidate - object_longitudinal_speed) <= abs(minus_candidate - object_longitudinal_speed):
                    object_longitudinal_speed = plus_candidate
                else:
                    object_longitudinal_speed = minus_candidate

        if scalar_speed is None:
            scalar_speed = object_longitudinal_speed
        if scalar_speed is None:
            scalar_speed = 0.0

        resolved_rel_velocity = None
        if object_longitudinal_speed is not None:
            resolved_rel_velocity = object_longitudinal_speed - ego_speed

        return float(scalar_speed), resolved_rel_velocity, object_longitudinal_speed

    def looks_like_obstacle_candidate(obj):
        if not isinstance(obj, dict):
            return False
        has_direct_distance = has_any_key(obj, ["relative_s", "rel_s", "longitudinal_distance", "longitudinal_dist", "distance", "dist", "gap", "range"])
        has_pose_container = any(isinstance(obj.get(k), dict) for k in ["relative_position", "position", "center", "pose", "location"])
        has_velocity_container = any(isinstance(obj.get(k), dict) for k in ["relative_velocity", "moving_info", "velocity", "speed_vector", "vel"])
        has_object_meta = has_any_key(obj, ["id", "obj_id", "track_id", "obstacle_id", "vehicle_id", "type", "sub_type", "length", "width", "height", "theta", "heading", "phi", "base_info"])
        has_xy = "x" in obj and "y" in obj
        return has_direct_distance or (has_pose_container and (has_velocity_container or has_object_meta)) or (has_xy and has_velocity_container)

    def parse_one_dict(obj):
        if not isinstance(obj, dict):
            return None

        pose = first_dict(obj, ["relative_position", "position", "center", "pose", "location"])
        velocity = first_dict(obj, ["relative_velocity", "moving_info", "velocity", "speed_vector", "vel"])

        rel_dist = first_number(obj, ["relative_s", "rel_s", "longitudinal_distance", "longitudinal_dist"])
        rel_lateral = first_number(obj, ["relative_t", "rel_t", "lateral_distance", "lateral_dist"])
        if rel_dist is None and pose is not None:
            rel_dist = first_number(pose, ["relative_s", "rel_s"])
        if rel_lateral is None and pose is not None:
            rel_lateral = first_number(pose, ["relative_t", "rel_t"])

        dist = rel_dist
        lateral = rel_lateral if rel_lateral is not None else 0.0

        if dist is None:
            direct_dist = first_number(obj, ["distance", "dist", "gap", "range"])
            direct_lateral = first_number(obj, ["lateral", "lat", "lane_offset"])
            if direct_dist is not None:
                dist = direct_dist
                lateral = direct_lateral if direct_lateral is not None else lateral

        ox = first_number(obj, ["x"])
        oy = first_number(obj, ["y"])
        if (ox is None or oy is None) and pose is not None:
            ox = first_number(pose, ["x"])
            oy = first_number(pose, ["y"])
        point = first_dict(pose, ["point"]) if pose is not None else None
        if (ox is None or oy is None) and point is not None:
            ox = first_number(point, ["x"])
            oy = first_number(point, ["y"])
        if dist is None and ox is not None and oy is not None:
            dx = ox - ego_x
            dy = oy - ego_y
            c = math.cos(ego_heading)
            s = math.sin(ego_heading)
            dist = c * dx + s * dy
            lateral = -s * dx + c * dy

        if dist is None:
            return None

        if ox is None or oy is None:
            ox, oy = world_from_relative(float(dist), float(lateral))
        obj_speed, longitudinal_rel_velocity, absolute_longitudinal_speed = parse_velocity(obj, velocity)
        return {
            "dist": float(dist),
            "lateral": float(lateral),
            "speed": float(obj_speed),
            "longitudinal_rel_velocity": longitudinal_rel_velocity,
            "absolute_longitudinal_speed": absolute_longitudinal_speed,
            "world_x": float(ox),
            "world_y": float(oy),
        }

    def walk(obj, parent_key=None):
        if isinstance(obj, dict):
            parsed = None
            if parent_key not in component_keys and looks_like_obstacle_candidate(obj):
                parsed = parse_one_dict(obj)
            if parsed is not None:
                obstacles.append(parsed)
            for k, v in obj.items():
                walk(v, str(k))
        elif isinstance(obj, list):
            for v in obj:
                walk(v, parent_key)

    walk(d)

    neighbors: Dict[str, Optional[NeighborVehicle]] = {
        "current_front": None,
        "left_front": None,
        "left_rear": None,
        "right_front": None,
        "right_rear": None,
    }

    for ob in obstacles:
        dist = ob["dist"]
        lat = ob["lateral"]
        obj_speed = ob["speed"]
        if abs(dist) > 120.0:
            continue
        longitudinal_rel_velocity = ob.get("longitudinal_rel_velocity")
        if longitudinal_rel_velocity is None:
            absolute_longitudinal_speed = ob.get("absolute_longitudinal_speed")
            if absolute_longitudinal_speed is None:
                absolute_longitudinal_speed = obj_speed
            longitudinal_rel_velocity = absolute_longitudinal_speed - ego_speed
        abs_dist = abs(dist)
        # closing_speed > 0 表示间距在缩小（危险）
        # 前车：ego 追前车，closing = ego_speed - front_speed = -longitudinal_rel_velocity
        # 后车：后车追 ego，closing = rear_speed - ego_speed = longitudinal_rel_velocity
        if dist >= 0.0:
            closing_speed = -longitudinal_rel_velocity
        else:
            closing_speed = longitudinal_rel_velocity
        if closing_speed > 1e-3:
            ttc = abs_dist / closing_speed
        else:
            ttc = default_ttc

        lane_relation = classify_lane_relation(ob)
        if lane_relation == "current":
            lane_key = "current_front" if dist > 0 else None
        elif lane_relation == "left":
            lane_key = "left_front" if dist > 0 else "left_rear"
        else:
            lane_key = "right_front" if dist > 0 else "right_rear"

        if lane_key is None:
            continue

        candidate = NeighborVehicle(
            gap=abs_dist,
            rel_speed=closing_speed if math.isfinite(closing_speed) else 0.0,
            ttc=ttc,
            speed=obj_speed,
            dist=dist,
            lateral=lat,
            lane_relation=lane_relation,
        )
        current = neighbors[lane_key]
        if current is None or candidate.gap < current.gap:
            neighbors[lane_key] = candidate

    front_gap = neighbors["current_front"].gap if neighbors["current_front"] else 100.0
    front_rel_speed = neighbors["current_front"].rel_speed if neighbors["current_front"] else 0.0
    front_ttc = neighbors["current_front"].ttc if neighbors["current_front"] else default_ttc
    left_gap = neighbors["left_front"].gap if neighbors["left_front"] else 100.0
    left_ttc = neighbors["left_front"].ttc if neighbors["left_front"] else default_ttc
    right_gap = neighbors["right_front"].gap if neighbors["right_front"] else 100.0
    right_ttc = neighbors["right_front"].ttc if neighbors["right_front"] else default_ttc

    summary = {
        "front_gap": front_gap,
        "front_rel_speed": clip(front_rel_speed, -30.0, 30.0),
        "front_ttc": front_ttc,
        "left_gap": left_gap,
        "left_ttc": left_ttc,
        "right_gap": right_gap,
        "right_ttc": right_ttc,
    }
    return summary, neighbors
