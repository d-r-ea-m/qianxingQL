from __future__ import annotations

from collections import deque
from contextlib import contextmanager
from dataclasses import asdict, dataclass
import math
import os
import queue
import random
from types import SimpleNamespace
import time
from typing import Any

import gymnasium as gym
from gymnasium import spaces
import numpy as np
from lasvsim_openapi.simulator import SimulatorConfig

from continuous_action_adapter import ContinuousActionConfig, adapt_continuous_action
from observation_builder import build_continuous_observation
from reward import RewardCalculator, RewardConfig
from run_opensim_local_rule_idm_mobil import (
    ENDPOINT,
    MAX_EPISODE_STEPS,
    OpenSimPureRuleEnv,
    TOKEN,
    check_opensim_endpoint,
    clip,
    detect_collision,
    is_step_running,
    to_plain,
)
from scene_sampler import DEFAULT_SCENARIOS, ScenarioSampler, ScenarioSpec


@dataclass(frozen=True)
class ContinuousEnvConfig:
    endpoint: str = ENDPOINT
    token: str = TOKEN
    max_episode_steps: int = MAX_EPISODE_STEPS
    use_safety_shield: bool = True
    validate_endpoint_on_init: bool = False
    worker_index: int = 0
    create_simulator_retries: int = 6
    create_simulator_backoff_seconds: float = 1.0
    create_simulator_backoff_scale: float = 1.8
    serialize_simulator_create: bool = True
    simulator_create_parallelism: int = 1
    simulator_create_lock_path: str = "/tmp/qx_opensim_create.lock"
    create_simulator_min_interval_seconds: float = 0.0
    reset_stagger_seconds: float = 0.10
    reset_max_attempts: int = 0
    reset_retry_delay_seconds: float = 5.0
    prepared_record_queue: Any | None = None
    prepared_record_timeout_seconds: float = 180.0
    action_adapter: ContinuousActionConfig = ContinuousActionConfig()
    reward: RewardConfig = RewardConfig()


