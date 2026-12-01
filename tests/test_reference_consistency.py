"""Sprawdza dla każdej funkcji i wszystkich 256 kodów q = -128..127:

    *_int8(q) == HEX[q + 128] == CSV.output_int8

oraz (ReLU) zgodność z logiką kombinacyjną max(q, 0).

Uruchomienie z korzenia repozytorium:
    python -m pytest tests/test_reference_consistency.py -v
albo bez pytesta:
    python tests/test_reference_consistency.py
"""

from __future__ import annotations

import csv
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest

from model.config import CSV_PATHS, HEX_PATHS
from model.reference import relu_int8, sigmoid_int8, tanh_int8

INT8_FUNCS = {"relu": relu_int8, "sigmoid": sigmoid_int8, "tanh": tanh_int8}
CODES = range(-128, 128)
HEX_LINE = re.compile(r"^[0-9A-F]{2}$")


def u8_to_int8(b: int) -> int:
    """Bajt U2 (0..255) -> signed int8."""
    return b - 256 if b >= 128 else b


def load_hex(name: str) -> list[int]:
    lines = HEX_PATHS[name].read_text(encoding="ascii").splitlines()
    assert len(lines) == 256, f"{name}.hex: {len(lines)} linii zamiast 256"
    bad = [(i, l) for i, l in enumerate(lines) if not HEX_LINE.match(l)]
    assert not bad, f"{name}.hex: błędny format linii (adres, tekst): {bad[:5]}"
    return [u8_to_int8(int(l, 16)) for l in lines]


def load_csv(name: str) -> list[dict[str, str]]:
    with CSV_PATHS[name].open(encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    assert len(rows) == 256, f"{name}.csv: {len(rows)} wierszy zamiast 256"
    return rows


def describe(name: str, q: int, expected: int, got: int, source: str) -> str:
    return (
        f"{name} q={q} (adres {q + 128}): oczekiwano {expected}, "
        f"{source} daje {got}"
    )


@pytest.mark.parametrize("name", INT8_FUNCS)
def test_hex_matches_model(name: str) -> None:
    hex_vals = load_hex(name)
    fn = INT8_FUNCS[name]
    errors = [
        describe(name, q, int(fn(q)), hex_vals[q + 128], "HEX")
        for q in CODES
        if int(fn(q)) != hex_vals[q + 128]
    ]
    assert not errors, "\n".join(errors)


@pytest.mark.parametrize("name", INT8_FUNCS)
def test_csv_matches_model(name: str) -> None:
    rows = load_csv(name)
    fn = INT8_FUNCS[name]

    inputs = [int(r["input_int8"]) for r in rows]
    assert inputs == list(CODES), f"{name}.csv: input_int8 nie idzie od -128 do 127"
    errors = [
        describe(name, q, int(fn(q)), int(rows[q + 128]["output_int8"]), "CSV")
        for q in CODES
        if int(fn(q)) != int(rows[q + 128]["output_int8"])
    ]
    assert not errors, "\n".join(errors)


@pytest.mark.parametrize("name", INT8_FUNCS)
def test_hex_matches_csv(name: str) -> None:
    hex_vals = load_hex(name)
    rows = load_csv(name)
    errors = [
        describe(name, q, int(rows[q + 128]["output_int8"]), hex_vals[q + 128], "HEX")
        for q in CODES
        if int(rows[q + 128]["output_int8"]) != hex_vals[q + 128]
    ]
    assert not errors, "\n".join(errors)


def test_relu_combinational_equals_model_and_lut() -> None:
    hex_vals = load_hex("relu")
    for q in CODES:
        comb = max(q, 0)
        assert comb == int(relu_int8(q)), f"relu q={q}: max(q,0)={comb} != relu_int8"
        assert comb == hex_vals[q + 128], f"relu q={q}: max(q,0)={comb} != HEX"


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-v"]))