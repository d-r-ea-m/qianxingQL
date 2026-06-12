from __future__ import annotations

import argparse
import multiprocessing as mp
import threading
import time
from pathlib import Path
from typing import Any

from continuous_action_adapter import ContinuousActionConfig
from opensim_continuous_env import ContinuousEnvConfig, OpenSimContinuousEnv
from reward import RewardConfig
from scene_sampler import ScenarioSampler
from run_opensim_local_rule_idm_mobil import ENDPOINT, TOKEN, check_opensim_endpoint
from scene_sampler import DEFAULT_SCENARIOS, load_endpoints, load_scene_config, parse_scenarios, scenario_label
from task_record_resolver import resolve_task_record_id
from vec_reward_monitor import VecRewardMonitor


def _require_training_deps():
    try:
        import yaml  # noqa: F401
        from stable_baselines3 import SAC  # noqa: F401
        from stable_baselines3.common.callbacks import CheckpointCallback, EvalCallback  # noqa: F401
        from stable_baselines3.common.monitor import Monitor  # noqa: F401
        from stable_baselines3.common.vec_env import DummyVecEnv, SubprocVecEnv, VecMonitor  # noqa: F401
    except ImportError as exc:
        raise RuntimeError(
            "运行 SAC 训练需要安装 PyYAML、stable-baselines3 及其依赖。"
        ) from exc


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="启动 OpenSim 连续控制 SAC 训练。")
    parser.add_argument(
        "--config",
        default="configs/opensim_sac.yaml",
        help="SAC 训练配置文件路径",
    )
    parser.add_argument(
        "--scene-config",
        default="configs/opensim_train_scenes.yaml",
        help="训练场景配置文件路径",
    )
    parser.add_argument("--num-envs", type=int, default=None, help="覆盖配置文件中的并行环境数")
    parser.add_argument("--total-timesteps", type=int, default=None, help="覆盖配置文件中的总训练步数")
    parser.add_argument("--learning-starts", type=int, default=None, help="覆盖配置文件中的 learning_starts")
    parser.add_argument("--checkpoint-freq", type=int, default=None, help="覆盖配置文件中的 checkpoint_freq")
    parser.add_argument("--eval-freq", type=int, default=None, help="覆盖配置文件中的 eval_freq")
    parser.add_argument("--resume", default=None, help="从已有 SAC checkpoint 继续训练")
    return parser.parse_args()


REWARD_COMPONENT_KEYS = (
    "reward_total",
    "progress_reward",
    "speed_reward",
    "center_reward",
    "heading_reward",
    "blocked_bonus",
    "lane_penalty",
    "heading_penalty",
    "control_penalty",
    "smooth_penalty",
    "stability_penalty",
    "safety_penalty",
    "terminal_reward",
)


def load_yaml_config(path: str) -> dict[str, Any]:
    config = load_scene_config(path)
    if not isinstance(config, dict):
        raise ValueError(f"配置文件 {path} 解析结果必须是字典")
    return config


def build_reward_config(data: dict[str, Any]) -> RewardConfig:
    return RewardConfig(**data) if data else RewardConfig()


