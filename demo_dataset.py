from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np


def save_transitions(path: str | Path, transitions: dict[str, Any]) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(target, **transitions)


def load_transitions(path: str | Path) -> dict[str, np.ndarray]:
    data = np.load(Path(path), allow_pickle=False)
    return {key: data[key] for key in data.files}


def summarize_transitions(path: str | Path) -> dict[str, Any]:
    data = load_transitions(path)
    summary: dict[str, Any] = {"path": str(path)}
    for key, value in data.items():
        summary[key] = {
            "shape": tuple(value.shape),
            "dtype": str(value.dtype),
        }
    return summary

