from __future__ import annotations

import argparse

from stable_baselines3.common.vec_env import SubprocVecEnv

from scene_sampler import DEFAULT_SCENARIOS, parse_scenarios
from train_opensim_sac import build_env_config, build_prepared_record_brokers, load_yaml_config, make_env_factory


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Smoke test prepared-record broker + parallel reset.")
    parser.add_argument("--num-envs", type=int, default=2)
    parser.add_argument("--queue-size", type=int, default=4)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    config = load_yaml_config("configs/opensim_sac.yaml")
    scene_config = load_yaml_config("configs/opensim_train_scenes.yaml")
    scenarios = parse_scenarios(scene_config.get("scenes")) or list(DEFAULT_SCENARIOS)
    env_config = build_env_config(config)
    num_envs = args.num_envs
    brokers = build_prepared_record_brokers(
        endpoints=[config.get("endpoint", "http://localhost:8290")],
        token=env_config.token,
        scenarios=scenarios,
        seed=int(config.get("seed", 42)),
        num_envs=num_envs,
        queue_size_per_endpoint=args.queue_size,
        prepared_record_timeout_seconds=env_config.prepared_record_timeout_seconds,
    )
    print("brokers_ready", flush=True)
    try:
        env_fns = [
            make_env_factory(
                env_config=env_config,
                scenarios=scenarios,
                endpoint=config.get("endpoint", "http://localhost:8290"),
                seed=42 + idx,
                worker_index=idx,
                prepared_record_queue=brokers[0].queue,
            )
            for idx in range(num_envs)
        ]
        env = SubprocVecEnv(env_fns, start_method="spawn")
        try:
            obs = env.reset()
            print("reset_ok", getattr(obs, "shape", None), flush=True)
        finally:
            env.close()
    finally:
        for broker in brokers:
            broker.close()
        print("brokers_closed", flush=True)


if __name__ == "__main__":
    main()
