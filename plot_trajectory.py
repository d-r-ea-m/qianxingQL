from __future__ import annotations

import argparse
import csv
from pathlib import Path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="绘制单个 episode 的 XY 轨迹图。")
    parser.add_argument("--trace-csv", required=True, help="由 export_policy_trace.py 导出的 CSV")
    parser.add_argument("--output", default="logs/plots/trajectory.png", help="输出图片路径")
    return parser.parse_args()


def _read_rows(path: str | Path) -> list[dict[str, str]]:
    with Path(path).open("r", encoding="utf-8") as file_obj:
        return list(csv.DictReader(file_obj))


def main() -> None:
    try:
        import matplotlib.pyplot as plt
    except ImportError as exc:
        raise RuntimeError("绘制轨迹图需要安装 matplotlib。") from exc

    args = parse_args()
    rows = _read_rows(args.trace_csv)
    if not rows:
        raise ValueError(f"{args.trace_csv} 中没有可用数据")

    xs = [float(row["x"]) for row in rows]
    ys = [float(row["y"]) for row in rows]
    speeds = [float(row["speed"]) for row in rows]
    shield = [1.0 if row["shield_triggered"] == "True" else 0.0 for row in rows]

    fig, ax = plt.subplots(figsize=(8, 8))
    scatter = ax.scatter(xs, ys, c=speeds, cmap="viridis", s=18, label="trajectory")
    ax.plot(xs, ys, alpha=0.35, linewidth=1)
    triggered_x = [x for x, flag in zip(xs, shield) if flag > 0.5]
    triggered_y = [y for y, flag in zip(ys, shield) if flag > 0.5]
    if triggered_x:
        ax.scatter(triggered_x, triggered_y, color="red", s=28, label="shield_triggered")
    ax.scatter([xs[0]], [ys[0]], color="green", s=50, label="start")
    ax.scatter([xs[-1]], [ys[-1]], color="black", s=50, label="end")
    ax.set_title("Policy Trajectory")
    ax.set_xlabel("x")
    ax.set_ylabel("y")
    ax.axis("equal")
    ax.grid(True, alpha=0.3)
    ax.legend()
    fig.colorbar(scatter, ax=ax, label="speed")

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(output, dpi=160)
    plt.close(fig)
    print(f"saved: {output}")


if __name__ == "__main__":
    main()