def build_env_config(data: dict[str, Any]) -> ContinuousEnvConfig:
    reward = build_reward_config(data.get("reward", {}))
    action_adapter = ContinuousActionConfig(**data.get("action_adapter", {}))
    return ContinuousEnvConfig(
        endpoint=str(data.get("endpoint") or ENDPOINT),
        token=str(data.get("token") or TOKEN),
        max_episode_steps=int(data.get("max_episode_steps", 1000)),
        use_safety_shield=bool(data.get("use_safety_shield", True)),
        validate_endpoint_on_init=bool(data.get("validate_endpoint_on_init", False)),
        worker_index=int(data.get("worker_index", 0)),
        create_simulator_retries=int(data.get("create_simulator_retries", 6)),
        create_simulator_backoff_seconds=float(data.get("create_simulator_backoff_seconds", 1.0)),
        create_simulator_backoff_scale=float(data.get("create_simulator_backoff_scale", 1.8)),
        serialize_simulator_create=bool(data.get("serialize_simulator_create", True)),
        simulator_create_parallelism=int(data.get("simulator_create_parallelism", 1)),
        simulator_create_lock_path=str(data.get("simulator_create_lock_path", "/tmp/qx_opensim_create.lock")),
        create_simulator_min_interval_seconds=float(data.get("create_simulator_min_interval_seconds", 0.0)),
        reset_stagger_seconds=float(data.get("reset_stagger_seconds", 0.10)),
        reset_max_attempts=int(data.get("reset_max_attempts", 0)),
        reset_retry_delay_seconds=float(data.get("reset_retry_delay_seconds", 5.0)),
        prepared_record_queue=data.get("prepared_record_queue"),
        prepared_record_timeout_seconds=float(data.get("prepared_record_timeout_seconds", 180.0)),
        action_adapter=action_adapter,
        reward=reward,
    )


def maybe_load_bc_init(model, checkpoint_path: str | None) -> None:
    if not checkpoint_path:
        return
    try:
        import torch
    except ImportError as exc:
        raise RuntimeError("加载行为克隆权重需要安装 PyTorch。") from exc

    checkpoint = torch.load(checkpoint_path, map_location="cpu")
    loaded_keys: list[str] = []

    latent_pi_state = checkpoint.get("latent_pi_state_dict")
    if isinstance(latent_pi_state, dict):
        target_state = model.actor.latent_pi.state_dict()
        for key, tensor in latent_pi_state.items():
            if key in target_state and tuple(target_state[key].shape) == tuple(tensor.shape):
                target_state[key] = tensor
                loaded_keys.append(f"latent_pi.{key}")
        model.actor.latent_pi.load_state_dict(target_state)

    mu_state = checkpoint.get("mu_state_dict")
    if isinstance(mu_state, dict):
        target_state = model.actor.mu.state_dict()
        for key, tensor in mu_state.items():
            if key in target_state and tuple(target_state[key].shape) == tuple(tensor.shape):
                target_state[key] = tensor
                loaded_keys.append(f"mu.{key}")
        model.actor.mu.load_state_dict(target_state)

    if not loaded_keys:
        raise RuntimeError(
            f"未能从 {checkpoint_path} 加载任何兼容的 SAC actor 权重，请使用 --output-format sac_actor 重新导出 BC 权重。"
        )
    print(f"loaded {len(loaded_keys)} actor tensors from behavior cloning checkpoint")


def make_env_factory(
    *,
    env_config: ContinuousEnvConfig,
    scenarios,
    endpoint: str,
    seed: int,
    worker_index: int,
    prepared_record_queue=None,
):
    def _factory():
        config = ContinuousEnvConfig(
            endpoint=endpoint,
            token=env_config.token,
            max_episode_steps=env_config.max_episode_steps,
            use_safety_shield=env_config.use_safety_shield,
            validate_endpoint_on_init=False,
            worker_index=worker_index,
            create_simulator_retries=env_config.create_simulator_retries,
            create_simulator_backoff_seconds=env_config.create_simulator_backoff_seconds,
            create_simulator_backoff_scale=env_config.create_simulator_backoff_scale,
            serialize_simulator_create=env_config.serialize_simulator_create,
            simulator_create_parallelism=env_config.simulator_create_parallelism,
            simulator_create_lock_path=env_config.simulator_create_lock_path,
            create_simulator_min_interval_seconds=env_config.create_simulator_min_interval_seconds,
            reset_stagger_seconds=env_config.reset_stagger_seconds,
            reset_max_attempts=env_config.reset_max_attempts,
            reset_retry_delay_seconds=env_config.reset_retry_delay_seconds,
            prepared_record_queue=prepared_record_queue,
            prepared_record_timeout_seconds=env_config.prepared_record_timeout_seconds,
            action_adapter=env_config.action_adapter,
            reward=env_config.reward,
        )
        return OpenSimContinuousEnv(config=config, scenarios=scenarios, seed=seed)

    return _factory


