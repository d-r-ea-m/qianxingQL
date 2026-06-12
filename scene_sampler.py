from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import random
from typing import Any


@dataclass(frozen=True)
class ScenarioSpec:
    task_id: int
    name: str | None = None


DEFAULT_SCENARIOS: list[ScenarioSpec] = [
    ScenarioSpec(task_id=15658, name="task15658"),
    ScenarioSpec(task_id=15656, name="task15656"),
    ScenarioSpec(task_id=15631, name="task15631"),
    ScenarioSpec(task_id=15653, name="task15653"),
]


def _load_yaml(path: str | Path) -> dict[str, Any]:
    try:
        import yaml
    except ImportError as exc:
        raise RuntimeError(
            "加载 YAML 配置需要安装 PyYAML，请先在环境中安装 `pyyaml`。"
        ) from exc

    with Path(path).open("r", encoding="utf-8") as file_obj:
        data = yaml.safe_load(file_obj) or {}
    if not isinstance(data, dict):
        raise ValueError(f"配置文件 {path} 顶层必须是字典")
    return data


def load_scene_config(path: str | Path) -> dict[str, Any]:
    return _load_yaml(path)


def parse_scenarios(items: list[dict[str, Any]] | None) -> list[ScenarioSpec]:
    scenarios: list[ScenarioSpec] = []
    for item in items or []:
        if not isinstance(item, dict):
            raise ValueError(f"场景配置项必须是字典，收到: {item!r}")
        scenarios.append(
            ScenarioSpec(
                task_id=int(item["task_id"]),
                name=item.get("name"),
            )
        )
    return scenarios


def load_scenarios(
    path: str | Path,
    *,
    scenarios_key: str = "scenes",
    default: list[ScenarioSpec] | None = None,
) -> list[ScenarioSpec]:
    config = load_scene_config(path)
    scenarios = parse_scenarios(config.get(scenarios_key))
    if scenarios:
        return scenarios
    return list(default or DEFAULT_SCENARIOS)


def load_endpoints(path: str | Path) -> list[str]:
    config = load_scene_config(path)
    endpoints = config.get("endpoints") or []
    if not isinstance(endpoints, list):
        raise ValueError(f"配置文件 {path} 中的 endpoints 必须是列表")
    normalized = [str(endpoint).strip() for endpoint in endpoints if str(endpoint).strip()]
    return normalized


def scenario_label(scenario: ScenarioSpec) -> str:
    return scenario.name or f"task{scenario.task_id}"


class ScenarioSampler:
    def __init__(self, scenarios: list[ScenarioSpec], seed: int | None = None):
        if not scenarios:
            raise ValueError("场景列表不能为空")
        self.scenarios = list(scenarios)
        self.rng = random.Random(seed)

    def sample(self) -> ScenarioSpec:
        return self.rng.choice(self.scenarios)
