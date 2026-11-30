"""Kwantyzacja / dekwantyzacja int8 oraz saturacja bez zawijania."""

from __future__ import annotations

from typing import Union

import numpy as np

from model.config import INT8_MAX, INT8_MIN

ArrayLike = Union[int, float, np.integer, np.floating, np.ndarray]


def _is_scalar(value: ArrayLike) -> bool:
    return np.isscalar(value) or isinstance(value, np.generic)


def saturate_int8(values: ArrayLike) -> Union[int, np.ndarray]:
    """Przytnij do [-128, 127] i zwróć int8 bez zawijania ``astype``.

    Skalar wejściowy daje skalar ``int``; tablica NumPy wraca w tym samym kształcie
    jako ``np.ndarray`` o dtype ``int8``.
    """
    scalar = _is_scalar(values)
    arr = np.asarray(values, dtype=np.float64)
    clipped = np.clip(arr, INT8_MIN, INT8_MAX)
    # Po clipie wartości mieszczą się w int8 — rzutowanie przez int64 unika zawinięcia
    as_int = np.rint(clipped).astype(np.int64)
    as_int8 = as_int.astype(np.int8)
    if scalar:
        return int(as_int8)
    return as_int8


def quantize(
    y: ArrayLike,
    scale: float,
    zero_point: int = 0,
) -> Union[int, np.ndarray]:
    """Kwantyzacja: ``clip(round_half_even(y / scale) + zero_point, -128, 127)``.

    Zaokrąglanie half-to-even (banker's rounding), saturacja przed rzutowaniem na int8.
    Skalar → skalar ``int``; tablica → ``np.ndarray`` int8 tego samego kształtu.
    """
    if scale <= 0:
        raise ValueError(f"scale must be positive, got {scale}")

    scalar = _is_scalar(y)
    arr = np.asarray(y, dtype=np.float64)
    # np.round używa half-to-even: 2.5→2, 3.5→4, -2.5→-2, -3.5→-4
    q = np.round(arr / float(scale)) + int(zero_point)
    saturated = saturate_int8(q)
    if scalar:
        return int(np.asarray(saturated).item())
    return saturated


def dequantize(
    q: ArrayLike,
    scale: float,
    zero_point: int = 0,
) -> Union[float, np.ndarray]:
    """Dekwantyzacja: ``(q - zero_point) * scale``.

    Kod spoza [-128, 127] kończy się ``ValueError`` (bez zawinięcia).
    Skalar → ``float``; tablica → ``np.ndarray`` float64 tego samego kształtu.
    """
    if scale <= 0:
        raise ValueError(f"scale must be positive, got {scale}")

    scalar = _is_scalar(q)
    # Szeroki typ, żeby wartości spoza int8 nie zawinęły się przed walidacją
    arr = np.asarray(q, dtype=np.int64)
    if np.any(arr < INT8_MIN) or np.any(arr > INT8_MAX):
        raise ValueError(
            f"int8 codes must be in [{INT8_MIN}, {INT8_MAX}], "
            f"got values outside that range"
        )
    result = (arr - int(zero_point)) * float(scale)
    if scalar:
        return float(result)
    return result.astype(np.float64)
