from __future__ import annotations

import argparse
import csv
from pathlib import Path
from statistics import mean

from opensim_continuous_env import ContinuousEnvConfig, OpenSimContinuousEnv
from reward import RewardConfig
from runtime_config import resolve_endpoint, resolve_token
from scene_sampler import DEFAULT_SCENARIOS, load_endpoints, load_scene_config, parse_scenarios


def _require_eval_deps():
    try:
        from stable_baselines3 import SAC  # noqa: F401
    except ImportError as exc:
        raise RuntimeError("运行策略评估需要安装 stable-baselines3。") from exc


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="评估 OpenSim 连续控制策略。")
    parser.add_argument("--model", required=True, help="待评估的 SB3 模型路径")
    parser.add_argument(
        "--scene-config",
        default="configs/opensim_eval_scenes.yaml",
        help="评估场景配置文件路径",
    )
    parser.add_argument("--episodes-per-scene", type=int, default=3)
    parser.add_argument(
        "--output-csv",
        default="logs/eval/eval_summary.csv",
        help="评估结果 CSV 输出路径",
    )
    return parser.parse_args()


def main() -> None:
    _require_eval_deps()
    from stable_baselines3 import SAC

    args = parse_args()
    scene_config = load_scene_config(args.scene_config)
    scenarios = parse_scenarios(scene_config.get("scenes")) or list(DEFAULT_SCENARIOS)
    endpoints = load_endpoints(args.scene_config) or [resolve_endpoint(scene_config)]
    token = resolve_token(scene_config)
    max_episode_steps = int(scene_config.get("max_episode_steps", 1000))

    model = SAC.load(args.model)
    episode_rewards: list[float] = []
    episode_progress: list[float] = []
    collision_count = 0
    offroad_count = 0
    rows: list[dict[str, object]] = []

    for scenario in scenarios:
        env = OpenSimContinuousEnv(
            config=ContinuousEnvConfig(
                endpoint=endpoints[0],
                token=token,
                max_episode_steps=max_episode_steps,
                use_safety_shield=True,
                validate_endpoint_on_init=False,
                reward=RewardConfig(),
            ),
            scenario=scenario,
        )
        try:
            for episode_idx in range(args.episodes_per_scene):
                obs, info = env.reset(seed=episode_idx)
                done = False
                total_reward = 0.0
                while not done:
                    action, _ = model.predict(obs, deterministic=True)
                    obs, reward, terminated, truncated, info = env.step(action)
                    total_reward += float(reward)
                    done = terminated or truncated
                episode_rewards.append(total_reward)
                episode_progress.append(float(info.get("total_forward_progress", 0.0)))
                collision_count += int(bool(info.get("collision", False)))
                offroad_count += int(bool(info.get("offroad", False)))
                rows.append(
                    {
                        "scenario_name": scenario.name or f"{scenario.task_id}_{scenario.record_id}",
                        "task_id": scenario.task_id,
                        "record_id": scenario.record_id,
                        "episode_idx": episode_idx,
                        "total_reward": total_reward,
                        "total_forward_progress": float(info.get("total_forward_progress", 0.0)),
                        "speed": float(info.get("speed", 0.0)),
                        "collision": bool(info.get("collision", False)),
                        "offroad": bool(info.get("offroad", False)),
                        "done_reason": info.get("done_reason"),
                    }
                )
        finally:
            env.close()

    total_episodes = max(len(episode_rewards), 1)
    output_csv = Path(args.output_csv)
    output_csv.parent.mkdir(parents=True, exist_ok=True)
    with output_csv.open("w", newline="", encoding="utf-8") as file_obj:
        writer = csv.DictWriter(file_obj, fieldnames=list(rows[0].keys()) if rows else [
            "scenario_name", "task_id", "record_id", "episode_idx", "total_reward",
            "total_forward_progress", "speed", "collision", "offroad", "done_reason",
        ])
        writer.writeheader()
        writer.writerows(rows)

    print(f"model: {Path(args.model)}")
    print(f"episodes: {len(episode_rewards)}")
    print(f"mean_reward: {mean(episode_rewards) if episode_rewards else 0.0:.4f}")
    print(f"mean_progress: {mean(episode_progress) if episode_progress else 0.0:.4f}")
    print(f"collision_rate: {collision_count / total_episodes:.4f}")
    print(f"offroad_rate: {offroad_count / total_episodes:.4f}")
    print(f"summary_csv: {output_csv}")


if __name__ == "__main__":
    main()