class OpenSimContinuousEnv(OpenSimPureRuleEnv, gym.Env):
    metadata = {"render_modes": []}

    def __init__(
        self,
        *,
        config: ContinuousEnvConfig | None = None,
        scenario: ScenarioSpec | None = None,
        scenarios: list[ScenarioSpec] | None = None,
        seed: int | None = None,
    ):
        self.config = config or ContinuousEnvConfig()
        self.scenario_sampler = ScenarioSampler(
            scenarios or ([scenario] if scenario is not None else list(DEFAULT_SCENARIOS)),
            seed=seed,
        )
        self.current_scenario = scenario
        initial_scenario = scenario or self.scenario_sampler.sample()

        if self.config.validate_endpoint_on_init:
            check_opensim_endpoint(self.config.endpoint)

        super().__init__(
            endpoint=self.config.endpoint,
            token=self.config.token,
            task_id=initial_scenario.task_id,
            record_id=initial_scenario.record_id,
            max_episode_steps=self.config.max_episode_steps,
        )

        self.reward_calculator = RewardCalculator(self.config.reward)
        self.action_history: deque[tuple[float, float]] = deque(maxlen=3)
        self.last_raw_action = (0.0, 0.0)
        self._has_reset_once = False

        self.action_space = spaces.Box(
            low=np.array([-1.0, -1.0], dtype=np.float32),
            high=np.array([1.0, 1.0], dtype=np.float32),
            dtype=np.float32,
        )
        self.observation_space = spaces.Box(
            low=-np.ones(24, dtype=np.float32) * 10.0,
            high=np.ones(24, dtype=np.float32) * 10.0,
            dtype=np.float32,
        )

    def _select_scenario(self) -> ScenarioSpec:
        self.current_scenario = self.scenario_sampler.sample()
        self.task_id = self.current_scenario.task_id
        self.record_id = self.current_scenario.record_id
        return self.current_scenario

    def _reset_action_history(self) -> None:
        self.action_history.clear()
        for _ in range(3):
            self.action_history.append((0.0, 0.0))
        self.last_raw_action = (0.0, 0.0)

    def _build_observation(self, info: dict[str, Any]) -> np.ndarray:
        return build_continuous_observation(
            info,
            lane_width=self.rule_config.lane_width,
            max_speed=self.rule_config.max_speed,
            action_history=self.action_history,
        )

    @contextmanager
    def _simulator_create_lock(self):
        if not self.config.serialize_simulator_create:
            yield
            return
        lock_file = None
        try:
            import fcntl

            slot_count = max(1, int(self.config.simulator_create_parallelism))
            lock_dir = os.path.dirname(self.config.simulator_create_lock_path)
            if lock_dir:
                os.makedirs(lock_dir, exist_ok=True)
            while lock_file is None:
                for slot_idx in range(slot_count):
                    slot_path = (
                        self.config.simulator_create_lock_path
                        if slot_count == 1
                        else f"{self.config.simulator_create_lock_path}.{slot_idx}"
                    )
                    candidate = open(slot_path, "a+", encoding="utf-8")
                    try:
                        fcntl.flock(candidate.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                        lock_file = candidate
                        break
                    except BlockingIOError:
                        candidate.close()
                if lock_file is None:
                    time.sleep(0.10)
            yield
        finally:
            if lock_file is not None:
                try:
                    import fcntl

                    fcntl.flock(lock_file.fileno(), fcntl.LOCK_UN)
                finally:
                    lock_file.close()

    def _create_simulator_state_path(self) -> str:
        return f"{self.config.simulator_create_lock_path}.state"

    def _respect_create_min_interval(self) -> None:
        min_interval = max(0.0, float(self.config.create_simulator_min_interval_seconds))
        if min_interval <= 0.0:
            return
        state_path = self._create_simulator_state_path()
        last_ts = 0.0
        try:
            with open(state_path, "r", encoding="utf-8") as file_obj:
                text = file_obj.read().strip()
                if text:
                    last_ts = float(text)
        except FileNotFoundError:
            last_ts = 0.0
        elapsed = time.time() - last_ts
        if elapsed < min_interval:
            time.sleep(min_interval - elapsed)

    def _mark_create_attempt(self) -> None:
        with open(self._create_simulator_state_path(), "w", encoding="utf-8") as file_obj:
            file_obj.write(f"{time.time():.6f}")

    def _consume_prepared_record(self) -> dict[str, Any]:
        if self.config.prepared_record_queue is None:
            raise RuntimeError("prepared_record_queue 未配置")
        timeout = max(1.0, float(self.config.prepared_record_timeout_seconds))
        try:
            prepared = self.config.prepared_record_queue.get(timeout=timeout)
        except queue.Empty as exc:
            raise RuntimeError(
                f"worker {self.config.worker_index:02d} waited {timeout:.1f}s but no prepared record arrived"
            ) from exc
        if not isinstance(prepared, dict):
            raise RuntimeError(f"prepared record payload 非法: {prepared!r}")
        return prepared

    def _create_simulator_from_prepared_record(self, prepared: dict[str, Any]) -> None:
        if self.simulator is not None:
            try:
                self.simulator.stop()
            except Exception:
                pass
            self.simulator = None

        self.current_scenario = ScenarioSpec(
            task_id=int(prepared["task_id"]),
            record_id=int(prepared["record_id"]),
            name=prepared.get("name"),
        )
        self.task_id = self.current_scenario.task_id
        self.record_id = self.current_scenario.record_id
        self.new_record = SimpleNamespace(
            scen_id=prepared["scen_id"],
            scen_ver=prepared["scen_ver"],
            sim_record_id=prepared["sim_record_id"],
            new_record_id=prepared["new_record_id"],
        )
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
            raise RuntimeError("当前剧本没有测试车辆，无法运行连续控制仿真")
        self.ego_id = ids[0]
        self._load_hd_map()

    def _create_simulator(self):
        if self.config.prepared_record_queue is not None:
            prepared = self._consume_prepared_record()
            self._create_simulator_from_prepared_record(prepared)
            return
        max_retries = max(1, int(self.config.create_simulator_retries))
        delay = max(0.0, float(self.config.create_simulator_backoff_seconds))
        last_exc: Exception | None = None
        for attempt in range(1, max_retries + 1):
            try:
                with self._simulator_create_lock():
                    self._respect_create_min_interval()
                    try:
                        super()._create_simulator()
                    finally:
                        self._mark_create_attempt()
                return
            except Exception as exc:
                last_exc = exc
                if attempt >= max_retries:
                    break
                sleep_seconds = delay * (self.config.create_simulator_backoff_scale ** (attempt - 1))
                sleep_seconds += random.uniform(0.0, 0.25)
                print(
                    f"[worker {self.config.worker_index:02d}] create_simulator attempt "
                    f"{attempt}/{max_retries} failed on endpoint {self.endpoint}: {exc}. "
                    f"retry in {sleep_seconds:.2f}s"
                )
                time.sleep(sleep_seconds)
        raise RuntimeError(
            f"worker {self.config.worker_index:02d} failed to create simulator after "
            f"{max_retries} attempts on endpoint {self.endpoint}"
        ) from last_exc

    def _wait_before_reset(self) -> None:
        base = max(0.0, float(self.config.reset_stagger_seconds))
        if base <= 0.0:
            return
        if not self._has_reset_once:
            sleep_seconds = base * float(self.config.worker_index)
        else:
            sleep_seconds = random.uniform(0.0, base)
        if sleep_seconds > 0.0:
            time.sleep(sleep_seconds)

    def _normalize_executed_action(self, ste_wheel: float, lon_acc: float) -> tuple[float, float]:
        return (
            clip(ste_wheel / max(self.rule_config.max_ste_wheel, 1e-6), -1.0, 1.0),
            clip(lon_acc / max(self.rule_config.max_lon_acc, 1e-6), -1.0, 1.0),
        )

    def _base_lane_keep_steer(self, info: dict[str, Any]) -> float:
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
        alpha = self.rule_policy.config.steer_sign * (target_bearing - info["heading"])
        alpha = math.atan2(math.sin(alpha), math.cos(alpha))
        cross_track_term = math.atan2(0.45 * tracking["lateral_error"], max(info["speed"], 4.0))
        raw_steer = 0.85 * alpha - 0.10 * tracking["heading_error"] - 0.30 * cross_track_term
        return clip(raw_steer, -0.45, 0.45)

    def _apply_safety_shield(
        self,
        ste_wheel: float,
        lon_acc: float,
        info: dict[str, Any],
    ) -> tuple[float, float, dict[str, Any]]:
        shield_triggered = False
        reasons: list[str] = []
        speed = float(info.get("speed", 0.0))
        front_gap = float(info.get("front_gap", 100.0))
        front_ttc = float(info.get("front_ttc", math.inf))
        desired_gap = self.rule_config.idm_min_gap + speed * self.rule_config.idm_time_headway

        if speed > 1.10 * self.rule_config.max_speed:
            lon_acc = min(lon_acc, self.rule_config.emergency_dec_action)
            shield_triggered = True
            reasons.append("overspeed_hard")
        elif speed > self.rule_config.max_speed:
            lon_acc = min(lon_acc, -1.5)
            shield_triggered = True
            reasons.append("overspeed_soft")
        elif speed > 0.95 * self.rule_config.max_speed:
            lon_acc = min(lon_acc, 0.0)
            shield_triggered = True
            reasons.append("overspeed_hold")

        if front_gap < 4.0 or front_ttc < 1.0:
            lon_acc = min(lon_acc, self.rule_config.emergency_dec_action)
            shield_triggered = True
            reasons.append("front_emergency")
        elif front_gap < max(desired_gap, 8.0) or front_ttc < 1.8:
            lon_acc = min(lon_acc, -1.5)
            shield_triggered = True
            reasons.append("front_soft_brake")
        elif speed > self.rule_config.target_speed and front_gap < max(10.0, desired_gap):
            lon_acc = min(lon_acc, 0.0)
            shield_triggered = True
            reasons.append("front_hold")

        if float(info.get("left_boundary", 10.0)) < 0.5:
            ste_wheel = min(ste_wheel, 0.0)
            shield_triggered = True
            reasons.append("left_boundary")
        if float(info.get("right_boundary", 10.0)) < 0.5:
            ste_wheel = max(ste_wheel, 0.0)
            shield_triggered = True
            reasons.append("right_boundary")

        ste_wheel, lon_acc = self._apply_boundary_recovery(ste_wheel, lon_acc, info)
        ste_wheel = clip(ste_wheel, -self.rule_config.max_ste_wheel, self.rule_config.max_ste_wheel)
        lon_acc = clip(lon_acc, -self.rule_config.max_lon_acc, self.rule_config.max_lon_acc)
        return ste_wheel, lon_acc, {
            "shield_triggered": shield_triggered,
            "shield_reasons": reasons,
        }

    def _resolve_done(self, platform_running: bool, collision: bool, offroad: bool, stuck: bool) -> tuple[bool, bool, str | None]:
        if collision:
            return True, False, "collision"
        if offroad:
            return True, False, "offroad"
        if stuck:
            return True, False, "stuck"
        if self.step_count >= self.max_episode_steps:
            return False, True, "max_steps"
        if not platform_running:
            return False, True, "platform_end"
        return False, False, None

    def reset(self, *, seed: int | None = None, options: dict | None = None):
        gym.Env.reset(self, seed=seed)
        if seed is not None:
            self.scenario_sampler = ScenarioSampler(self.scenario_sampler.scenarios, seed=seed)
        if self.config.prepared_record_queue is None:
            self._select_scenario()
        else:
            self.current_scenario = None
        self._reset_action_history()
        max_attempts = int(self.config.reset_max_attempts)
        attempt = 0
        while True:
            attempt += 1
            self._wait_before_reset()
            try:
                _, info = OpenSimPureRuleEnv.reset(self)
                break
            except Exception as exc:
                try:
                    self.close()
                except Exception:
                    pass
                if max_attempts > 0 and attempt >= max_attempts:
                    raise RuntimeError(
                        f"worker {self.config.worker_index:02d} reset failed after {attempt} attempts"
                    ) from exc
                sleep_seconds = max(0.0, float(self.config.reset_retry_delay_seconds)) + random.uniform(0.0, 0.5)
                print(
                    f"[worker {self.config.worker_index:02d}] reset attempt {attempt} failed: {exc}. "
                    f"retry in {sleep_seconds:.2f}s"
                )
                time.sleep(sleep_seconds)
        self._has_reset_once = True
        info["scenario"] = asdict(self.current_scenario) if self.current_scenario is not None else None
        obs = self._build_observation(info)
        return obs, info

    def step(self, action: np.ndarray):
        action = np.asarray(action, dtype=np.float32).reshape(2)
        action = np.clip(action, self.action_space.low, self.action_space.high)
        self.last_raw_action = (float(action[0]), float(action[1]))

        self.step_count += 1
        _, prev_info = self._get_obs_info()
        base_steer = self._base_lane_keep_steer(prev_info)
        prev_steer = float(self.prev_ste_wheel)
        prev_acc = float(self.prev_lon_acc)
        front_blocked = self.reward_calculator.is_blocked(prev_info)
        ste_wheel, lon_acc = adapt_continuous_action(
            raw_action=self.last_raw_action,
            previous_action=(prev_steer, prev_acc),
            base_steer=base_steer,
            front_blocked=front_blocked,
            max_ste_wheel=self.rule_config.max_ste_wheel,
            max_lon_acc=self.rule_config.max_lon_acc,
            config=self.config.action_adapter,
        )
        if self.config.use_safety_shield:
            ste_wheel, lon_acc, shield_info = self._apply_safety_shield(ste_wheel, lon_acc, prev_info)
        else:
            shield_info = {"shield_triggered": False, "shield_reasons": []}
            ste_wheel = clip(ste_wheel, -self.rule_config.max_ste_wheel, self.rule_config.max_ste_wheel)
            lon_acc = clip(lon_acc, -self.rule_config.max_lon_acc, self.rule_config.max_lon_acc)

        self.simulator.set_vehicle_control_info(self.ego_id, ste_wheel, lon_acc)
        step_res = self.simulator.step()
        platform_running = is_step_running(step_res)

        _, info = self._get_obs_info()
        forward_progress = self._calc_forward_progress_step(info)
        self.total_forward_progress += max(forward_progress, 0.0)
        info["forward_progress"] = forward_progress
        info["total_forward_progress"] = self.total_forward_progress

        offroad = self._is_offroad(info)
        stuck = self._is_stuck(info, forward_progress)
        try:
            collision = detect_collision(self.simulator.get_vehicle_collision_status(self.ego_id))
        except Exception:
            collision = False

        terminated, truncated, done_reason = self._resolve_done(platform_running, collision, offroad, stuck)
        executed_action = self._normalize_executed_action(ste_wheel, lon_acc)
        prev_executed_action = self.action_history[-1]
        reward, reward_components = self.reward_calculator.compute(
            prev_info=prev_info,
            info={**info, "done_reason": done_reason},
            raw_action=self.last_raw_action,
            executed_action=executed_action,
            prev_executed_action=prev_executed_action,
            terminated=terminated,
            truncated=truncated,
        )

        self.action_history.append(executed_action)
        info.update(
            {
                "scenario": asdict(self.current_scenario) if self.current_scenario is not None else None,
                "raw_action": self.last_raw_action,
                "executed_action": executed_action,
                "ste_wheel": ste_wheel,
                "lon_acc": lon_acc,
                "collision": collision,
                "offroad": offroad,
                "done_reason": done_reason,
                **shield_info,
                **reward_components,
            }
        )
        obs = self._build_observation(info)

        self.prev_s = info["s"]
        self.prev_x = info["x"]
        self.prev_y = info["y"]
        self.prev_heading = info["heading"]
        self.prev_ste_wheel = ste_wheel
        self.prev_lon_acc = lon_acc

        return obs, reward, terminated, truncated, info


def make_env_from_os_environ() -> OpenSimContinuousEnv:
    endpoint = os.getenv("QX_OPENSIM_ENDPOINT", ENDPOINT)
    token = os.getenv("QX_TOKEN", TOKEN)
    config = ContinuousEnvConfig(endpoint=endpoint, token=token)
    return OpenSimContinuousEnv(config=config)
