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
    speed = _to_float_series(rows, "speed")
    front_gap = _to_float_series(rows, "front_gap")
    front_ttc = _to_float_series(rows, "front_ttc")
    lane_offset = _to_float_series(rows, "lane_offset")
    heading_error = _to_float_series(rows, "heading_error")
    steer = _to_float_series(rows, "executed_steer_action")
    acc = _to_float_series(rows, "executed_acc_action")
    reward_total = _to_float_series(rows, "reward_total")

    fig, axes = plt.subplots(4, 1, figsize=(12, 12), sharex=True)

    axes[0].plot(steps, speed, label="speed")
    axes[0].plot(steps, front_gap, label="front_gap")
    axes[0].plot(steps, front_ttc, label="front_ttc")
    axes[0].set_ylabel("state")
    axes[0].set_title("Longitudinal State")
    axes[0].legend()
    axes[0].grid(True, alpha=0.3)

    axes[1].plot(steps, lane_offset, label="lane_offset")
    axes[1].plot(steps, heading_error, label="heading_error")
    axes[1].set_ylabel("lateral")
    axes[1].set_title("Lateral Tracking")
    axes[1].legend()
    axes[1].grid(True, alpha=0.3)

    axes[2].plot(steps, steer, label="executed_steer")
    axes[2].plot(steps, acc, label="executed_acc")
    axes[2].set_ylabel("action")
    axes[2].set_title("Actions")
    axes[2].legend()
    axes[2].grid(True, alpha=0.3)

    axes[3].plot(steps, reward_total, label="reward_total")
    axes[3].set_xlabel("step")
    axes[3].set_ylabel("reward")
    axes[3].set_title("Reward")
    axes[3].legend()
    axes[3].grid(True, alpha=0.3)

    fig.tight_layout()
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output, dpi=160)
    plt.close(fig)
    print(f"saved: {output}")


if __name__ == "__main__":
    main()