class PreparedRecordBroker:
    def __init__(
        self,
        *,
        endpoint: str,
        token: str,
        scenarios,
        seed: int,
        queue_size: int,
        initial_records: int,
        prepared_record_timeout_seconds: float,
    ):
        from lasvsim_openapi.client import Client
        from lasvsim_openapi.http_client import HttpConfig

        self.endpoint = endpoint
        self.token = token
        self.queue_size = max(1, int(queue_size))
        self.initial_records = max(1, int(initial_records))
        self.prepared_record_timeout_seconds = max(5.0, float(prepared_record_timeout_seconds))
        self.manager = mp.Manager()
        self.queue = self.manager.Queue(maxsize=self.queue_size)
        self.stop_event = threading.Event()
        self.thread: threading.Thread | None = None
        self.cli = Client(HttpConfig(endpoint=endpoint, token=token))
        self.sampler = ScenarioSampler(list(scenarios), seed=seed)

    def _make_prepared_record(self) -> dict[str, Any]:
        scenario = self.sampler.sample()
        task_record = resolve_task_record_id(self.cli, scenario.task_id)
        new_record = self.cli.process_task.copy_record(scenario.task_id, task_record)
        return {
            "task_id": scenario.task_id,
            "name": scenario.name,
            "scen_id": new_record.scen_id,
            "scen_ver": new_record.scen_ver,
            "sim_record_id": new_record.sim_record_id,
            "new_record_id": new_record.new_record_id,
        }

    def _put_with_stop(self, prepared: dict[str, Any]) -> None:
        while not self.stop_event.is_set():
            try:
                self.queue.put(prepared, timeout=1.0)
                return
            except Exception:
                continue

    def _fill_one_record_with_retry(self) -> dict[str, Any]:
        backoff = 1.0
        while not self.stop_event.is_set():
            try:
                return self._make_prepared_record()
            except Exception as exc:
                print(
                    f"[prepared-record broker] copy_record failed on {self.endpoint}: {exc}. "
                    f"retry in {backoff:.2f}s"
                )
                time.sleep(backoff)
                backoff = min(backoff * 1.8, 30.0)
        raise RuntimeError(f"prepared-record broker for {self.endpoint} stopped before producing a record")

    def _worker_loop(self) -> None:
        while not self.stop_event.is_set():
            try:
                if self.queue.qsize() >= self.queue_size:
                    time.sleep(0.5)
                    continue
                prepared = self._fill_one_record_with_retry()
                self._put_with_stop(prepared)
            except Exception as exc:
                print(
                    f"[prepared-record broker] unexpected loop error on {self.endpoint}: {exc}. "
                    "retry in 1.00s"
                )
                time.sleep(1.0)

    def start(self) -> None:
        for _ in range(self.initial_records):
            prepared = self._fill_one_record_with_retry()
            self.queue.put(prepared)
        self.thread = threading.Thread(target=self._worker_loop, name="prepared-record-broker", daemon=True)
        self.thread.start()

    def close(self) -> None:
        self.stop_event.set()
        if self.thread is not None:
            self.thread.join(timeout=2.0)
        self.manager.shutdown()


