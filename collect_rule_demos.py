from __future__ import annotations

import argparse
from collections import deque
from pathlib import Path

import numpy as np

from demo_dataset import save_transitions
from observation_builder import build_continuous_observation
from reward import RewardCalculator, RewardConfig
from run_opensim_local_rule_idm_mobil import ENDPOINT, MAX_EPISODE_STEPS, OpenSimPureRuleEnv, TOKEN, check_opensim_endpoint
from scene_sampler import DEFAULT_SCENARIOS, load_scene_config, parse_scenarios


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="使用规则策略采集演示数据。")
    parser.add_argument(
        "--scene-config",
        default="configs/opensim_train_scenes.yaml",
        help="场景配置文件路径",
    )
    parser.add_argument("--episodes-per-scene", type=int, default=5)
    parser.add_argument("--max-steps", type=int, default=MAX_EPISODE_STEPS)
    parser.add_argument("--endpoint", default=ENDPOINT)
    parser.add_argument("--token", default=TOKEN)
    parser.add_argument("--output", default="data/demos/rule_demos.npz")
    return parser.parse_args()


def normalize_action(info: dict, env: OpenSimPureRuleEnv) -> tuple[float, float]:
    max_steer = max(env.rule_config.max_ste_wheel, 1e-6)
    max_acc = max(env.rule_config.max_lon_acc, 1e-6)
    return (
        float(np.clip(float(info.get("ste_wheel", 0.0)) / max_steer, -1.0, 1.0)),
        float(np.clip(float(info.get("lon_acc", 0.0)) / max_acc, -1.0, 1.0)),
    )


def main() -> None:
    args = parse_args()
    config = load_scene_config(args.scene_config)
    scenarios = parse_scenarios(config.get("scenes")) or list(DEFAULT_SCENARIOS)
    check_opensim_endpoint(args.endpoint)

    reward_calculator = RewardCalculator(RewardConfig())
    obs_list: list[np.ndarray] = []
    next_obs_list: list[np.ndarray] = []
    action_list: list[np.ndarray] = []
    reward_list: list[float] = []
    done_list: list[bool] = []
    task_id_list: list[int] = []
    record_id_list: list[int] = []
    episode_id_list: list[int] = []
    step_id_list: list[int] = []

    episode_counter = 0
    for scenario in scenarios:
        for local_episode in range(args.episodes_per_scene):
            episode_counter += 1
            env = OpenSimPureRuleEnv(
                endpoint=args.endpoint,
                token=args.token,
                task_id=scenario.task_id,
                record_id=scenario.record_id,
                max_episode_steps=args.max_steps,
            )
            try:
                _, prev_info = env.reset()
                prev_action = (0.0, 0.0)
                action_history: deque[tuple[float, float]] = deque([(0.0, 0.0)] * 3, maxlen=3)
                for step_idx in range(args.max_steps):
                    obs = build_continuous_observation(
                        prev_info,
                        lane_width=env.rule_config.lane_width,
                        max_speed=env.rule_config.max_speed,
                        action_history=action_history,
                    )
                    next_obs, done, info = env.step()
                    executed_action = normalize_action(info, env)
                    action_history.append(executed_action)
                    next_obs = build_continuous_observation(
                        info,
                        lane_width=env.rule_config.lane_width,
                        max_speed=env.rule_config.max_speed,
                        action_history=action_history,
                    )
                    reward, _ = reward_calculator.compute(
                        prev_info=prev_info,
                        info=info,
                        raw_action=executed_action,
                        executed_action=executed_action,
                        prev_executed_action=prev_action,
                        terminated=bool(done),
                        truncated=False,
                    )
                    obs_list.append(np.asarray(obs, dtype=np.float32))
                    next_obs_list.append(np.asarray(next_obs, dtype=np.float32))
                    action_list.append(np.asarray(executed_action, dtype=np.float32))
                    reward_list.append(float(reward))
                    done_list.append(bool(done))
                    task_id_list.append(int(scenario.task_id))
                    record_id_list.append(int(scenario.record_id))
                    episode_id_list.append(int(episode_counter))
                    step_id_list.append(int(step_idx))
                    prev_info = info
                    prev_action = executed_action
                    if done:
                        break
            finally:
                env.close()

            print(
                f"[demo] scenario={scenario.name or f'{scenario.task_id}_{scenario.record_id}'} "
                f"episode={local_episode + 1}/{args.episodes_per_scene}"
            )

    transitions = {
        "obs": np.asarray(obs_list, dtype=np.float32),
        "action": np.asarray(action_list, dtype=np.float32),
        "reward": np.asarray(reward_list, dtype=np.float32),
        "next_obs": np.asarray(next_obs_list, dtype=np.float32),
        "done": np.asarray(done_list, dtype=np.bool_),
        "task_id": np.asarray(task_id_list, dtype=np.int32),
        "record_id": np.asarray(record_id_list, dtype=np.int32),
        "episode_id": np.asarray(episode_id_list, dtype=np.int32),
        "step_id": np.asarray(step_id_list, dtype=np.int32),
        "scenario_names": np.asarray(
            [
                (scenario.name or f"{scenario.task_id}_{scenario.record_id}")
                for scenario in scenarios
            ],
            dtype="<U64",
        ),
    }
    save_transitions(args.output, transitions)
    print(f"saved {len(obs_list)} transitions to {Path(args.output)}")


if __name__ == "__main__":
    main()
