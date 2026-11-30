import math
from typing import Any, Dict, List, Union
import numpy as np


def sanitize_float(val: Any, default: float = 0.0) -> float:
    """Sanitize float value to ensure it is never NaN, Infinity, or None."""
    if val is None:
        return default
    try:
        f = float(val)
        if math.isnan(f) or math.isinf(f):
            return default
        return f
    except (ValueError, TypeError):
        return default


def sanitize_series(arr: Union[np.ndarray, List[float]]) -> np.ndarray:
    """Convert input to clean 1D numpy float64 array with NaNs/Infs removed."""
    if arr is None or len(arr) == 0:
        return np.array([], dtype=np.float64)
    np_arr = np.asarray(arr, dtype=np.float64).flatten()
    valid_mask = np.isfinite(np_arr)
    return np_arr[valid_mask]


def sanitize_dict_floats(d: Any) -> Any:
    """Recursively clean any dictionary or list containing NaNs/Infs."""
    if isinstance(d, dict):
        return {k: sanitize_dict_floats(v) for k, v in d.items()}
    elif isinstance(d, list):
        return [sanitize_dict_floats(v) for v in d]
    elif isinstance(d, float):
        if math.isnan(d) or math.isinf(d):
            return 0.0
        return d
    return d
