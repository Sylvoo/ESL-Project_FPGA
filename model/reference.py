"""Modele referencyjne float oraz int8: ReLU, sigmoid, tanh."""

from __future__ import annotations

from typing import Union

import numpy as np

from model.config import (
    INPUT_SCALE,
    INPUT_ZERO_POINT,
    RELU_OUTPUT_SCALE,
    RELU_OUTPUT_ZERO_POINT,
    SIGMOID_OUTPUT_SCALE,
    SIGMOID_OUTPUT_ZERO_POINT,
    TANH_OUTPUT_SCALE,
    TANH_OUTPUT_ZERO_POINT,
)
from model.quantization import dequantize, quantize

ArrayLike = Union[int, float, np.integer, np.floating, np.ndarray]


def _is_scalar(value: ArrayLike) -> bool:
    return np.isscalar(value) or isinstance(value, np.generic)


def relu_float(x: ArrayLike) -> Union[float, np.ndarray]:
    """ReLU: ``max(x, 0)``. Skalar → ``float``; tablica → ``float64`` tego samego kształtu."""
    scalar = _is_scalar(x)
    arr = np.asarray(x, dtype=np.float64)
    result = np.maximum(arr, 0.0)
    if scalar:
        return float(result)
    return result


def sigmoid_float(x: ArrayLike) -> Union[float, np.ndarray]:
    """Sigmoid: ``1 / (1 + exp(-x))``. Skalar → ``float``; tablica → ``float64``."""
    scalar = _is_scalar(x)
    arr = np.asarray(x, dtype=np.float64)
    # Stabilna forma: dla x >= 0 używamy 1/(1+e^{-x}), dla x < 0 → e^x/(1+e^x)
    pos = arr >= 0
    result = np.empty_like(arr)
    result[pos] = 1.0 / (1.0 + np.exp(-arr[pos]))
    exp_x = np.exp(arr[~pos])
    result[~pos] = exp_x / (1.0 + exp_x)
    if scalar:
        return float(result)
    return result


def tanh_float(x: ArrayLike) -> Union[float, np.ndarray]:
    """Tanh: ``np.tanh(x)``. Skalar → ``float``; tablica → ``float64``."""
    scalar = _is_scalar(x)
    arr = np.asarray(x, dtype=np.float64)
    result = np.tanh(arr)
    if scalar:
        return float(result)
    return result


def _int8_pipeline(
    q: ArrayLike,
    float_fn,
    output_scale: float,
    output_zero_point: int,
) -> Union[int, np.ndarray]:
    """Dekwantyzacja wejścia → funkcja float → kwantyzacja wyjścia."""
    x = dequantize(q, INPUT_SCALE, INPUT_ZERO_POINT)
    y = float_fn(x)
    return quantize(y, output_scale, output_zero_point)


def relu_int8(q: ArrayLike) -> Union[int, np.ndarray]:
    """ReLU int8: dekwantyzacja → ReLU float → kwantyzacja wyjścia (skala 1/16, zp 0)."""
    return _int8_pipeline(q, relu_float, RELU_OUTPUT_SCALE, RELU_OUTPUT_ZERO_POINT)


def sigmoid_int8(q: ArrayLike) -> Union[int, np.ndarray]:
    """Sigmoid int8: dekwantyzacja → sigmoid float → kwantyzacja (skala 1/256, zp -128)."""
    return _int8_pipeline(
        q, sigmoid_float, SIGMOID_OUTPUT_SCALE, SIGMOID_OUTPUT_ZERO_POINT
    )


def tanh_int8(q: ArrayLike) -> Union[int, np.ndarray]:
    """Tanh int8: dekwantyzacja → tanh float → kwantyzacja (skala 1/128, zp 0)."""
    return _int8_pipeline(q, tanh_float, TANH_OUTPUT_SCALE, TANH_OUTPUT_ZERO_POINT)
