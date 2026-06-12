"""Resolve the default source record id for a task."""


def resolve_task_record_id(cli, task_id):
    record_ids_res = cli.process_task.get_task_record_ids(task_id)
    record_ids = getattr(record_ids_res, "record_ids", None) or []
    if not record_ids:
        raise RuntimeError(
            f"任务 {task_id} 下没有可用的 record_id。"
        )
    return int(record_ids[0])
