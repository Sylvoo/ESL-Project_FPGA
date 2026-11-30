"""Uniwersalny generator LUT: HEX ($readmemh) oraz CSV dla ReLU, sigmoid, tanh."""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Callable, Iterable

import numpy as np

from model.config import (
    CSV_PATHS,
    HEX_PATHS,
    INPUT_SCALE,
    INPUT_ZERO_POINT,
    INT8_MAX,
    INT8_MIN,
    LUT_DIR,
    LUT_SIZE,
    OUTPUT_PARAMS,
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

CSV_COLUMNS = (
    "input_int8",
    "input_float",
    "output_float",
    "output_int8",
    "output_dequantized",
    "absolute_error",
    "relative_error",
)

# Kolejność kodów: adres = q + 128 → linia 0 to q=-128, linia 128 to q=0
ALL_CODES = np.arange(INT8_MIN, INT8_MAX + 1, dtype=np.int64)

_FUNCTIONS: dict[str, tuple[Callable, Callable]] = {
    "relu": (relu_float, relu_int8),
    "sigmoid": (sigmoid_float, sigmoid_int8),
    "tanh": (tanh_float, tanh_int8),
}


def int8_to_hex_byte(q: int) -> str:
    """Kod int8 jako dwa znaki hex wielkimi literami (U2), bez prefiksu ``0x``."""
    return format(int(q) & 0xFF, "02X")


def generate_lut_codes(name: str) -> np.ndarray:
    """Wygeneruj 256 kodów wyjściowych int8 w kolejności adresów ``q + 128``."""
    if name not in _FUNCTIONS:
        raise ValueError(f"unknown function: {name!r}; expected one of {list(_FUNCTIONS)}")
    _, int8_fn = _FUNCTIONS[name]
    out = int8_fn(ALL_CODES)
    assert out.shape == (LUT_SIZE,)
    return np.asarray(out, dtype=np.int8)


def write_hex(codes: Iterable[int], path: Path) -> None:
    """Zapisz HEX zgodny z ``$readmemh``: 256 linii, LF, U2, wielkie litery."""
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [int8_to_hex_byte(int(q)) for q in codes]
    if len(lines) != LUT_SIZE:
        raise ValueError(f"HEX requires {LUT_SIZE} entries, got {len(lines)}")
    # Koniec linii LF (niezależnie od platformy)
    path.write_text("\n".join(lines) + "\n", encoding="ascii", newline="\n")


def build_csv_rows(name: str) -> list[dict[str, object]]:
    """Zbuduj wiersze CSV dla jednej funkcji (kolejność ``q`` od -128 do 127)."""
    if name not in _FUNCTIONS:
        raise ValueError(f"unknown function: {name!r}; expected one of {list(_FUNCTIONS)}")

    float_fn, int8_fn = _FUNCTIONS[name]
    out_scale, out_zp = OUTPUT_PARAMS[name]

    rows: list[dict[str, object]] = []
    for q in ALL_CODES:
        q_i = int(q)
        x = float(dequantize(q_i, INPUT_SCALE, INPUT_ZERO_POINT))
        y = float(float_fn(x))
        q_out = int(int8_fn(q_i))
        y_deq = float(dequantize(q_out, out_scale, out_zp))
        abs_err = abs(y - y_deq)
        if y == 0.0:
            rel_err: float = float("nan")
        else:
            rel_err = abs_err / abs(y)
        rows.append(
            {
                "input_int8": q_i,
                "input_float": x,
                "output_float": y,
                "output_int8": q_out,
                "output_dequantized": y_deq,
                "absolute_error": abs_err,
                "relative_error": rel_err,
            }
        )
    return rows


def write_csv(rows: list[dict[str, object]], path: Path) -> None:
    """Zapisz CSV z uzgodnionymi kolumnami; ``NaN`` jako tekst ``NaN``."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=CSV_COLUMNS, lineterminator="\n")
        writer.writeheader()
        for row in rows:
            out = dict(row)
            rel = out["relative_error"]
            if isinstance(rel, float) and np.isnan(rel):
                out["relative_error"] = "NaN"
            writer.writerow(out)


def generate_all(names: Iterable[str] | None = None) -> dict[str, np.ndarray]:
    """Wygeneruj HEX i CSV dla wybranych (domyślnie wszystkich) funkcji.

    Odświeża też notatki ``docs/dla_karola.md`` i ``docs/dla_kingi.md``.
    Zwraca mapę nazwa → tablica 256 kodów int8.
    """
    LUT_DIR.mkdir(parents=True, exist_ok=True)
    selected = list(names) if names is not None else list(_FUNCTIONS.keys())
    result: dict[str, np.ndarray] = {}
    for name in selected:
        codes = generate_lut_codes(name)
        write_hex(codes, HEX_PATHS[name])
        write_csv(build_csv_rows(name), CSV_PATHS[name])
        result[name] = codes
    # Import lokalny: unika cykli przy ładowaniu analysis → lut_generator
    from model.handoff import generate_handoff_docs

    generate_handoff_docs(names=selected)
    return result


def main() -> None:
    generated = generate_all()
    for name, codes in generated.items():
        print(f"{name}: {HEX_PATHS[name]} ({len(codes)} entries), {CSV_PATHS[name]}")
    from model.config import DOCS_KAROL_PATH, DOCS_KINGA_PATH

    print(f"docs: {DOCS_KAROL_PATH}, {DOCS_KINGA_PATH}")


if __name__ == "__main__":
    main()
