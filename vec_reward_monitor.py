from __future__ import annotations

import csv
from pathlib import Path
import time

import numpy as np
from stable_baselines3.common.monitor import ResultsWriter
from stable_baselines3.common.vec_env.base_vec_env import VecEnv, VecEnvObs, VecEnvStepReturn, VecEnvWrapper


class VecRewardMonitor(VecEnvWrapper):
    def __init__(
        self,
        venv: VecEnv,
        *,
        monitor_path: str | Path | None,
        component_path: str | Path | None,
        component_keys: tuple[str, ...],
        override_existing: bool = True,
    ):
        super().__init__(venv)
        self.t_start = time.time()
        self.component_keys = component_keys
        self.monitor_writer = None
        if monitor_path:
            self.monitor_writer = ResultsWriter(
                str(monitor_path),
                header={"t_start": self.t_start, "env_id": "None"},
                override_existing=override_existing,
            )
        self.component_path = component_path
        self.component_fieldnames = [
            "episode_idx", "env_idx", "task_id", "scenario_name", "done_reason", "l", "t",
            *component_keys,
        ]
        self.component_file = None
        self.component_writer = None
        self.episode_count = 0
        if component_path:
            component_target = Path(component_path)
            component_target.parent.mkdir(parents=True, exist_ok=True)
            if component_target.exists() and not override_existing:
                with component_target.open("r", encoding="utf-8", newline="") as file_obj:
                    self.episode_count = sum(1 for _ in csv.DictReader(file_obj))
            mode = "w" if override_existing or not component_target.exists() else "a"
            self.component_file = component_target.open(mode, encoding="utf-8", newline="")
            self.component_writer = csv.DictWriter(self.component_file, fieldnames=self.component_fieldnames)
            if mode == "w":
                self.component_writer.writeheader()
                self.component_file.flush()
        self.episode_returns = np.zeros(self.num_envs, dtype=np.float32)
        self.episode_lengths = np.zeros(self.num_envs, dtype=np.int32)
        self.component_sums = {key: np.zeros(self.num_envs, dtype=np.float32) for key in component_keys}

    def reset(self) -> VecEnvObs:
        obs = self.venv.reset()
        self.episode_returns.fill(0.0)
        self.episode_lengths.fill(0)
        for values in self.component_sums.values():
            values.fill(0.0)
        return obs

    def step_wait(self) -> VecEnvStepReturn:
        obs, rewards, dones, infos = self.venv.step_wait()
        self.episode_returns += rewards
        self.episode_lengths += 1
        for key, values in self.component_sums.items():
            values += np.asarray([float(info.get(key, 0.0)) for info in infos], dtype=np.float32)
        new_infos = list(infos[:])
        for env_idx, done in enumerate(dones):
            if not done:
                continue
            info = infos[env_idx].copy()
            ep_info = {
                "r": float(self.episode_returns[env_idx]),
                "l": int(self.episode_lengths[env_idx]),
                "t": round(time.time() - self.t_start, 6),
            }
            info["episode"] = ep_info
            if self.monitor_writer is not None:
                self.monitor_writer.write_row(ep_info)
            if self.component_writer is not None:
                scenario = info.get("scenario") or {}
                row = {
                    "episode_idx": self.episode_count,
                    "env_idx": env_idx,
                    "task_id": int(scenario.get("task_id", -1)),
                    "scenario_name": str(scenario.get("name") or f"task{scenario.get('task_id', -1)}"),
                    "done_reason": str(info.get("done_reason") or ""),
                    "l": ep_info["l"],
                    "t": ep_info["t"],
                }
                for key in self.component_keys:
                    row[key] = float(self.component_sums[key][env_idx])
                self.component_writer.writerow(row)
                self.component_file.flush()
            self.episode_count += 1
            self.episode_returns[env_idx] = 0.0
            self.episode_lengths[env_idx] = 0
            for values in self.component_sums.values():
                values[env_idx] = 0.0
            new_infos[env_idx] = info
        return obs, rewards, dones, new_infos

    def close(self) -> None:
        if self.monitor_writer is not None:
            self.monitor_writer.close()
        if self.component_file is not None:
            self.component_file.close()
        self.venv.close()
