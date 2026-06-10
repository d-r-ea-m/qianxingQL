"""纯 IDM + MOBIL 本地联合仿真主入口。"""

import csv
import math
import os
import socket
import time
from dataclasses import dataclass

import numpy as np

from lasvsim_openapi.client import Client
from lasvsim_openapi.http_client import HttpConfig
from lasvsim_openapi.simulator_model import Point
from lasvsim_openapi.simulator import SimulatorConfig
from lasvsim_openapi.qxmap import LaneMark_LaneMarkStyle

from rule_config import DrivingConfig
from rule_observation import parse_obstacles
from rule_policy import ACTION_KEEP, ACTION_LEFT, ACTION_RIGHT, ACTION_NAMES, RuleBasedDrivingPolicy
from rule_utils import clip, find_number_by_key, get_first_dict, normalize_angle, safe_float, to_plain

ENDPOINT = os.getenv("QX_OPENSIM_ENDPOINT", "http://localhost:8290")
# https://qianxing-api.risenlighten.com
# http://localhost:8290
TOKEN = os.getenv("QX_TOKEN", "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ1aWQiOjQ1MCwib2lkIjowLCJuYW1lIjoieWlubmFuMDQxOCIsImlkZW50aXR5Ijoibm9ybWFsIiwicGVybWlzc2lvbnMiOltdLCJpc3MiOiJ1c2VyIiwic3ViIjoiTGFzVlNpbSIsImV4cCI6MTc4MjM4MDQ0MiwibmJmIjoxNzc5Nzg4NDQyLCJpYXQiOjE3Nzk3ODg0NDIsImp0aSI6IjQ1MCJ9.Un1BD2DOgAWZZx1M23gj9cVq1AlbVvRnhld1YjJYk4E")
TASK_ID = int(os.getenv("QX_TASK_ID", "15653"))
RECORD_ID = int(os.getenv("QX_RECORD_ID", "77387"))
MAX_EPISODE_STEPS = int(os.getenv("QX_RULE_MAX_STEPS", "1000"))
EPISODES = int(os.getenv("QX_RULE_EPISODES", "1"))
STEP_SLEEP = float(os.getenv("QX_RULE_STEP_SLEEP", "0.0"))
LOG_CSV = os.getenv("QX_RULE_LOG_CSV", "logs/opensim_local_rule_idm_mobil_log.csv")
DEBUG_PRINT_RAW_ON_RESET = bool(int(os.getenv("QX_DEBUG_RAW", "0")))
SIM_STEP_TIME = 0.1
USE_SPEED_PROGRESS_FALLBACK = True
FORWARD_DISTANCE_DONE_THRESHOLD = None
LANE_CHANGE_STEER_LIMIT = float(os.getenv("QX_LC_STEER_LIMIT", "1.0"))
LANE_CHANGE_STEER_RATE_LIMIT = float(os.getenv("QX_LC_STEER_RATE_LIMIT", "0.35"))
LANE_CHANGE_ABORT_BOUNDARY = float(os.getenv("QX_LC_ABORT_BOUNDARY", "1.50"))
LANE_KEEP_STEER_LIMIT = float(os.getenv("QX_KEEP_STEER_LIMIT", "0.45"))
LANE_KEEP_STEER_RATE_LIMIT = float(os.getenv("QX_KEEP_STEER_RATE_LIMIT", "0.18"))
BOUNDARY_RECOVERY_SOFT = float(os.getenv("QX_BOUNDARY_RECOVERY_SOFT", "1.60"))
BOUNDARY_RECOVERY_HARD = float(os.getenv("QX_BOUNDARY_RECOVERY_HARD", "0.90"))
LANE_CHANGE_HIGH_SPEED = float(os.getenv("QX_LC_HIGH_SPEED", "9.0"))

RULE_CONFIG = DrivingConfig()


@dataclass
class LaneChangeState:
    direction: str
    target_lane_id: str | None
    start_step: int
    target_reference_points: list[tuple[float, float]]
    physical_direction: str | None = None
    completion_count: int = 0


def ensure_log_file(path):
    directory = os.path.dirname(path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    if not os.path.exists(path):
        with open(path, "w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow([
                "episode", "step", "action_id", "action_name", "lane_change_allowed", "lane_change_reason",
                "target_lane", "speed_mps", "speed_kmh", "idm_acc", "lon_acc", "ste_wheel",
                "front_gap", "front_ttc", "lane_offset", "forward_progress", "total_forward_progress",
                "collision", "offroad", "done", "done_reason", "new_record_id", "sim_record_id",
            ])


def append_log_row(path, row):
    with open(path, "a", newline="", encoding="utf-8") as f:
        csv.writer(f).writerow(row)


def detect_collision(collision_res):
    d = to_plain(collision_res)

    def walk(obj):
        if isinstance(obj, dict):
            for k, v in obj.items():
                lk = str(k).lower()
                if any(s in lk for s in ["collision", "collide", "crash"]):
                    if isinstance(v, bool):
                        return v
                    if isinstance(v, (int, float)) and v != 0:
                        return True
                    if isinstance(v, str) and v.lower() not in ["", "false", "none", "0"]:
                        return True
                if walk(v):
                    return True
        elif isinstance(obj, list):
            for v in obj:
                if walk(v):
                    return True
        return False

    return walk(d)


def is_step_running(step_res):
    try:
        return bool(step_res.code.is_running())
    except Exception:
        return True


def check_opensim_endpoint(endpoint):
    from urllib.parse import urlparse
    parsed = urlparse(endpoint)
    host = parsed.hostname or "localhost"
    port = parsed.port or 80
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(2.0)
    try:
        sock.connect((host, port))
    except OSError as e:
        raise RuntimeError(
            f"无法连接本地 OpenSim 服务 {endpoint}。"
            f"请先启动：./opensim run --addr :8290 --saas_endpoint https://qianxing-api.risenlighten.com。"
            f"原始错误：{e}"
        )
    finally:
        sock.close()


