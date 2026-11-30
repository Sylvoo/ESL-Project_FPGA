"""Testy zaokrąglania half-to-even, saturacji i dekwantyzacji."""

from __future__ import annotations

import numpy as np
import pytest

from model.config import (
    INPUT_SCALE,
    INPUT_ZERO_POINT,
    INT8_MAX,
    INT8_MIN,
    RELU_OUTPUT_SCALE,
    RELU_OUTPUT_ZERO_POINT,
    SIGMOID_OUTPUT_SCALE,
    SIGMOID_OUTPUT_ZERO_POINT,
    TANH_OUTPUT_SCALE,
    TANH_OUTPUT_ZERO_POINT,
)
from model.quantization import dequantize, quantize, saturate_int8


class TestHalfToEven:
    """Zaokrąglanie half-to-even ze specyfikacji (przez quantize ze scale=1)."""

    @pytest.mark.parametrize(
        "y, expected",
        [
            (2.5, 2),
            (3.5, 4),
            (-2.5, -2),
            (-3.5, -4),
            (2.0, 2),
            (2.4, 2),
            (2.6, 3),
            (-2.4, -2),
            (-2.6, -3),
        ],
    )
    def test_round_half_even_examples(self, y: float, expected: int) -> None:
        assert quantize(y, scale=1.0, zero_point=0) == expected


class TestSaturateInt8:
    def test_in_range_unchanged(self) -> None:
        assert saturate_int8(0) == 0
        assert saturate_int8(INT8_MIN) == INT8_MIN
        assert saturate_int8(INT8_MAX) == INT8_MAX

    def test_positive_overflow_clips_to_127(self) -> None:
        assert saturate_int8(128) == 127
        assert saturate_int8(200) == 127
        assert saturate_int8(1_000_000) == 127

    def test_negative_overflow_clips_to_minus_128(self) -> None:
        assert saturate_int8(-129) == -128
        assert saturate_int8(-200) == -128
        assert saturate_int8(-1_000_000) == -128

    def test_no_wrapping_like_astype(self) -> None:
        # samo astype(int8) zawija (128 → -128); saturacja musi dać 127
        wrapped = np.asarray([128, -129], dtype=np.int64).astype(np.int8)
        np.testing.assert_array_equal(wrapped, np.array([-128, 127], dtype=np.int8))
        assert saturate_int8(128) == 127
        assert saturate_int8(-129) == -128

    def test_scalar_stays_scalar(self) -> None:
        out = saturate_int8(42)
        assert isinstance(out, int)
        assert not isinstance(out, np.ndarray)

    def test_array_keeps_shape(self) -> None:
        arr = np.array([[-200, 0], [50, 200]], dtype=np.float64)
        out = saturate_int8(arr)
        assert isinstance(out, np.ndarray)
        assert out.dtype == np.int8
        assert out.shape == (2, 2)
        np.testing.assert_array_equal(out, np.array([[-128, 0], [50, 127]], dtype=np.int8))


class TestQuantize:
    def test_saturates_after_rounding(self) -> None:
        # y/scale + zp daleko poza zakres → 127 / -128
        assert quantize(1e6, scale=1.0, zero_point=0) == 127
        assert quantize(-1e6, scale=1.0, zero_point=0) == -128

    def test_with_zero_point(self) -> None:
        # sigmoid: y=0.5, scale=1/256 → 0.5/scale = 128; + zp(-128) → 0
        assert quantize(0.5, scale=SIGMOID_OUTPUT_SCALE, zero_point=SIGMOID_OUTPUT_ZERO_POINT) == 0

    def test_input_scale_identity_for_representable(self) -> None:
        # x = q/16 → kwantyzacja z powrotem daje q
        for q in (-128, -1, 0, 1, 127):
            x = dequantize(q, INPUT_SCALE, INPUT_ZERO_POINT)
            assert quantize(x, INPUT_SCALE, INPUT_ZERO_POINT) == q

    def test_scalar_and_array_shapes(self) -> None:
        assert isinstance(quantize(1.0, scale=1.0), int)
        arr = np.array([0.0, 1.0, 2.0])
        out = quantize(arr, scale=1.0)
        assert isinstance(out, np.ndarray)
        assert out.shape == (3,)
        assert out.dtype == np.int8


class TestDequantize:
    def test_input_scale(self) -> None:
        assert dequantize(0, INPUT_SCALE, INPUT_ZERO_POINT) == 0.0
        assert dequantize(16, INPUT_SCALE, INPUT_ZERO_POINT) == 1.0
        assert dequantize(-128, INPUT_SCALE, INPUT_ZERO_POINT) == -8.0
        assert dequantize(127, INPUT_SCALE, INPUT_ZERO_POINT) == pytest.approx(7.9375)

    def test_sigmoid_half(self) -> None:
        # kod 0 przy skali 1/256 i zp -128 → (0 - (-128)) / 256 = 0.5
        assert dequantize(0, SIGMOID_OUTPUT_SCALE, SIGMOID_OUTPUT_ZERO_POINT) == 0.5

    def test_tanh_endpoints(self) -> None:
        assert dequantize(0, TANH_OUTPUT_SCALE, TANH_OUTPUT_ZERO_POINT) == 0.0
        assert dequantize(-128, TANH_OUTPUT_SCALE, TANH_OUTPUT_ZERO_POINT) == -1.0
        assert dequantize(127, TANH_OUTPUT_SCALE, TANH_OUTPUT_ZERO_POINT) == pytest.approx(127 / 128)

    def test_relu_output_matches_input_scale(self) -> None:
        assert RELU_OUTPUT_SCALE == INPUT_SCALE
        assert RELU_OUTPUT_ZERO_POINT == INPUT_ZERO_POINT
        assert dequantize(8, RELU_OUTPUT_SCALE, RELU_OUTPUT_ZERO_POINT) == 0.5

    def test_out_of_range_raises(self) -> None:
        with pytest.raises(ValueError):
            dequantize(128, INPUT_SCALE, INPUT_ZERO_POINT)
        with pytest.raises(ValueError):
            dequantize(-129, INPUT_SCALE, INPUT_ZERO_POINT)
        with pytest.raises(ValueError):
            dequantize(np.array([0, 200]), INPUT_SCALE, INPUT_ZERO_POINT)

    def test_no_wrapping_on_out_of_range(self) -> None:
        # zawinięcie int8(128) == -128 dałoby -8 zamiast błędu
        with pytest.raises(ValueError):
            dequantize(128, INPUT_SCALE, INPUT_ZERO_POINT)

    def test_scalar_and_array_shapes(self) -> None:
        out = dequantize(16, INPUT_SCALE, INPUT_ZERO_POINT)
        assert isinstance(out, float)
        arr = np.array([-128, 0, 127], dtype=np.int64)
        out_arr = dequantize(arr, INPUT_SCALE, INPUT_ZERO_POINT)
        assert isinstance(out_arr, np.ndarray)
        assert out_arr.shape == (3,)
        assert out_arr.dtype == np.float64
        np.testing.assert_allclose(out_arr, [-8.0, 0.0, 7.9375])
