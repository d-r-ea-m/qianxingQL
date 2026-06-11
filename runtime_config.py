from __future__ import annotations

import os

from run_opensim_local_rule_idm_mobil import ENDPOINT, TOKEN


def resolve_endpoint(scene_config: dict) -> str:
    configured = str(scene_config.get("endpoint", "")).strip()
    if configured:
        return configured
    env_endpoint = os.getenv("QX_OPENSIM_ENDPOINT", "").strip()
    if env_endpoint:
        return env_endpoint
    return ENDPOINT


def resolve_token(scene_config: dict) -> str:
    configured = str(scene_config.get("token", "")).strip()
    if configured:
        return configured
    env_token = os.getenv("QX_TOKEN", "").strip()
    if env_token:
        return env_token
    return TOKEN