def build_prepared_record_brokers(
    *,
    endpoints: list[str],
    token: str,
    scenarios,
    seed: int,
    num_envs: int,
    queue_size_per_endpoint: int,
    prepared_record_timeout_seconds: float,
) -> list[PreparedRecordBroker]:
    brokers: list[PreparedRecordBroker] = []
    initial_per_endpoint = max(1, num_envs // max(1, len(endpoints)))
    try:
        for endpoint_index, endpoint in enumerate(endpoints):
            broker = PreparedRecordBroker(
                endpoint=endpoint,
                token=token,
                scenarios=scenarios,
                seed=seed + endpoint_index * 10_000,
                queue_size=queue_size_per_endpoint,
                initial_records=initial_per_endpoint,
                prepared_record_timeout_seconds=prepared_record_timeout_seconds,
            )
            broker.start()
            brokers.append(broker)
    except Exception:
        for broker in brokers:
            broker.close()
        raise
    return brokers


def main() -> None:
    _require_training_deps()
    import yaml  # noqa: F401
    from stable_baselines3 import SAC
    from stable_baselines3.common.callbacks import CheckpointCallback, EvalCallback
    from stable_baselines3.common.monitor import Monitor
    from stable_baselines3.common.vec_env import DummyVecEnv, SubprocVecEnv, VecMonitor

    args = parse_args()
    config = load_yaml_config(args.config)
    scene_config = load_yaml_config(args.scene_config)
    if args.num_envs is not None:
        config["num_envs"] = args.num_envs
    if args.total_timesteps is not None:
        config["total_timesteps"] = args.total_timesteps
    if args.learning_starts is not None:
        config["learning_starts"] = args.learning_starts
    if args.checkpoint_freq is not None:
        config["checkpoint_freq"] = args.checkpoint_freq
    if args.eval_freq is not None:
        config["eval_freq"] = args.eval_freq

    endpoints = load_endpoints(args.scene_config) or [config.get("endpoint") or ENDPOINT]
    check_opensim_endpoint(endpoints[0])

    scenarios = parse_scenarios(scene_config.get("scenes")) or list(DEFAULT_SCENARIOS)
    seed = int(config.get("seed", 42))
    num_envs = int(config.get("num_envs", 1))
    total_timesteps = int(config.get("total_timesteps", 200_000))
    log_dir = Path(config.get("log_dir", "logs/sac"))
    model_dir = Path(config.get("model_dir", "data/models/sac"))
    tensorboard_log = str(config.get("tensorboard_log", "logs/tensorboard"))
    log_dir.mkdir(parents=True, exist_ok=True)
    model_dir.mkdir(parents=True, exist_ok=True)
    monitor_csv = log_dir / "train_monitor.csv"
    reward_csv = log_dir / "train_reward_components.csv"

    env_config = build_env_config(config)
    queue_size_per_endpoint = int(config.get("prepared_record_queue_size_per_endpoint", max(2, num_envs)))
    use_prepared_records = bool(config.get("use_prepared_record_broker", num_envs > 1))
    print(
        f"training setup: num_envs={num_envs}, endpoints={len(endpoints)}, "
        f"use_prepared_record_broker={use_prepared_records}, "
        f"queue_size_per_endpoint={queue_size_per_endpoint}"
    )

    brokers = []
    if use_prepared_records:
        brokers = build_prepared_record_brokers(
            endpoints=endpoints,
            token=env_config.token,
            scenarios=scenarios,
            seed=seed,
            num_envs=num_envs,
            queue_size_per_endpoint=queue_size_per_endpoint,
            prepared_record_timeout_seconds=env_config.prepared_record_timeout_seconds,
        )

    env_fns = [
        make_env_factory(
            env_config=env_config,
            scenarios=scenarios,
            endpoint=endpoints[worker_id % len(endpoints)],
            seed=seed + worker_id,
            worker_index=worker_id,
            prepared_record_queue=None if not brokers else brokers[worker_id % len(brokers)].queue,
        )
        for worker_id in range(num_envs)
    ]

    vec_cls = DummyVecEnv if num_envs == 1 else SubprocVecEnv
    vec_kwargs = {} if num_envs == 1 else {"start_method": "spawn"}
    raw_env = vec_cls(env_fns, **vec_kwargs)
    resume_path = args.resume or config.get("resume_from")
    resume_enabled = bool(resume_path)
    env = VecRewardMonitor(
        raw_env,
        monitor_path=monitor_csv,
        component_path=reward_csv,
        component_keys=REWARD_COMPONENT_KEYS,
        override_existing=not resume_enabled,
    )

    eval_env = Monitor(
        OpenSimContinuousEnv(
            config=ContinuousEnvConfig(
                endpoint=endpoints[0],
                token=env_config.token,
                max_episode_steps=env_config.max_episode_steps,
                use_safety_shield=env_config.use_safety_shield,
                validate_endpoint_on_init=False,
                worker_index=1,
                create_simulator_retries=env_config.create_simulator_retries,
                create_simulator_backoff_seconds=env_config.create_simulator_backoff_seconds,
                create_simulator_backoff_scale=env_config.create_simulator_backoff_scale,
                serialize_simulator_create=env_config.serialize_simulator_create,
                simulator_create_parallelism=env_config.simulator_create_parallelism,
                simulator_create_lock_path=env_config.simulator_create_lock_path,
                create_simulator_min_interval_seconds=env_config.create_simulator_min_interval_seconds,
                reset_stagger_seconds=env_config.reset_stagger_seconds,
                reset_max_attempts=env_config.reset_max_attempts,
                reset_retry_delay_seconds=env_config.reset_retry_delay_seconds,
                prepared_record_queue=None if not brokers else brokers[0].queue,
                prepared_record_timeout_seconds=env_config.prepared_record_timeout_seconds,
                reward=env_config.reward,
            ),
            scenarios=scenarios,
            seed=seed + 10_000,
        )
    )

    if resume_enabled:
        model = SAC.load(resume_path, env=env, tensorboard_log=tensorboard_log, seed=seed, verbose=2)
        replay_buffer_path = str(Path(resume_path).with_name(Path(resume_path).stem.replace("opensim_sac_", "opensim_sac_replay_buffer_") + ".pkl"))
        if Path(replay_buffer_path).exists():
            model.load_replay_buffer(replay_buffer_path)
            print(f"loaded replay buffer: {replay_buffer_path}")
        print(f"resume training from: {resume_path}")
    else:
        model = SAC(
            "MlpPolicy",
            env,
            learning_rate=float(config.get("learning_rate", 3e-4)),
            buffer_size=int(config.get("buffer_size", 200_000)),
            learning_starts=int(config.get("learning_starts", 5_000)),
            batch_size=int(config.get("batch_size", 256)),
            tau=float(config.get("tau", 0.005)),
            gamma=float(config.get("gamma", 0.99)),
            train_freq=tuple(config.get("train_freq", [1, "step"])),
            gradient_steps=int(config.get("gradient_steps", 1)),
            policy_kwargs={"net_arch": list(config.get("net_arch", [256, 256]))},
            tensorboard_log=tensorboard_log,
            seed=seed,
            verbose=2,
        )

    bc_init = config.get("bc_init") or {}
    if (not resume_enabled) and bool(bc_init.get("enabled", False)):
        maybe_load_bc_init(model, bc_init.get("checkpoint"))

    checkpoint_callback = CheckpointCallback(
        save_freq=int(config.get("checkpoint_freq", 10_000)),
        save_path=str(model_dir),
        name_prefix="opensim_sac",
        save_replay_buffer=True,
    )
    eval_callback = EvalCallback(
        eval_env,
        best_model_save_path=str(model_dir / "best"),
        log_path=str(log_dir / "eval"),
        eval_freq=int(config.get("eval_freq", 10_000)),
        deterministic=True,
        render=False,
    )

    try:
        model.learn(
            total_timesteps=total_timesteps,
            callback=[checkpoint_callback, eval_callback],
            reset_num_timesteps=not resume_enabled,
        )
        model.save(str(model_dir / "final_model"))
        model.save_replay_buffer(str(model_dir / "final_model_replay_buffer.pkl"))
    finally:
        env.close()
        eval_env.close()
        for broker in brokers:
            broker.close()


if __name__ == "__main__":
    main()
