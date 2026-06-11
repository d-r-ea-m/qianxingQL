from __future__ import annotations

import argparse
from pathlib import Path
import subprocess
import sys
from typing import Sequence

import numpy as np

from demo_dataset import save_transitions, summarize_transitions


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="串联规则演示、BC、SAC、评估与可视化的一键脚本。")
    parser.add_argument(
        "--mode",
        choices=["full", "smoke", "dry-run"],
        default="smoke",
        help="full 为真实流水线，smoke 为最小化测试，dry-run 只打印命令。",
    )
    parser.add_argument("--python", default=sys.executable, help="用于执行子脚本的 Python 路径")
    parser.add_argument("--scene-config", default="configs/opensim_train_scenes.yaml")
    parser.add_argument("--eval-scene-config", default="configs/opensim_eval_scenes.yaml")
    parser.add_argument("--train-config", default="configs/opensim_sac.yaml")
    parser.add_argument("--demo-output", default="data/demos/rule_demos_pipeline.npz")
    parser.add_argument("--bc-output", default="data/models/bc_policy_pipeline.pt")
    parser.add_argument("--trace-output", default="logs/traces/pipeline_trace.csv")
    parser.add_argument("--skip-demo", action="store_true")
    parser.add_argument("--skip-bc", action="store_true")
    parser.add_argument("--skip-train", action="store_true")
    parser.add_argument("--skip-eval", action="store_true")
    parser.add_argument("--skip-plot", action="store_true")
    return parser.parse_args()


def run_command(command: Sequence[str], *, dry_run: bool) -> None:
    printable = " ".join(command)
    print(f"$ {printable}")
    if dry_run:
        return
    subprocess.run(command, check=True)


def create_smoke_dataset(path: str | Path) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(0)
    obs = rng.normal(size=(64, 24)).astype(np.float32)
    action = np.tanh(rng.normal(size=(64, 2))).astype(np.float32)
    next_obs = (obs + 0.01 * rng.normal(size=(64, 24))).astype(np.float32)
    reward = rng.normal(size=(64,)).astype(np.float32)
    done = np.zeros((64,), dtype=np.bool_)
    save_transitions(
        target,
        {
            "obs": obs,
            "action": action,
            "next_obs": next_obs,
            "reward": reward,
            "done": done,
            "task_id": np.zeros((64,), dtype=np.int32),
            "record_id": np.zeros((64,), dtype=np.int32),
            "episode_id": np.zeros((64,), dtype=np.int32),
            "step_id": np.arange(64, dtype=np.int32),
        },
    )
    print(f"created smoke dataset: {summarize_transitions(target)}")


def main() -> None:
    args = parse_args()
    root = Path(__file__).resolve().parent
    dry_run = args.mode == "dry-run"
    smoke = args.mode == "smoke"

    demo_output = str(root / args.demo_output)
    bc_output = str(root / args.bc_output)
    trace_output = str(root / args.trace_output)
    train_config = str(root / args.train_config)
    scene_config = str(root / args.scene_config)
    eval_scene_config = str(root / args.eval_scene_config)

    if smoke and not args.skip_demo:
        create_smoke_dataset(demo_output)
    elif not args.skip_demo:
        run_command(
            [
                args.python,
                str(root / "collect_rule_demos.py"),
                "--scene-config",
                scene_config,
                "--episodes-per-scene",
                "1",
                "--max-steps",
                "20" if smoke else "1000",
                "--output",
                demo_output,
            ],
            dry_run=dry_run,
        )

    if not args.skip_bc:
        run_command(
            [
                args.python,
                str(root / "bc_pretrain.py"),
                "--dataset",
                demo_output,
                "--output",
                bc_output,
                "--epochs",
                "1" if smoke else "30",
                "--batch-size",
                "32" if smoke else "256",
                "--hidden-dim",
                "256",
                "--output-format",
                "sac_actor",
            ],
            dry_run=dry_run,
        )

    if not args.skip_train:
        run_command(
            [
                args.python,
                str(root / "train_opensim_sac.py"),
                "--config",
                train_config,
                "--scene-config",
                scene_config,
            ],
            dry_run=dry_run,
        )

    if not args.skip_eval:
        run_command(
            [
                args.python,
                str(root / "eval_opensim_policy.py"),
                "--model",
                str(root / "data/models/sac/final_model.zip"),
                "--scene-config",
                eval_scene_config,
                "--episodes-per-scene",
                "1" if smoke else "3",
            ],
            dry_run=dry_run,
        )
        run_command(
            [
                args.python,
                str(root / "export_policy_trace.py"),
                "--model",
                str(root / "data/models/sac/final_model.zip"),
                "--scene-config",
                eval_scene_config,
                "--scenario-index",
                "0",
                "--output-csv",
                trace_output,
            ],
            dry_run=dry_run,
        )

    if not args.skip_plot:
        run_command(
            [
                args.python,
                str(root / "plot_training_metrics.py"),
                "--monitor-csv",
                str(root / "logs/sac/train_monitor.csv"),
                "--output-dir",
                str(root / "logs/plots/training"),
            ],
            dry_run=dry_run,
        )
        run_command(
            [
                args.python,
                str(root / "plot_episode_trace.py"),
                "--trace-csv",
                trace_output,
                "--output",
                str(root / "logs/plots/episode_trace.png"),
            ],
            dry_run=dry_run,
        )
        run_command(
            [
                args.python,
                str(root / "plot_trajectory.py"),
                "--trace-csv",
                trace_output,
                "--output",
                str(root / "logs/plots/trajectory.png"),
            ],
            dry_run=dry_run,
        )


if __name__ == "__main__":
    main()

