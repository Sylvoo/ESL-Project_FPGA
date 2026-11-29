"""Testy generatora LUT: zgodność z modelem int8, format HEX i CSV."""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import pytest

from model.config import (
    CSV_PATHS,
    HEX_PATHS,
    INT8_MAX,
    INT8_MIN,
    LUT_SIZE,
)
from model.lut_generator import (
    CSV_COLUMNS,
    ALL_CODES,
    build_csv_rows,
    generate_all,
    generate_lut_codes,
    int8_to_hex_byte,
    write_csv,
    write_hex,
)
from model.reference import relu_int8, sigmoid_int8, tanh_int8

INT8_FNS = {
    "relu": relu_int8,
    "sigmoid": sigmoid_int8,
    "tanh": tanh_int8,
}


class TestInt8ToHexByte:
    def test_u2_format(self) -> None:
        assert int8_to_hex_byte(0) == "00"
        assert int8_to_hex_byte(1) == "01"
        assert int8_to_hex_byte(127) == "7F"
        assert int8_to_hex_byte(-1) == "FF"
        assert int8_to_hex_byte(-128) == "80"


class TestLutMatchesInt8:
    """LUT zgadza się z modelem int8 dla 768 kodów (3 × 256)."""

    @pytest.mark.parametrize("name", ["relu", "sigmoid", "tanh"])
    def test_all_256_codes(self, name: str) -> None:
        codes = generate_lut_codes(name)
        expected = INT8_FNS[name](ALL_CODES)
        assert codes.shape == (LUT_SIZE,)
        np.testing.assert_array_equal(codes, expected)

    def test_address_order_q_plus_128(self) -> None:
        codes = generate_lut_codes("relu")
        # linia / adres 0 → q = -128; adres 128 → q = 0
        assert int(codes[0]) == relu_int8(-128)
        assert int(codes[128]) == relu_int8(0)
        assert int(codes[255]) == relu_int8(127)
        for addr, q in enumerate(range(INT8_MIN, INT8_MAX + 1)):
            assert int(codes[addr]) == relu_int8(q)


class TestHexFormat:
    def test_256_lines_uppercase_u2_lf(self, tmp_path: Path) -> None:
        codes = generate_lut_codes("sigmoid")
        path = tmp_path / "sigmoid_lut.hex"
        write_hex(codes, path)

        raw = path.read_bytes()
        assert b"\r" not in raw  # wyłącznie LF
        text = raw.decode("ascii")
        lines = text.split("\n")
        # trailing newline → ostatni element pusty
        assert lines[-1] == ""
        body = lines[:-1]
        assert len(body) == LUT_SIZE

        for i, line in enumerate(body):
            assert len(line) == 2
            assert line == line.upper()
            assert "0x" not in line.lower()
            assert line == int8_to_hex_byte(int(codes[i]))

        # linia 0 = wyjście dla q=-128; linia 128 = q=0
        assert body[0] == int8_to_hex_byte(int(codes[0]))
        assert body[128] == int8_to_hex_byte(int(codes[128]))


class TestCsvFormat:
    def test_columns_and_row_count(self) -> None:
        rows = build_csv_rows("tanh")
        assert len(rows) == LUT_SIZE
        assert tuple(rows[0].keys()) == CSV_COLUMNS
        assert rows[0]["input_int8"] == INT8_MIN
        assert rows[128]["input_int8"] == 0
        assert rows[255]["input_int8"] == INT8_MAX

    def test_relu_relative_error_nan_when_float_zero(self) -> None:
        """Względny błąd ReLU dla wyjścia float 0 jest NaN."""
        rows = build_csv_rows("relu")
        zero_rows = [r for r in rows if r["output_float"] == 0.0]
        assert zero_rows  # kody ujemne i 0
        for r in zero_rows:
            assert isinstance(r["relative_error"], float)
            assert math.isnan(r["relative_error"])

    def test_csv_writes_nan_token(self, tmp_path: Path) -> None:
        rows = build_csv_rows("relu")
        path = tmp_path / "relu_lut.csv"
        write_csv(rows, path)
        text = path.read_text(encoding="utf-8")
        header = text.splitlines()[0]
        assert header == ",".join(CSV_COLUMNS)
        # przynajmniej jeden NaN w kolumnie relative_error
        assert ",NaN" in text or text.rstrip().endswith("NaN")

    def test_output_int8_matches_model(self) -> None:
        for name, fn in INT8_FNS.items():
            rows = build_csv_rows(name)
            for r in rows:
                assert r["output_int8"] == fn(r["input_int8"])


class TestGenerateAll:
    def test_writes_hex_and_csv_to_config_paths(self) -> None:
        result = generate_all()
        assert set(result) == {"relu", "sigmoid", "tanh"}
        for name in ("relu", "sigmoid", "tanh"):
            assert HEX_PATHS[name].is_file()
            assert CSV_PATHS[name].is_file()
            hex_lines = [
                ln for ln in HEX_PATHS[name].read_text(encoding="ascii").split("\n") if ln
            ]
            assert len(hex_lines) == LUT_SIZE
            np.testing.assert_array_equal(result[name], INT8_FNS[name](ALL_CODES))
