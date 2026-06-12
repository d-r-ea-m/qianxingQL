import math

from rule_utils import clip


def _match_threshold(relation, lane_width, lane_threshold):
    if relation == "current":
        return max(lane_threshold, 0.65 * lane_width)
    return max(lane_threshold, 0.85 * lane_width)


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


def classify_obstacle_lane_relation(obstacle, lane_reference_points, lane_width, lane_threshold):
    wx = obstacle.get("world_x")
    wy = obstacle.get("world_y")
    lateral = obstacle["lateral"]
    available_relations = set()
    if lane_reference_points and wx is not None and wy is not None:
        candidates = []
        for relation in ["current", "left", "right"]:
            points = lane_reference_points.get(relation)
            if points:
                available_relations.add(relation)
            distance = reference_distance(wx, wy, points)
            if distance is not None:
                candidates.append((distance, relation))
        if candidates:
            candidates.sort(key=lambda item: item[0])
            best_distance, best_relation = candidates[0]
            match_threshold = _match_threshold(best_relation, lane_width, lane_threshold)
            if (
                best_relation == "current"
                and best_distance > lane_threshold
                and (("left" not in available_relations and lateral > lane_threshold) or ("right" not in available_relations and lateral < -lane_threshold))
            ):
                best_relation = None
            if best_relation is not None and best_distance <= match_threshold:
                return best_relation

    if abs(lateral) < lane_threshold:
        return "current"

    adjacent_left_center = lane_width
    adjacent_right_center = -lane_width
    if (not available_relations or "left" in available_relations) and abs(lateral - adjacent_left_center) <= lane_threshold:
        return "left"
    if (not available_relations or "right" in available_relations) and abs(lateral - adjacent_right_center) <= lane_threshold:
        return "right"
    return None
