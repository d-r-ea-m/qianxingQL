from __future__ import annotations

import argparse
import csv
from pathlib import Path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="绘制单个 episode 的状态与动作时序图。")
    parser.add_argument("--trace-csv", required=True, help="由 export_policy_trace.py 导出的 CSV")
    parser.add_argument("--output", default="logs/plots/episode_trace.png", help="输出图片路径")
    return parser.parse_args()


def _read_rows(path: str | Path) -> list[dict[str, str]]:
    with Path(path).open("r", encoding="utf-8") as file_obj:
        return list(csv.DictReader(file_obj))


def _to_float_series(rows: list[dict[str, str]], key: str) -> list[float]:
    return [float(row[key]) for row in rows]


def main() -> None:
    try:
        import matplotlib.pyplot as plt
    except ImportError as exc:
        raise RuntimeError("绘制 episode trace 需要安装 matplotlib。") from exc

    args = parse_args()
    rows = _read_rows(args.trace_csv)
    if not rows:
        raise ValueError(f"{args.trace_csv} 中没有可用数据")

    steps = _to_float_series(rows, "step")
    reward_total = _to_float_series(rows, "reward_total")
    progress_reward = _to_float_series(rows, "progress_reward")
    speed_reward = _to_float_series(rows, "speed_reward")
    center_reward = _to_float_series(rows, "center_reward") if "center_reward" in rows[0] else [0.0] * len(rows)
    heading_reward = _to_float_series(rows, "heading_reward") if "heading_reward" in rows[0] else [0.0] * len(rows)
    blocked_bonus = _to_float_series(rows, "blocked_bonus")
    lane_penalty = _to_float_series(rows, "lane_penalty")
    heading_penalty = _to_float_series(rows, "heading_penalty")
    control_penalty = _to_float_series(rows, "control_penalty")
    smooth_penalty = _to_float_series(rows, "smooth_penalty")
    stability_penalty = _to_float_series(rows, "stability_penalty") if "stability_penalty" in rows[0] else [0.0] * len(rows)
    safety_penalty = _to_float_series(rows, "safety_penalty")
    terminal_reward = _to_float_series(rows, "terminal_reward")

    fig, axes = plt.subplots(2, 1, figsize=(13, 8), sharex=True)

    axes[0].plot(steps, reward_total, label="reward_total")
    axes[0].set_ylabel("reward")
    axes[0].set_title("Total Reward")
    axes[0].legend()
    axes[0].grid(True, alpha=0.3)

    axes[1].plot(steps, progress_reward, label="progress_reward")
    axes[1].plot(steps, speed_reward, label="speed_reward")
    axes[1].plot(steps, center_reward, label="center_reward")
    axes[1].plot(steps, heading_reward, label="heading_reward")
    axes[1].plot(steps, blocked_bonus, label="blocked_bonus")
    axes[1].plot(steps, terminal_reward, label="terminal_reward")
    axes[1].plot(steps, [-value for value in lane_penalty], label="-lane_penalty")
    axes[1].plot(steps, [-value for value in heading_penalty], label="-heading_penalty")
    axes[1].plot(steps, [-value for value in control_penalty], label="-control_penalty")
    axes[1].plot(steps, [-value for value in smooth_penalty], label="-smooth_penalty")
    axes[1].plot(steps, [-value for value in stability_penalty], label="-stability_penalty")
    axes[1].plot(steps, [-value for value in safety_penalty], label="-safety_penalty")
    axes[1].set_xlabel("step")
    axes[1].set_ylabel("component")
    axes[1].set_title("Reward Components")
    axes[1].legend(ncol=3, fontsize=8)
    axes[1].grid(True, alpha=0.3)

    fig.tight_layout()
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output, dpi=160)
    plt.close(fig)
    print(f"saved: {output}")


if __name__ == "__main__":
    main()
