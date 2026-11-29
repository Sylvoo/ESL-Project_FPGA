"""Testy modeli referencyjnych float i int8 (ReLU, sigmoid, tanh)."""

from __future__ import annotations

import math

import numpy as np
import pytest

from model.config import (
    INPUT_SCALE,
    INPUT_ZERO_POINT,
    INT8_MAX,
    INT8_MIN,
    LUT_SIZE,
    RELU_OUTPUT_SCALE,
    RELU_OUTPUT_ZERO_POINT,
    SIGMOID_OUTPUT_SCALE,
    SIGMOID_OUTPUT_ZERO_POINT,
    TANH_OUTPUT_SCALE,
    TANH_OUTPUT_ZERO_POINT,
)
from model.quantization import dequantize
from model.reference import (
    relu_float,
    relu_int8,
    sigmoid_float,
    sigmoid_int8,
    tanh_float,
    tanh_int8,
)

ALL_CODES = np.arange(INT8_MIN, INT8_MAX + 1, dtype=np.int64)


class TestReluFloat:
    def test_negative_zero_positive(self) -> None:
        assert relu_float(-1.0) == 0.0
        assert relu_float(0.0) == 0.0
        assert relu_float(2.5) == 2.5

    def test_scalar_and_array(self) -> None:
        assert isinstance(relu_float(-3.0), float)
        out = relu_float(np.array([-2.0, 0.0, 3.0]))
        assert isinstance(out, np.ndarray)
        np.testing.assert_allclose(out, [0.0, 0.0, 3.0])


class TestSigmoidFloat:
    def test_zero_is_half(self) -> None:
        assert sigmoid_float(0.0) == pytest.approx(0.5)

    def test_large_positive_near_one(self) -> None:
        assert sigmoid_float(20.0) == pytest.approx(1.0)

    def test_large_negative_near_zero(self) -> None:
        assert sigmoid_float(-20.0) == pytest.approx(0.0, abs=1e-8)

    def test_matches_definition(self) -> None:
        x = 1.5
        expected = 1.0 / (1.0 + math.exp(-x))
        assert sigmoid_float(x) == pytest.approx(expected)

    def test_scalar_and_array(self) -> None:
        assert isinstance(sigmoid_float(0.0), float)
        out = sigmoid_float(np.array([-1.0, 0.0, 1.0]))
        assert isinstance(out, np.ndarray)
        assert out.shape == (3,)


class TestTanhFloat:
    def test_zero(self) -> None:
        assert tanh_float(0.0) == 0.0

    def test_odd_function(self) -> None:
        assert tanh_float(1.0) == pytest.approx(-tanh_float(-1.0))

    def test_matches_math(self) -> None:
        assert tanh_float(0.75) == pytest.approx(math.tanh(0.75))

    def test_scalar_and_array(self) -> None:
        assert isinstance(tanh_float(0.0), float)
        out = tanh_float(np.array([-1.0, 0.0, 1.0]))
        assert isinstance(out, np.ndarray)
        assert out.shape == (3,)


class TestReluInt8:
    def test_identity_with_max_q_zero(self) -> None:
        """Przy tej skali ReLU int8 ≡ max(q, 0) dla wszystkich 256 kodów."""
        for q in range(INT8_MIN, INT8_MAX + 1):
            assert relu_int8(q) == max(q, 0)

    def test_array_all_codes(self) -> None:
        expected = np.maximum(ALL_CODES, 0).astype(np.int8)
        out = relu_int8(ALL_CODES)
        assert isinstance(out, np.ndarray)
        np.testing.assert_array_equal(out, expected)

    def test_negative_maps_to_zero(self) -> None:
        assert relu_int8(-128) == 0
        assert relu_int8(-1) == 0

    def test_nonnegative_unchanged(self) -> None:
        assert relu_int8(0) == 0
        assert relu_int8(1) == 1
        assert relu_int8(127) == 127


class TestSigmoidInt8:
    def test_zero_input_code_zero_dequant_half(self) -> None:
        """Sigmoid(0) → kod 0; po dekwantyzacji dokładnie 0,5."""
        q_out = sigmoid_int8(0)
        assert q_out == 0
        y = dequantize(q_out, SIGMOID_OUTPUT_SCALE, SIGMOID_OUTPUT_ZERO_POINT)
        assert y == 0.5

    def test_large_positive_saturates_to_127(self) -> None:
        # q=127 → x ≈ 7.9375; sigmoid ≈ 1 → saturacja do 127 (jedynka się nie mieści)
        assert sigmoid_int8(127) == 127
        # x=6 (q=96): sigmoid(6) ≈ 0.9975 → round(0.9975*256)-128 = 127
        assert sigmoid_int8(96) == 127

    def test_large_negative_near_minus_128(self) -> None:
        # sigmoid(-8) ≈ 0.0003 → po kwantyzacji blisko -128
        assert sigmoid_int8(-128) == -128

    def test_scalar_stays_scalar(self) -> None:
        assert isinstance(sigmoid_int8(0), int)


class TestTanhInt8:
    def test_zero_input_code_zero(self) -> None:
        """Tanh(0) → 0."""
        assert tanh_int8(0) == 0
        y = dequantize(0, TANH_OUTPUT_SCALE, TANH_OUTPUT_ZERO_POINT)
        assert y == 0.0

    def test_large_positive_saturates_to_127(self) -> None:
        assert tanh_int8(127) == 127
        # x=4 (q=64): tanh(4) ≈ 0.9993 → round(0.9993*128)=128 → sat 127
        assert tanh_int8(64) == 127

    def test_large_negative_saturates_to_minus_128(self) -> None:
        assert tanh_int8(-128) == -128

    def test_odd_symmetry_where_representable(self) -> None:
        # dla małych |q| tanh jest niemal nieparzysta; sprawdź q=1
        assert tanh_int8(1) == -tanh_int8(-1)

    def test_scalar_stays_scalar(self) -> None:
        assert isinstance(tanh_int8(0), int)


class TestInt8PipelineConsistency:
    """Int8 = dequantize → float → quantize z parametrami z config."""

    def test_relu_matches_manual_pipeline(self) -> None:
        for q in (-128, -16, 0, 16, 127):
            x = dequantize(q, INPUT_SCALE, INPUT_ZERO_POINT)
            y = relu_float(x)
            expected = int(
                np.round(y / RELU_OUTPUT_SCALE) + RELU_OUTPUT_ZERO_POINT
            )
            expected = int(np.clip(expected, INT8_MIN, INT8_MAX))
            assert relu_int8(q) == expected

    def test_all_functions_cover_256_codes(self) -> None:
        assert len(ALL_CODES) == LUT_SIZE
        for fn in (relu_int8, sigmoid_int8, tanh_int8):
            out = fn(ALL_CODES)
            assert out.shape == (LUT_SIZE,)
            assert out.dtype == np.int8
            assert int(out.min()) >= INT8_MIN
            assert int(out.max()) <= INT8_MAX