class OpenSimPureRuleEnv:
    def __init__(self, endpoint, token, task_id, record_id, max_episode_steps=1000):
        self.endpoint = endpoint
        self.token = token
        self.task_id = task_id
        self.record_id = record_id
        self.max_episode_steps = max_episode_steps

        self.cli = Client(HttpConfig(endpoint=endpoint, token=token))
        self.rule_config = RULE_CONFIG
        self.rule_policy = RuleBasedDrivingPolicy(self.rule_config)

        self.simulator = None
        self.new_record = None
        self.ego_id = None
        self.hd_map = None
        self.lane_map = {}
        self.step_count = 0
        self.start_s = None
        self.start_x = None
        self.start_y = None
        self.prev_s = None
        self.prev_x = None
        self.prev_y = None
        self.total_forward_progress = 0.0
        self.prev_action_id = ACTION_KEEP
        self.prev_ste_wheel = 0.0
        self.prev_lon_acc = 0.0
        self.prev_heading = 0.0
        self.last_lane_change_step = -10**9
        self.stuck_count = 0
        self.lane_change_state = None

    def _clear_lane_change_state(self):
        self.lane_change_state = None
        self.prev_ste_wheel = 0.0

    def _create_simulator(self):
        if self.simulator is not None:
            try:
                self.simulator.stop()
            except Exception:
                pass
            self.simulator = None

        self.new_record = self.cli.process_task.copy_record(self.task_id, self.record_id)
        self.simulator = self.cli.init_simulator_from_config(
            SimulatorConfig(
                scen_id=self.new_record.scen_id,
                scen_ver=self.new_record.scen_ver,
                sim_record_id=self.new_record.sim_record_id,
            )
        )
        test_vehicle_list = self.simulator.get_test_vehicle_id_list()
        plain = to_plain(test_vehicle_list)
        ids = plain.get("list", []) if isinstance(plain, dict) else getattr(test_vehicle_list, "list", [])
        if not ids:
            raise RuntimeError("当前剧本没有测试车辆，无法运行纯规则仿真")
        self.ego_id = ids[0]
        self._load_hd_map()

    def _load_hd_map(self):
        self.hd_map = None
        self.lane_map = {}
        try:
            hd_map_res = self.cli.resources.get_hd_map(self.new_record.scen_id, self.new_record.scen_ver)
            self.hd_map = getattr(hd_map_res, "data", None)
        except Exception:
            self.hd_map = None
        if self.hd_map is None:
            return
        for segment in getattr(self.hd_map, "segments", []) or []:
            for link in getattr(segment, "ordered_links", []) or []:
                for lane in getattr(link, "ordered_lanes", []) or []:
                    lane_id = getattr(lane, "id", None)
                    if lane_id:
                        self.lane_map[lane_id] = lane

    def reset(self):
        self.step_count = 0
        self.start_s = None
        self.start_x = None
        self.start_y = None
        self.prev_s = None
        self.prev_x = None
        self.prev_y = None
        self.total_forward_progress = 0.0
        self.prev_action_id = ACTION_KEEP
        self.prev_ste_wheel = 0.0
        self.prev_lon_acc = 0.0
        self.prev_heading = 0.0
        self.last_lane_change_step = -10**9
        self.stuck_count = 0
        self.lane_change_state = None

        self._create_simulator()
        obs0, info0, raw0 = self._get_obs_info(return_raw=True)
        if DEBUG_PRINT_RAW_ON_RESET:
            print(to_plain(raw0))
            parsed_summary, parsed_neighbors = parse_obstacles(
                raw0["perception"],
                ego_x=info0["x"],
                ego_y=info0["y"],
                ego_heading=info0["heading"],
                ego_speed=info0["speed"],
                config=self.rule_config,
            )
            print({"parsed_obstacle_summary": parsed_summary, "parsed_neighbors": parsed_neighbors})
        self.start_s = info0["s"]
        self.start_x = info0["x"]
        self.start_y = info0["y"]
        obs, info = self._get_obs_info()
        self.prev_s = info["s"]
        self.prev_x = info["x"]
        self.prev_y = info["y"]
        return obs, info

    def _estimate_heading_error(self, reference_res, ego_heading):
        d = to_plain(reference_res)
        points = []

        def walk(obj):
            if isinstance(obj, dict):
                if "x" in obj and "y" in obj:
                    points.append((safe_float(obj["x"], 0.0), safe_float(obj["y"], 0.0)))
                for v in obj.values():
                    walk(v)
            elif isinstance(obj, list):
                for v in obj:
                    walk(v)

        walk(d)
        if len(points) >= 2:
            x1, y1 = points[0]
            x2, y2 = points[min(3, len(points) - 1)]
            ref_heading = math.atan2(y2 - y1, x2 - x1)
            return normalize_angle(ego_heading - ref_heading)
        return 0.0

    def _parse_boundary(self, boundary_res):
        d = to_plain(boundary_res)
        left_boundary = find_number_by_key(d, ["left", "l_dist", "dis_l"], default=10.0)
        right_boundary = find_number_by_key(d, ["right", "r_dist", "dis_r"], default=10.0)
        return float(left_boundary), float(right_boundary)

    def _lane_mark_is_crossable(self, lane_marks):
        if not lane_marks:
            return None
        styles = []
        for mark in lane_marks:
            style = getattr(mark, "style", None)
            if style is not None:
                styles.append(int(style))
            for extra_style in getattr(mark, "styles", []) or []:
                styles.append(int(extra_style))
        if not styles:
            return None
        blocked = {
            int(LaneMark_LaneMarkStyle.LANE_MARK_STYLE_SOLID),
            int(LaneMark_LaneMarkStyle.LANE_MARK_STYLE_DOUBLE_SOLID),
        }
        return not any(style in blocked for style in styles)

    def _extract_reference_context(self, reference_res, lane_index, ego_x=None, ego_y=None):
        plain = to_plain(reference_res)
        ref_lines = plain.get("reference_lines", []) if isinstance(plain, dict) else []
        current_lane_id = None
        allow_left = self.rule_config.default_allow_left_lane_change
        allow_right = self.rule_config.default_allow_right_lane_change
        if ref_lines:
            current_ref = None
            if ego_x is not None and ego_y is not None:
                best_distance = None
                for ref in ref_lines:
                    normalized = self._normalize_reference_line(ref)
                    if normalized is None or normalized["opposite"]:
                        continue
                    projection = self._nearest_reference_projection(ego_x, ego_y, normalized["points"])
                    if projection is None:
                        continue
                    if best_distance is None or projection["distance"] < best_distance:
                        best_distance = projection["distance"]
                        current_ref = ref
            if current_ref is None:
                for ref in ref_lines:
                    if not isinstance(ref, dict):
                        continue
                    lane_ids = ref.get("lane_ids", []) or []
                    lane_types = ref.get("lane_types", []) or []
                    if lane_ids and (not lane_types or lane_types[0] == "lane") and not ref.get("opposite", False):
                        current_ref = ref
                        break
            if current_ref is not None:
                lane_ids = current_ref.get("lane_ids", []) or []
                lane_idxes = current_ref.get("lane_idxes", []) or []
                if ego_x is not None and ego_y is not None and lane_ids:
                    current_lane_id = lane_ids[0]
                elif lane_index is not None and lane_ids and lane_idxes and len(lane_ids) == len(lane_idxes):
                    matched = None
                    for idx, lid in zip(lane_idxes, lane_ids):
                        if idx == lane_index:
                            matched = lid
                            break
                    current_lane_id = matched if matched is not None else lane_ids[0]
                elif lane_ids:
                    current_lane_id = lane_ids[0]
        lane = self.lane_map.get(current_lane_id)
        if lane is not None:
            left_crossable = self._lane_mark_is_crossable(getattr(lane, "left_lane_marks", None))
            right_crossable = self._lane_mark_is_crossable(getattr(lane, "right_lane_marks", None))
            if left_crossable is not None:
                allow_left = left_crossable
            if right_crossable is not None:
                allow_right = right_crossable
        return current_lane_id, allow_left, allow_right

    def _normalize_reference_line(self, ref):
        if not isinstance(ref, dict):
            return None
        lane_ids = ref.get("lane_ids", []) or []
        lane_idxes = ref.get("lane_idxes", []) or []
        points = []
        for p in ref.get("points", []) or []:
            if not isinstance(p, dict):
                continue
            points.append((safe_float(p.get("x"), 0.0), safe_float(p.get("y"), 0.0)))
        if len(points) < 2:
            return None
        return {
            "lane_ids": lane_ids,
            "lane_idxes": lane_idxes,
            "lane_types": ref.get("lane_types", []) or [],
            "opposite": bool(ref.get("opposite", False)),
            "points": points,
        }

    def _extract_reference_lines(self, reference_res):
        plain = to_plain(reference_res)
        ref_lines = plain.get("reference_lines", []) if isinstance(plain, dict) else []
        normalized = []
        for ref in ref_lines:
            item = self._normalize_reference_line(ref)
            if item is not None:
                normalized.append(item)
        return normalized

    def _pick_current_reference_line(self, reference_lines, current_lane_id, ego_x=None, ego_y=None):
        if ego_x is not None and ego_y is not None:
            best_ref = None
            best_distance = None
            for ref in reference_lines:
                if ref["opposite"]:
                    continue
                projection = self._nearest_reference_projection(ego_x, ego_y, ref["points"])
                if projection is None:
                    continue
                if best_distance is None or projection["distance"] < best_distance:
                    best_distance = projection["distance"]
                    best_ref = ref
            if best_ref is not None:
                return best_ref
        for ref in reference_lines:
            if ref["opposite"]:
                continue
            if current_lane_id and current_lane_id in ref["lane_ids"]:
                return ref
        for ref in reference_lines:
            if not ref["opposite"]:
                return ref
        return None

    def _pick_target_reference_line(self, reference_lines, current_lane_id, direction, ego_heading, ego_x=None, ego_y=None):
        current_ref = self._pick_current_reference_line(reference_lines, current_lane_id, ego_x=ego_x, ego_y=ego_y)
        current_points = current_ref["points"] if current_ref is not None else None
        candidates = []
        for ref in reference_lines:
            if ref["opposite"]:
                continue
            if ref is current_ref:
                continue
            lane_ids = ref["lane_ids"]
            if current_lane_id and current_lane_id in lane_ids:
                continue
            if ego_x is not None and ego_y is not None:
                projection = self._nearest_reference_projection(ego_x, ego_y, ref["points"])
                if projection is None:
                    continue
                dx = projection["point"][0] - ego_x
                dy = projection["point"][1] - ego_y
                lateral_offset = math.cos(ego_heading) * dy - math.sin(ego_heading) * dx
                if abs(lateral_offset) < 0.3:
                    continue
                candidates.append((ref, lateral_offset, projection["distance"]))
                continue
            if current_points is None:
                candidates.append(ref)
                continue
            dx = ref["points"][0][0] - current_points[0][0]
            dy = ref["points"][0][1] - current_points[0][1]
            lateral_sign = math.cos(ego_heading) * dy - math.sin(ego_heading) * dx
            candidates.append((ref, lateral_sign, abs(lateral_sign)))
        if not candidates:
            return None
        if isinstance(candidates[0], dict):
            return candidates[0]
        directional = []
        for ref, lateral_sign, distance in candidates:
            if direction == "left" and lateral_sign > 0.3:
                directional.append((abs(lateral_sign), distance, ref))
            if direction == "right" and lateral_sign < -0.3:
                directional.append((abs(lateral_sign), distance, ref))
        if directional:
            directional.sort(key=lambda item: (item[0], item[1]))
            return directional[0][2]
        candidates.sort(key=lambda item: abs(item[1]))
        return candidates[0][0]

    def _lane_reference_points(self, reference_lines, current_lane_id, ego_heading, ego_x=None, ego_y=None):
        current_ref = self._pick_current_reference_line(reference_lines, current_lane_id, ego_x=ego_x, ego_y=ego_y)
        left_ref = self._pick_target_reference_line(
            reference_lines,
            current_lane_id,
            "left",
            ego_heading,
            ego_x=ego_x,
            ego_y=ego_y,
        )
        right_ref = self._pick_target_reference_line(
            reference_lines,
            current_lane_id,
            "right",
            ego_heading,
            ego_x=ego_x,
            ego_y=ego_y,
        )
        return {
            "current": None if current_ref is None else current_ref["points"],
            "left": None if left_ref is None else left_ref["points"],
            "right": None if right_ref is None else right_ref["points"],
        }

    def _nearest_reference_projection(self, x, y, points):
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
            dx = x - px
            dy = y - py
            dist = math.sqrt(dx * dx + dy * dy)
            heading = math.atan2(vy, vx)
            cross = vx * (y - y1) - vy * (x - x1)
            signed_dist = cross / max(math.sqrt(seg_len2), 1e-6)
            candidate = {
                "distance": dist,
                "signed_distance": signed_dist,
                "heading": heading,
                "point": (px, py),
                "segment_index": idx,
            }
            if best is None or candidate["distance"] < best["distance"]:
                best = candidate
        return best

    def _build_target_planning_path(self, ego_x, ego_y, target_points):
        if len(target_points) < 2:
            return []
        projection = self._nearest_reference_projection(ego_x, ego_y, target_points)
        if projection is None:
            return []
        start_idx = projection["segment_index"]
        path_points = [(ego_x, ego_y), projection["point"]]
        for pt in target_points[start_idx + 1:]:
            path_points.append(pt)
            if len(path_points) >= 20:
                break
        deduped = []
        for px, py in path_points:
            if deduped:
                dx = px - deduped[-1][0]
                dy = py - deduped[-1][1]
                if math.sqrt(dx * dx + dy * dy) < 0.5:
                    continue
            deduped.append((px, py))
        return deduped

    def _reference_lookahead_point(self, points, projection, lookahead_distance):
        if projection is None:
            return None
        px, py = projection["point"]
        remaining = lookahead_distance
        idx = projection["segment_index"]
        curr_x, curr_y = px, py
        while idx < len(points) - 1:
            nx, ny = points[idx + 1]
            seg_dx = nx - curr_x
            seg_dy = ny - curr_y
            seg_len = math.sqrt(seg_dx * seg_dx + seg_dy * seg_dy)
            if seg_len < 1e-6:
                idx += 1
                curr_x, curr_y = nx, ny
                continue
            if seg_len >= remaining:
                ratio = remaining / seg_len
                return curr_x + ratio * seg_dx, curr_y + ratio * seg_dy
            remaining -= seg_len
            idx += 1
            curr_x, curr_y = nx, ny
        return points[-1]

    def _reference_tracking_error(self, x, y, heading, reference_points):
        if not reference_points:
            return None
        projection = self._nearest_reference_projection(x, y, reference_points)
        if projection is None:
            return None
        return {
            "projection": projection,
            "lateral_error": projection["signed_distance"],
            "heading_error": normalize_angle(heading - projection["heading"]),
        }

    def _physical_direction_to_reference(self, ego_x, ego_y, ego_heading, reference_points):
        projection = self._nearest_reference_projection(ego_x, ego_y, reference_points)
        if projection is None:
            return None
        dx = projection["point"][0] - ego_x
        dy = projection["point"][1] - ego_y
        lateral_offset = math.cos(ego_heading) * dy - math.sin(ego_heading) * dx
        if lateral_offset > 0.3:
            return "left"
        if lateral_offset < -0.3:
            return "right"
        return None

    def _current_lane_reference_tracking(self, info):
        current_ref = self._pick_current_reference_line(
            info.get("reference_lines", []),
            info.get("current_lane_id"),
            ego_x=info.get("x"),
            ego_y=info.get("y"),
        )
        if current_ref is None:
            return None
        tracking = self._reference_tracking_error(
            info["x"],
            info["y"],
            info["heading"],
            current_ref["points"],
        )
        if tracking is None:
            return None
        tracking["reference_points"] = current_ref["points"]
        return tracking

    def _push_lane_change_planning_path(self, info):
        if self.lane_change_state is None or not self.lane_change_state.target_reference_points:
            return
        path_points = self._build_target_planning_path(
            info["x"],
            info["y"],
            self.lane_change_state.target_reference_points,
        )
        if len(path_points) < 3:
            return
        planning_path = [Point(x=px, y=py, z=0.0) for px, py in path_points]
        base_speed = max(min(info["speed"], self.rule_config.max_speed), 1.0)
        speed_profile = [base_speed] * len(planning_path)
        try:
            self.simulator.set_vehicle_planning_info(self.ego_id, planning_path, speed_profile)
        except Exception:
            pass

    def _lane_keep_steer(self, info):
        tracking = self._current_lane_reference_tracking(info)
        if tracking is None:
            return self.rule_policy.lane_keep_steer(info)
        projection = tracking["projection"]
        lookahead_distance = clip(6.0 + 0.8 * max(info["speed"], 0.0), 6.0, 16.0)
        lookahead_point = self._reference_lookahead_point(
            tracking["reference_points"],
            projection,
            lookahead_distance,
        )
        if lookahead_point is None:
            return self.rule_policy.lane_keep_steer(info)
        target_bearing = math.atan2(lookahead_point[1] - info["y"], lookahead_point[0] - info["x"])
        alpha = normalize_angle(target_bearing - info["heading"])
        lateral_error = tracking["lateral_error"]
        heading_error = tracking["heading_error"]
        cross_track_term = math.atan2(0.45 * lateral_error, max(info["speed"], 4.0))
        raw_steer = 0.85 * alpha - 0.10 * heading_error - 0.30 * cross_track_term
        steer = clip(raw_steer, -LANE_KEEP_STEER_LIMIT, LANE_KEEP_STEER_LIMIT)
        steer = clip(
            steer,
            self.prev_ste_wheel - LANE_KEEP_STEER_RATE_LIMIT,
            self.prev_ste_wheel + LANE_KEEP_STEER_RATE_LIMIT,
        )
        return steer

    def _lane_change_steer(self, info):
        if self.lane_change_state is None or not self.lane_change_state.target_reference_points:
            return None
        tracking = self._reference_tracking_error(
            info["x"],
            info["y"],
            info["heading"],
            self.lane_change_state.target_reference_points,
        )
        if tracking is None:
            return None
        projection = tracking["projection"]
        heading_error = tracking["heading_error"]
        lateral_error = tracking["lateral_error"]
        speed = max(info["speed"], 1.0)
        lane_keep_steer = self._lane_keep_steer(info)
        high_speed_scale = clip(LANE_CHANGE_HIGH_SPEED / max(speed, 1.0), 0.55, 1.0)
        lookahead_distance = clip(3.5 + 0.65 * speed, 5.0, 10.0)
        lookahead_point = self._reference_lookahead_point(
            self.lane_change_state.target_reference_points,
            projection,
            lookahead_distance,
        )
        if lookahead_point is None:
            return None
        target_bearing = math.atan2(lookahead_point[1] - info["y"], lookahead_point[0] - info["x"])
        alpha = normalize_angle(target_bearing - info["heading"])
        min_bias = 0.0
        if abs(lateral_error) > 0.55:
            min_bias = -0.10 * math.copysign(1.0, lateral_error) * high_speed_scale
        cross_track_term = math.atan2(0.95 * lateral_error, max(speed, 2.5))
        raw_steer = (1.35 * alpha - 0.12 * heading_error - 0.85 * cross_track_term) * high_speed_scale + min_bias
        if info["left_boundary"] < LANE_CHANGE_ABORT_BOUNDARY and self.lane_change_state.direction == "left":
            self._clear_lane_change_state()
            return lane_keep_steer, lateral_error, heading_error
        if info["right_boundary"] < LANE_CHANGE_ABORT_BOUNDARY and self.lane_change_state.direction == "right":
            self._clear_lane_change_state()
            return lane_keep_steer, lateral_error, heading_error
        steer_limit = LANE_CHANGE_STEER_LIMIT
        if speed > LANE_CHANGE_HIGH_SPEED:
            steer_limit = min(steer_limit, 0.65)
        if abs(lateral_error) < 0.7:
            steer_limit = min(steer_limit, 0.35 if speed > LANE_CHANGE_HIGH_SPEED else 0.45)
            raw_steer = (1.0 * alpha - 0.08 * heading_error - 1.10 * cross_track_term) * high_speed_scale
        steer = clip(raw_steer, -steer_limit, steer_limit)
        steer = clip(
            steer,
            self.prev_ste_wheel - LANE_CHANGE_STEER_RATE_LIMIT,
            self.prev_ste_wheel + LANE_CHANGE_STEER_RATE_LIMIT,
        )
        return steer, lateral_error, heading_error

    def _target_lane_id_from_reference(self, current_lane_id, direction):
        if current_lane_id is None:
            return None
        lane = self.lane_map.get(current_lane_id)
        lane_num = getattr(lane, "lane_num", None) if lane is not None else None
        link_id = getattr(lane, "link_id", None) if lane is not None else None
        if lane_num is None or link_id is None:
            return None
        desired_lane_num = lane_num + 1 if direction == "left" else lane_num - 1
        for candidate in self.lane_map.values():
            if getattr(candidate, "link_id", None) == link_id and getattr(candidate, "lane_num", None) == desired_lane_num:
                return getattr(candidate, "id", None)
        return None

    def _lane_change_completed(self, info):
        if self.lane_change_state is None:
            return True
        if info["speed"] < self.rule_config.lane_change_min_speed and abs(info.get("lane_change_lateral_error", 0.0)) < 0.6:
            return True
        steps_in_lc = self.step_count - self.lane_change_state.start_step
        target_lane_id = self.lane_change_state.target_lane_id
        projection = self._nearest_reference_projection(
            info["x"],
            info["y"],
            self.lane_change_state.target_reference_points,
        ) if self.lane_change_state.target_reference_points else None
        if projection is None:
            # 超时强制完成，避免无参考线时永远卡住
            return steps_in_lc >= 40
        lateral_error = abs(projection["signed_distance"])
        heading_error = abs(info.get("lane_change_heading_error", 0.0))
        lane_matched = bool(target_lane_id and info.get("current_lane_id") == target_lane_id)
        # 正常完成：进入目标车道中心附近
        complete_error = clip(
            self.rule_config.lane_width * self.rule_config.lane_change_complete_offset_ratio,
            0.25,
            0.45,
        )
        converged = lateral_error < complete_error and heading_error < 0.25
        if converged and (lane_matched or steps_in_lc >= 6):
            self.lane_change_state.completion_count += 1
        else:
            self.lane_change_state.completion_count = 0
        return self.lane_change_state.completion_count >= 2

    def _apply_boundary_recovery(self, ste_wheel, lon_acc, info):
        left_boundary = info["left_boundary"]
        right_boundary = info["right_boundary"]
        lane_offset = info["lane_offset"]
        recovery_mag = 0.0
        if left_boundary < BOUNDARY_RECOVERY_HARD:
            recovery_mag = max(recovery_mag, 1.5)
            ste_wheel = min(ste_wheel, -recovery_mag)
            lon_acc = min(lon_acc, self.rule_config.emergency_dec_action)
        elif left_boundary < BOUNDARY_RECOVERY_SOFT:
            recovery_mag = max(recovery_mag, 1.0 + 0.3 * max(lane_offset, 0.0))
            ste_wheel = min(ste_wheel, -recovery_mag)
            lon_acc = min(lon_acc, -1.5)
        if right_boundary < BOUNDARY_RECOVERY_HARD:
            recovery_mag = max(recovery_mag, 1.5)
            ste_wheel = max(ste_wheel, recovery_mag)
            lon_acc = min(lon_acc, self.rule_config.emergency_dec_action)
        elif right_boundary < BOUNDARY_RECOVERY_SOFT:
            recovery_mag = max(recovery_mag, 1.0 + 0.3 * max(-lane_offset, 0.0))
            ste_wheel = max(ste_wheel, recovery_mag)
            lon_acc = min(lon_acc, -1.5)
        return ste_wheel, lon_acc

    def _calc_forward_distance_from_start(self, s, x, y):
        if self.start_s is None:
            return 0.0
        ds = s - self.start_s
        if abs(ds) > 1e-4:
            return float(ds)
        if self.start_x is not None and self.start_y is not None:
            dx = x - self.start_x
            dy = y - self.start_y
            return float(math.sqrt(dx * dx + dy * dy))
        return 0.0

    def _calc_forward_progress_step(self, info):
        if self.prev_s is None:
            return 0.0
        ds = info["s"] - self.prev_s
        if abs(ds) > 1e-4:
            return float(ds)
        if self.prev_x is not None and self.prev_y is not None:
            dx = info["x"] - self.prev_x
            dy = info["y"] - self.prev_y
            dxy = math.sqrt(dx * dx + dy * dy)
            if dxy > 1e-4:
                return float(dxy)
        if USE_SPEED_PROGRESS_FALLBACK:
            speed_progress = max(info.get("speed", 0.0), 0.0) * SIM_STEP_TIME
            if speed_progress > 1e-4:
                return float(speed_progress)
        return 0.0

    def _is_offroad(self, info):
        if info["left_boundary"] < 0.15:
            return True
        if info["right_boundary"] < 0.15:
            return True
        if abs(info["lane_offset"]) > 2.5 * self.rule_config.lane_width:
            return True
        return False

    def _is_stuck(self, info, forward_progress):
        if forward_progress < 0.02 and info["speed"] < 0.5:
            self.stuck_count += 1
        else:
            self.stuck_count = 0
        return self.stuck_count > 50

    def _safety_shield(self, decision, info):
        ste_wheel = self._lane_keep_steer(info) if self.lane_change_state is None else decision.ste_wheel
        lon_acc = decision.lon_acc
        speed = info["speed"]
        front_gap = info["front_gap"]
        front_ttc = info["front_ttc"]
        desired_gap = self.rule_config.idm_min_gap + speed * self.rule_config.idm_time_headway
        if self.lane_change_state is not None:
            # 换道期间允许 IDM 正常跟车，只在高速时限制激进加速
            lon_acc = min(lon_acc, 1.0 if speed > LANE_CHANGE_HIGH_SPEED else 2.0)
        if speed > 1.10 * self.rule_config.max_speed:
            lon_acc = self.rule_config.emergency_dec_action
        elif speed > self.rule_config.max_speed:
            lon_acc = min(lon_acc, -1.5)
        elif speed > 0.95 * self.rule_config.max_speed:
            lon_acc = min(lon_acc, 0.0)
        if front_gap < 4.0 or front_ttc < 1.0:
            lon_acc = min(lon_acc, self.rule_config.emergency_dec_action)
        elif front_gap < max(desired_gap, 8.0) or front_ttc < 1.8:
            lon_acc = min(lon_acc, -1.5)
        elif speed > self.rule_config.target_speed and front_gap < max(10.0, desired_gap):
            lon_acc = min(lon_acc, 0.0)
        if info["left_boundary"] < 0.5:
            ste_wheel = min(ste_wheel, 0.0)
        if info["right_boundary"] < 0.5:
            ste_wheel = max(ste_wheel, 0.0)
        return clip(ste_wheel, -self.rule_config.max_ste_wheel, self.rule_config.max_ste_wheel), clip(lon_acc, -self.rule_config.max_lon_acc, self.rule_config.max_lon_acc)

    def _get_obs_info(self, return_raw=False):
        moving_res = self.simulator.get_vehicle_moving_info([self.ego_id])
        position_res = self.simulator.get_vehicle_position([self.ego_id])
        try:
            perception_res = self.simulator.get_vehicle_perception_info(self.ego_id)
        except Exception:
            perception_res = None
        try:
            boundary_res = self.simulator.get_vehicle_dis_to_link_boundary(self.ego_id)
        except Exception:
            boundary_res = None
        try:
            reference_res = self.simulator.get_vehicle_reference_lines(self.ego_id)
        except Exception:
            reference_res = None

        moving = get_first_dict(moving_res, ["u", "v", "w", "u_acc", "v_acc", "w_acc", "speed", "velocity"], {})
        position = get_first_dict(position_res, ["s", "t", "x", "y", "phi", "heading", "lane_offset", "lane_index", "lane_id", "point"], {})
        position_point = get_first_dict(position, ["x", "y", "z"], {})
        speed = safe_float(moving.get("u", moving.get("speed", moving.get("velocity", 0.0))), 0.0)
        lat_speed = safe_float(moving.get("v"), 0.0)
        yaw_rate = safe_float(moving.get("w"), 0.0)
        acc = safe_float(moving.get("u_acc", moving.get("acc", 0.0)), 0.0)
        s = safe_float(position.get("s"), 0.0)
        x = safe_float(position.get("x", position_point.get("x")), 0.0)
        y = safe_float(position.get("y", position_point.get("y")), 0.0)
        heading = safe_float(position.get("heading", position.get("phi", moving.get("heading", 0.0))), 0.0)
        lateral = safe_float(position.get("t", position.get("lateral", position.get("lane_offset", 0.0))), 0.0)
        lane_offset = safe_float(position.get("lane_offset"), lateral)
        lane_index = position.get("lane_index", None)
        try:
            lane_index = int(lane_index) if lane_index is not None else None
        except Exception:
            lane_index = None

        current_lane_id, allow_left_lane_change, allow_right_lane_change = self._extract_reference_context(
            reference_res,
            lane_index,
            ego_x=x,
            ego_y=y,
        )
        reference_lines = self._extract_reference_lines(reference_res)
        current_ref = self._pick_current_reference_line(reference_lines, current_lane_id, ego_x=x, ego_y=y)
        reference_tracking = self._reference_tracking_error(x, y, heading, current_ref["points"]) if current_ref is not None else None
        if reference_tracking is not None:
            heading_error = reference_tracking["heading_error"]
            lane_offset = reference_tracking["lateral_error"]
            lateral = lane_offset
        else:
            heading_error = self._estimate_heading_error(reference_res, heading)
        left_boundary, right_boundary = self._parse_boundary(boundary_res)
        lane_reference_points = self._lane_reference_points(
            reference_lines,
            current_lane_id,
            heading,
            ego_x=x,
            ego_y=y,
        )
        obstacle_summary, neighbors = parse_obstacles(
            perception_res,
            ego_x=x,
            ego_y=y,
            ego_heading=heading,
            ego_speed=speed,
            config=self.rule_config,
            lane_reference_points=lane_reference_points,
        )
        info = {
            "speed": speed,
            "speed_kmh": speed * 3.6,
            "lat_speed": lat_speed,
            "yaw_rate": yaw_rate,
            "acc": acc,
            "s": s,
            "x": x,
            "y": y,
            "heading": heading,
            "heading_error": heading_error,
            "lateral": lateral,
            "lane_offset": lane_offset,
            "lane_index": lane_index,
            "current_lane_id": current_lane_id,
            "reference_lines": reference_lines,
            "allow_left_lane_change": allow_left_lane_change,
            "allow_right_lane_change": allow_right_lane_change,
            "left_boundary": left_boundary,
            "right_boundary": right_boundary,
            "forward_distance_from_start": self._calc_forward_distance_from_start(s, x, y),
            "total_forward_progress": self.total_forward_progress,
            "neighbors": neighbors,
            "lane_change_in_progress_direction": None if self.lane_change_state is None else self.lane_change_state.direction,
            **obstacle_summary,
        }
        obs = np.array([
            clip(speed / 25.0, -2.0, 2.0),
            clip(lat_speed / 8.0, -2.0, 2.0),
            clip(yaw_rate / 1.0, -2.0, 2.0),
            clip(acc / 5.0, -2.0, 2.0),
            clip(heading_error / math.pi, -1.0, 1.0),
            clip(lane_offset / self.rule_config.lane_width, -2.0, 2.0),
            clip(info["forward_distance_from_start"] / 300.0, -2.0, 3.0),
            clip(self.total_forward_progress / 300.0, 0.0, 3.0),
            0.0,
            clip(left_boundary / self.rule_config.lane_width, 0.0, 3.0),
            clip(right_boundary / self.rule_config.lane_width, 0.0, 3.0),
            clip(obstacle_summary["front_gap"] / 80.0, 0.0, 2.0),
            clip(obstacle_summary["front_ttc"] / 10.0, 0.0, 2.0),
            clip(obstacle_summary["front_rel_speed"] / 20.0, -2.0, 2.0),
            clip(obstacle_summary["left_gap"] / 50.0, 0.0, 2.0),
            clip(obstacle_summary["left_ttc"] / 10.0, 0.0, 2.0),
            clip(obstacle_summary["right_gap"] / 50.0, 0.0, 2.0),
            clip(obstacle_summary["right_ttc"] / 10.0, 0.0, 2.0),
            clip(self.prev_action_id / 4.0, 0.0, 1.0),
            clip(speed / max(self.rule_config.max_speed, 0.1), 0.0, 2.0),
        ], dtype=np.float32)
        if return_raw:
            return obs, info, {
                "moving": moving_res,
                "position": position_res,
                "perception": perception_res,
                "boundary": boundary_res,
                "reference": reference_res,
            }
        return obs, info

    def step(self):
        self.step_count += 1
        _, pre_info = self._get_obs_info()
        cooldown_steps = max(0, self.rule_config.lane_change_cooldown_steps - (self.step_count - self.last_lane_change_step))
        left_ok, left_reason, left_gain = self.rule_policy.evaluate_lane_change("left", pre_info, pre_info.get("neighbors", {}), cooldown_steps)
        right_ok, right_reason, right_gain = self.rule_policy.evaluate_lane_change("right", pre_info, pre_info.get("neighbors", {}), cooldown_steps)
        requested_action = ACTION_KEEP
        if self.lane_change_state is not None:
            requested_action = ACTION_LEFT if self.lane_change_state.direction == "left" else ACTION_RIGHT
        else:
            if right_ok and (not left_ok or right_gain >= left_gain):
                requested_action = ACTION_RIGHT
            elif left_ok:
                requested_action = ACTION_LEFT
        decision = self.rule_policy.decide(requested_action, pre_info, pre_info.get("neighbors", {}), cooldown_steps)
        if self.lane_change_state is None and decision.lane_change_allowed and decision.target_lane in ["left", "right"]:
            target_ref = self._pick_target_reference_line(
                pre_info.get("reference_lines", []),
                pre_info.get("current_lane_id"),
                decision.target_lane,
                pre_info.get("heading", 0.0),
                ego_x=pre_info.get("x"),
                ego_y=pre_info.get("y"),
            )
            self.lane_change_state = LaneChangeState(
                direction=decision.target_lane,
                target_lane_id=self._target_lane_id_from_reference(pre_info.get("current_lane_id"), decision.target_lane),
                start_step=self.step_count,
                target_reference_points=[] if target_ref is None else list(target_ref["points"]),
                physical_direction=None if target_ref is None else self._physical_direction_to_reference(
                    pre_info.get("x"),
                    pre_info.get("y"),
                    pre_info.get("heading", 0.0),
                    target_ref["points"],
                ),
            )
        elif self.lane_change_state is not None and not self.lane_change_state.target_reference_points:
            target_ref = self._pick_target_reference_line(
                pre_info.get("reference_lines", []),
                pre_info.get("current_lane_id"),
                self.lane_change_state.direction,
                pre_info.get("heading", 0.0),
                ego_x=pre_info.get("x"),
                ego_y=pre_info.get("y"),
            )
            if target_ref is not None:
                self.lane_change_state.target_reference_points = list(target_ref["points"])
                self.lane_change_state.physical_direction = self._physical_direction_to_reference(
                    pre_info.get("x"),
                    pre_info.get("y"),
                    pre_info.get("heading", 0.0),
                    target_ref["points"],
                )
        ste_wheel, lon_acc = self._safety_shield(decision, pre_info)
        lane_change_control = self._lane_change_steer(pre_info)
        if lane_change_control is not None:
            ste_wheel = lane_change_control[0]
            pre_info["lane_change_lateral_error"] = lane_change_control[1]
            pre_info["lane_change_heading_error"] = lane_change_control[2]
            self._push_lane_change_planning_path(pre_info)
        ste_wheel, lon_acc = self._apply_boundary_recovery(ste_wheel, lon_acc, pre_info)
        self.simulator.set_vehicle_control_info(self.ego_id, ste_wheel, lon_acc)
        step_res = self.simulator.step()
        platform_running = is_step_running(step_res)
        obs, info = self._get_obs_info()
        info["lane_change_lateral_error"] = 0.0
        info["lane_change_heading_error"] = 0.0
        if self.lane_change_state is not None and self.lane_change_state.target_reference_points:
            projection = self._nearest_reference_projection(info["x"], info["y"], self.lane_change_state.target_reference_points)
            if projection is not None:
                info["lane_change_lateral_error"] = projection["signed_distance"]
                info["lane_change_heading_error"] = normalize_angle(info["heading"] - projection["heading"])
        if (
            self.lane_change_state is not None
            and info["speed"] < self.rule_config.lane_change_min_speed
            and abs(info.get("lane_change_lateral_error", 0.0)) >= 0.6
        ):
            self._clear_lane_change_state()
            info["lane_change_lateral_error"] = 0.0
            info["lane_change_heading_error"] = 0.0
        try:
            collision = detect_collision(self.simulator.get_vehicle_collision_status(self.ego_id))
        except Exception:
            collision = False
        forward_progress = self._calc_forward_progress_step(info)
        self.total_forward_progress += max(forward_progress, 0.0)
        offroad = self._is_offroad(info)
        stuck = self._is_stuck(info, forward_progress)
        forward_done = FORWARD_DISTANCE_DONE_THRESHOLD is not None and self.total_forward_progress >= FORWARD_DISTANCE_DONE_THRESHOLD
        done = False
        done_reason = None
        if collision:
            done = True
            done_reason = "collision"
        elif offroad:
            done = True
            done_reason = "offroad"
        elif forward_done:
            done = True
            done_reason = "forward_distance_done"
        elif stuck:
            done = True
            done_reason = "stuck"
        elif self.step_count >= self.max_episode_steps:
            done = True
            done_reason = "max_steps"
        elif not platform_running:
            done = True
            done_reason = "platform_end"
        if decision.lane_change_allowed and decision.lane_change_reason != "in_progress":
            self.last_lane_change_step = self.step_count
        display_action_id = decision.action_id
        display_target_lane = decision.target_lane
        if self.lane_change_state is not None and decision.action_id in [ACTION_LEFT, ACTION_RIGHT]:
            physical_direction = self.lane_change_state.physical_direction
            if physical_direction in ["left", "right"]:
                display_target_lane = physical_direction
                display_action_id = ACTION_LEFT if physical_direction == "left" else ACTION_RIGHT
        if self.lane_change_state is not None and self._lane_change_completed(info):
            self._clear_lane_change_state()
        info.update({
            "action_id": display_action_id,
            "action_name": ACTION_NAMES[display_action_id],
            "ste_wheel": ste_wheel,
            "lon_acc": lon_acc,
            "idm_acc": decision.idm_acc,
            "lane_change_allowed": decision.lane_change_allowed,
            "lane_change_reason": decision.lane_change_reason,
            "target_lane": display_target_lane,
            "lane_change_state": None if self.lane_change_state is None else self.lane_change_state.direction,
            "forward_progress": forward_progress,
            "total_forward_progress": self.total_forward_progress,
            "collision": collision,
            "offroad": offroad,
            "done_reason": done_reason,
        })
        self.prev_s = info["s"]
        self.prev_x = info["x"]
        self.prev_y = info["y"]
        self.prev_heading = info["heading"]
        self.prev_action_id = decision.action_id
        self.prev_ste_wheel = ste_wheel
        self.prev_lon_acc = lon_acc
        return obs, done, info

    def close(self):
        if self.simulator is not None:
            try:
                self.simulator.stop()
            except Exception:
                pass
            self.simulator = None

    def new_record_id(self):
        return getattr(self.new_record, "new_record_id", None)

    def sim_record_id(self):
        return getattr(self.new_record, "sim_record_id", None)


