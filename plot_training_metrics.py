from __future__ import annotations

import argparse
import csv
from pathlib import Path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="绘制按 episode 聚合的奖励分项曲线。")
    parser.add_argument(
        "--reward-csv",
        default="logs/sac/train_reward_components.csv",
        help="训练阶段按 episode 输出的奖励分项 CSV",
    )
    parser.add_argument("--output", default="logs/plots/training/reward_components_by_episode.png", help="输出图片路径")
    parser.add_argument("--window", type=int, default=20, help="滑动平均窗口")
    return parser.parse_args()


def _read_rows(path: str | Path) -> list[dict[str, str]]:
    with Path(path).open("r", encoding="utf-8", newline="") as file_obj:
        return list(csv.DictReader(file_obj))


def _to_float_series(rows: list[dict[str, str]], key: str) -> list[float]:
    return [float(row[key]) for row in rows]


def _moving_average(values: list[float], window: int) -> list[float]:
    result: list[float] = []
    for idx in range(len(values)):
        start = max(0, idx - window + 1)
        segment = values[start:idx + 1]
        result.append(sum(segment) / len(segment))
    return result


def main() -> None:
    try:
        import matplotlib.pyplot as plt
    except ImportError as exc:
        raise RuntimeError("绘制训练奖励分项曲线需要安装 matplotlib。") from exc

    args = parse_args()
    rows = _read_rows(args.reward_csv)
    if not rows:
        raise ValueError(f"{args.reward_csv} 中没有可用数据")

    episodes = list(range(len(rows)))
    positive_keys = [
        "progress_reward",
        "speed_reward",
        "center_reward",
        "heading_reward",
        "blocked_bonus",
        "terminal_reward",
    ]
    penalty_keys = [
        "lane_penalty",
        "heading_penalty",
        "control_penalty",
        "smooth_penalty",
        "stability_penalty",
        "safety_penalty",
    ]

    fig, axes = plt.subplots(2, 1, figsize=(13, 9), sharex=True)

    for key in positive_keys:
        values = _moving_average(_to_float_series(rows, key), args.window)
        axes[0].plot(episodes, values, label=key)
    axes[0].set_ylabel("reward")
    axes[0].set_title(f"Positive Reward Components by Episode (MA{args.window})")
    axes[0].legend(ncol=3, fontsize=8)
    axes[0].grid(True, alpha=0.3)

    for key in penalty_keys:
        values = _moving_average(_to_float_series(rows, key), args.window)
        axes[1].plot(episodes, values, label=key)
    axes[1].set_xlabel("episode")
    axes[1].set_ylabel("penalty")
    axes[1].set_title(f"Penalty Components by Episode (MA{args.window})")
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
