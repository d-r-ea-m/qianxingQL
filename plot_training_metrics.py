from __future__ import annotations

import argparse
import csv
from pathlib import Path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="绘制训练 monitor CSV 曲线。")
    parser.add_argument("--monitor-csv", required=True, help="VecMonitor 输出的 CSV 文件")
    parser.add_argument("--output-dir", default="logs/plots/training", help="图片输出目录")
    return parser.parse_args()


def _read_monitor_csv(path: str | Path) -> list[dict[str, float]]:
    rows: list[dict[str, float]] = []
    with Path(path).open("r", encoding="utf-8") as file_obj:
        reader = csv.reader(file_obj)
        for raw_row in reader:
            if not raw_row or raw_row[0].startswith("#"):
                continue
            if raw_row[0] == "r":
                header = raw_row
                break
        else:
            raise ValueError(f"未在 {path} 中找到 monitor 表头")

        dict_reader = csv.DictReader(file_obj, fieldnames=header)
        for row in dict_reader:
            rows.append({key: float(value) for key, value in row.items()})
    return rows


def _moving_average(values: list[float], window: int = 20) -> list[float]:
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
        raise RuntimeError("绘制训练曲线需要安装 matplotlib。") from exc

    args = parse_args()
    rows = _read_monitor_csv(args.monitor_csv)
    if not rows:
        raise ValueError(f"{args.monitor_csv} 中没有可用数据")

    rewards = [row["r"] for row in rows]
    lengths = [row["l"] for row in rows]
    times = [row["t"] for row in rows]
    reward_ma = _moving_average(rewards)
    length_ma = _moving_average(lengths)

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    fig, axes = plt.subplots(2, 1, figsize=(10, 8), sharex=False)
    axes[0].plot(rewards, alpha=0.35, label="episode_reward")
    axes[0].plot(reward_ma, linewidth=2, label="reward_ma20")
    axes[0].set_title("Training Reward")
    axes[0].set_ylabel("reward")
    axes[0].legend()
    axes[0].grid(True, alpha=0.3)

    axes[1].plot(lengths, alpha=0.35, label="episode_length")
    axes[1].plot(length_ma, linewidth=2, label="length_ma20")
    axes[1].set_title("Episode Length")
    axes[1].set_xlabel("episode")
    axes[1].set_ylabel("length")
    axes[1].legend()
    axes[1].grid(True, alpha=0.3)

    fig.tight_layout()
    reward_path = output_dir / "training_reward_length.png"
    fig.savefig(reward_path, dpi=160)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(10, 4))
    ax.plot(times, rewards, alpha=0.35, label="episode_reward")
    ax.set_title("Reward Over Wall Time")
    ax.set_xlabel("time_seconds")
    ax.set_ylabel("reward")
    ax.grid(True, alpha=0.3)
    ax.legend()
    fig.tight_layout()
    time_path = output_dir / "reward_vs_time.png"
    fig.savefig(time_path, dpi=160)
    plt.close(fig)

    print(f"saved: {reward_path}")
    print(f"saved: {time_path}")


if __name__ == "__main__":
    main()