def run_pure_rule_simulation():
    if not TOKEN:
        raise RuntimeError("请先设置环境变量 QX_TOKEN")
    check_opensim_endpoint(ENDPOINT)
    ensure_log_file(LOG_CSV)

    for ep in range(1, EPISODES + 1):
        env = OpenSimPureRuleEnv(ENDPOINT, TOKEN, TASK_ID, RECORD_ID, MAX_EPISODE_STEPS)
        try:
            _, info = env.reset()
            for step in range(1, MAX_EPISODE_STEPS + 1):
                _, done, info = env.step()
                print(
                    f"[RULE EP {ep} | step {step:04d}] "
                    f"a={info['action_name']}, {info['target_lane']}, "
                    f"reason={info['lane_change_reason']}, "
                    f"speed={info['speed']:.2f}m/s, front_gap={info['front_gap']:.1f}m, "
                    f"front_ttc={info['front_ttc']:.1f}s, steer={info['ste_wheel']:.2f}, acc={info['lon_acc']:.2f}, "
                    f"lc_err={info.get('lane_change_lateral_error', 0.0):.2f}, "
                    f"forward={info['total_forward_progress']:.2f}m, done={done}, reason={info.get('done_reason')}"
                )
                append_log_row(LOG_CSV, [
                    ep, step, info.get("action_id"), info.get("action_name"), info.get("lane_change_allowed"),
                    info.get("lane_change_reason"), info.get("target_lane"), info.get("speed"), info.get("speed_kmh"),
                    info.get("idm_acc"), info.get("lon_acc"), info.get("ste_wheel"), info.get("front_gap"),
                    info.get("front_ttc"), info.get("lane_offset"), info.get("forward_progress"),
                    info.get("total_forward_progress"), info.get("collision"), info.get("offroad"),
                    done, info.get("done_reason"), env.new_record_id(), env.sim_record_id(),
                ])
                if done:
                    break
                if STEP_SLEEP > 0:
                    time.sleep(STEP_SLEEP)
        finally:
            env.close()


if __name__ == "__main__":
    run_pure_rule_simulation()
