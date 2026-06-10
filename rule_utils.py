import math
from typing import Any


def to_plain(x: Any):
    if x is None:
        return None
    if isinstance(x, (int, float, str, bool)):
        return x
    if isinstance(x, dict):
        return {k: to_plain(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [to_plain(v) for v in x]
    if hasattr(x, "__dataclass_fields__"):
        from dataclasses import asdict
        return to_plain(asdict(x))
    if hasattr(x, "__dict__"):
        return {k: to_plain(v) for k, v in vars(x).items() if not str(k).startswith("_")}
    return x


def safe_float(x, default=0.0):
    try:
        if x is None:
            return default
        return float(x)
    except Exception:
        return default


def clip(x, lo, hi):
    return max(lo, min(hi, x))


def normalize_angle(angle):
    while angle > math.pi:
        angle -= 2.0 * math.pi
    while angle < -math.pi:
        angle += 2.0 * math.pi
    return angle


def collect_dicts_with_any_key(obj, keys):
    result = []
    obj = to_plain(obj)
    if isinstance(obj, dict):
        if any(k in obj for k in keys):
            result.append(obj)
        for v in obj.values():
            result.extend(collect_dicts_with_any_key(v, keys))
    elif isinstance(obj, list):
        for v in obj:
            result.extend(collect_dicts_with_any_key(v, keys))
    return result


def get_first_dict(obj, keys, default=None):
    items = collect_dicts_with_any_key(obj, keys)
    return items[0] if items else (default if default is not None else {})


def find_number_by_key(obj, names, default=None):
    obj = to_plain(obj)
    if isinstance(obj, dict):
        for k, v in obj.items():
            lk = str(k).lower()
            if any(n in lk for n in names):
                fv = safe_float(v, None)
                if fv is not None:
                    return fv
        for v in obj.values():
            r = find_number_by_key(v, names, None)
            if r is not None:
                return r
    elif isinstance(obj, list):
        for v in obj:
            r = find_number_by_key(v, names, None)
            if r is not None:
                return r
    return default
