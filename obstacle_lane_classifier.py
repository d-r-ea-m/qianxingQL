import math

from rule_utils import clip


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
    if lane_reference_points and wx is not None and wy is not None:
        candidates = []
        for relation in ["current", "left", "right"]:
            points = lane_reference_points.get(relation)
            distance = reference_distance(wx, wy, points)
            if distance is not None:
                candidates.append((distance, relation))
        if candidates:
            candidates.sort(key=lambda item: item[0])
            match_threshold = max(lane_threshold, 0.85 * lane_width)
            best_distance, best_relation = candidates[0]
            if best_distance <= match_threshold:
                return best_relation

    lateral = obstacle["lateral"]
    if abs(lateral) < lane_threshold:
        return "current"

    adjacent_left_center = lane_width
    adjacent_right_center = -lane_width
    if abs(lateral - adjacent_left_center) <= lane_threshold:
        return "left"
    if abs(lateral - adjacent_right_center) <= lane_threshold:
        return "right"
    return None
