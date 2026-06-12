from __future__ import annotations

import argparse
import csv
from pathlib import Path

from opensim_continuous_env import ContinuousEnvConfig, OpenSimContinuousEnv
from reward import RewardConfig
from runtime_config import resolve_endpoint, resolve_token
from scene_sampler import DEFAULT_SCENARIOS, load_endpoints, load_scene_config, parse_scenarios, scenario_label


def _require_eval_deps():
    try:
        from stable_baselines3 import SAC  # noqa: F401
    except ImportError as exc:
        raise RuntimeError("导出策略轨迹需要安装 stable-baselines3。") from exc


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="导出单个 episode 的策略轨迹。")
    parser.add_argument("--model", required=True, help="待评估的 SB3 模型路径")
    parser.add_argument(
        "--scene-config",
        default="configs/opensim_eval_scenes.yaml",
        help="评估场景配置文件路径",
    )
    parser.add_argument("--scenario-index", type=int, default=0, help="场景列表中的索引")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--max-steps", type=int, default=1000)
    parser.add_argument("--output-csv", default="logs/traces/policy_trace.csv")
    return parser.parse_args()


def main() -> None:
    _require_eval_deps()
    from stable_baselines3 import SAC

    args = parse_args()
    scene_config = load_scene_config(args.scene_config)
    scenarios = parse_scenarios(scene_config.get("scenes")) or list(DEFAULT_SCENARIOS)
    if args.scenario_index < 0 or args.scenario_index >= len(scenarios):
        raise IndexError(f"scenario-index 超出范围: {args.scenario_index}")
    scenario = scenarios[args.scenario_index]
    endpoints = load_endpoints(args.scene_config) or [resolve_endpoint(scene_config)]
    token = resolve_token(scene_config)
    max_episode_steps = int(scene_config.get("max_episode_steps", args.max_steps))

    model = SAC.load(args.model)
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
        seed=args.seed,
    )

    rows: list[dict[str, object]] = []
    try:
        obs, info = env.reset(seed=args.seed)
        for step_idx in range(args.max_steps):
            action, _ = model.predict(obs, deterministic=True)
            obs, reward, terminated, truncated, info = env.step(action)
            rows.append(
                {
                    "step": step_idx,
                    "x": float(info.get("x", 0.0)),
                    "y": float(info.get("y", 0.0)),
                    "speed": float(info.get("speed", 0.0)),
                    "lane_offset": float(info.get("lane_offset", 0.0)),
                    "heading_error": float(info.get("heading_error", 0.0)),
                    "front_gap": float(info.get("front_gap", 0.0)),
                    "front_ttc": float(info.get("front_ttc", 0.0)),
                    "left_boundary": float(info.get("left_boundary", 0.0)),
                    "right_boundary": float(info.get("right_boundary", 0.0)),
                    "reward_total": float(info.get("reward_total", reward)),
                    "progress_reward": float(info.get("progress_reward", 0.0)),
                    "speed_reward": float(info.get("speed_reward", 0.0)),
                    "center_reward": float(info.get("center_reward", 0.0)),
                    "heading_reward": float(info.get("heading_reward", 0.0)),
                    "blocked_bonus": float(info.get("blocked_bonus", 0.0)),
                    "lane_penalty": float(info.get("lane_penalty", 0.0)),
                    "heading_penalty": float(info.get("heading_penalty", 0.0)),
                    "control_penalty": float(info.get("control_penalty", 0.0)),
                    "smooth_penalty": float(info.get("smooth_penalty", 0.0)),
                    "stability_penalty": float(info.get("stability_penalty", 0.0)),
                    "safety_penalty": float(info.get("safety_penalty", 0.0)),
                    "terminal_reward": float(info.get("terminal_reward", 0.0)),
                    "raw_steer_action": float(info.get("raw_action", (0.0, 0.0))[0]),
                    "raw_acc_action": float(info.get("raw_action", (0.0, 0.0))[1]),
                    "executed_steer_action": float(info.get("executed_action", (0.0, 0.0))[0]),
                    "executed_acc_action": float(info.get("executed_action", (0.0, 0.0))[1]),
                    "shield_triggered": bool(info.get("shield_triggered", False)),
                    "collision": bool(info.get("collision", False)),
                    "offroad": bool(info.get("offroad", False)),
                    "done_reason": info.get("done_reason"),
                }
            )
            if terminated or truncated:
                break
    finally:
        env.close()

    output_csv = Path(args.output_csv)
    output_csv.parent.mkdir(parents=True, exist_ok=True)
    with output_csv.open("w", newline="", encoding="utf-8") as file_obj:
        writer = csv.DictWriter(file_obj, fieldnames=list(rows[0].keys()) if rows else [])
        if rows:
            writer.writeheader()
            writer.writerows(rows)
    print(f"trace_csv: {output_csv}")
    print(f"steps: {len(rows)}")
    print(f"scenario: {scenario_label(scenario)}")


if __name__ == "__main__":
    main()
