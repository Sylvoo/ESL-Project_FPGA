"""Metryki błędu kwantyzacji, wykresy oraz raport rozmiaru tablic LUT."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np

from model.config import (
    LUT_SIZE,
    METRICS_COMPARISON_PLOT_PATH,
    METRICS_REPORT_PATH,
    OUTPUT_PARAMS,
    PLOT_PATHS,
    PLOTS_DIR,
    PROJECT_ROOT,
    REPORTS_DIR,
)
from model.lut_generator import build_csv_rows, int8_to_hex_byte

FUNCTION_NAMES = ("relu", "sigmoid", "tanh")

# Przykładowe kody do raportu (plus ewentualne nasycenie do 127)
SAMPLE_CODES = (-128, -1, 0, 1, 127)

LUT_ENTRIES = LUT_SIZE
LUT_BYTES = LUT_SIZE  # 1 bajt na wpis
LUT_BITS = LUT_SIZE * 8


@dataclass(frozen=True)
class Metrics:
    """Metryki w dziedzinie float po dekwantyzacji wyjścia."""

    mae: float
    max_error: float
    rmse: float


def compute_metrics(absolute_errors: np.ndarray) -> Metrics:
    """MAE, Max Error i RMSE z błędu bezwzględnego po wszystkich kodach."""
    err = np.asarray(absolute_errors, dtype=np.float64)
    if err.size == 0:
        raise ValueError("absolute_errors must not be empty")
    mae = float(np.mean(err))
    max_error = float(np.max(err))
    rmse = float(np.sqrt(np.mean(err ** 2)))
    return Metrics(mae=mae, max_error=max_error, rmse=rmse)


def metrics_from_rows(rows: list[dict[str, object]]) -> Metrics:
    """Policz metryki z wierszy CSV (kolumna ``absolute_error``)."""
    abs_err = np.array([float(r["absolute_error"]) for r in rows], dtype=np.float64)
    return compute_metrics(abs_err)


def compute_all_metrics(
    names: Iterable[str] | None = None,
) -> dict[str, tuple[list[dict[str, object]], Metrics]]:
    """Dla każdej funkcji: wiersze CSV + metryki."""
    selected = list(names) if names is not None else list(FUNCTION_NAMES)
    result: dict[str, tuple[list[dict[str, object]], Metrics]] = {}
    for name in selected:
        rows = build_csv_rows(name)
        result[name] = (rows, metrics_from_rows(rows))
    return result


def _row_by_code(rows: list[dict[str, object]], q: int) -> dict[str, object]:
    for r in rows:
        if int(r["input_int8"]) == q:
            return r
    raise KeyError(f"no row for input_int8={q}")


def _saturation_sample(
    rows: list[dict[str, object]],
) -> dict[str, object] | None:
    """Pierwszy kod (od -128) z wyjściem 127 — przykład nasycenia, jeśli występuje."""
    for r in rows:
        if int(r["output_int8"]) == 127:
            return r
    return None


def plot_function_comparison(
    name: str,
    rows: list[dict[str, object]],
    path: Path,
) -> None:
    """Krzywa float vs wynik po kwantyzacji oraz błąd bezwzględny od wejścia."""
    x = np.array([float(r["input_float"]) for r in rows], dtype=np.float64)
    y_float = np.array([float(r["output_float"]) for r in rows], dtype=np.float64)
    y_deq = np.array([float(r["output_dequantized"]) for r in rows], dtype=np.float64)
    abs_err = np.array([float(r["absolute_error"]) for r in rows], dtype=np.float64)

    path.parent.mkdir(parents=True, exist_ok=True)
    fig, (ax_fn, ax_err) = plt.subplots(2, 1, figsize=(8, 7), sharex=True)

    ax_fn.plot(x, y_float, label="float", linewidth=1.5)
    ax_fn.plot(x, y_deq, label="po kwantyzacji (dekwantyzowane)", linewidth=1.2, alpha=0.9)
    ax_fn.set_ylabel("y")
    ax_fn.set_title(f"{name}: float vs wynik po kwantyzacji")
    ax_fn.legend(loc="best")
    ax_fn.grid(True, alpha=0.3)

    ax_err.plot(x, abs_err, color="C3", linewidth=1.2)
    ax_err.set_xlabel("wejście x (po dekwantyzacji)")
    ax_err.set_ylabel("|y − y_deq|")
    ax_err.set_title(f"{name}: błąd bezwzględny")
    ax_err.grid(True, alpha=0.3)

    fig.tight_layout()
    fig.savefig(path, dpi=120)
    plt.close(fig)


def plot_metrics_comparison(
    metrics_by_name: dict[str, Metrics],
    path: Path,
) -> None:
    """Zestawienie MAE, Max Error i RMSE dla trzech funkcji."""
    names = [n for n in FUNCTION_NAMES if n in metrics_by_name]
    mae = [metrics_by_name[n].mae for n in names]
    max_e = [metrics_by_name[n].max_error for n in names]
    rmse = [metrics_by_name[n].rmse for n in names]

    x = np.arange(len(names), dtype=np.float64)
    width = 0.25

    path.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.bar(x - width, mae, width, label="MAE")
    ax.bar(x, max_e, width, label="Max Error")
    ax.bar(x + width, rmse, width, label="RMSE")
    ax.set_xticks(x)
    ax.set_xticklabels(names)
    ax.set_ylabel("błąd (dziedzina float)")
    ax.set_title("Porównanie metryk kwantyzacji")
    ax.legend(loc="best")
    ax.grid(True, axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(path, dpi=120)
    plt.close(fig)


def _fmt(v: float, digits: int = 8) -> str:
    return f"{v:.{digits}g}"


def write_metrics_report(
    data: dict[str, tuple[list[dict[str, object]], Metrics]],
    path: Path = METRICS_REPORT_PATH,
) -> None:
    """Zapisz ``results/reports/metryki.md`` (metryki, rozmiar LUT, przykładowe pary)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    lines: list[str] = []
    lines.append("# Metryki błędu kwantyzacji")
    lines.append("")
    lines.append("Błąd liczony w dziedzinie float: porównanie dokładnej wartości funkcji")
    lines.append("(`output_float`) z wartością po kwantyzacji i dekwantyzacji wyjścia")
    lines.append("(`output_dequantized`), dla wszystkich 256 kodów wejściowych.")
    lines.append("")
    lines.append("## Definicje")
    lines.append("")
    lines.append("- **MAE** (Mean Absolute Error): średnia `|y − y_deq|` po 256 kodach")
    lines.append("- **Max Error**: maksimum `|y − y_deq|` po 256 kodach")
    lines.append("- **RMSE** (Root Mean Square Error): `sqrt(średnia((y − y_deq)²))`")
    lines.append("")
    lines.append("## Wyniki")
    lines.append("")
    lines.append("| Funkcja | MAE | Max Error | RMSE |")
    lines.append("|---------|-----|-----------|------|")
    for name in FUNCTION_NAMES:
        if name not in data:
            continue
        m = data[name][1]
        lines.append(
            f"| {name} | {_fmt(m.mae)} | {_fmt(m.max_error)} | {_fmt(m.rmse)} |"
        )
    lines.append("")
    lines.append("## Rozmiar tablic LUT")
    lines.append("")
    lines.append(
        f"Każda funkcja: **{LUT_ENTRIES} wpisów**, **{LUT_BYTES} bajtów**, "
        f"**{LUT_BITS} bitów** (1 bajt int8 na kod)."
    )
    lines.append("")
    lines.append(
        "To jest rozmiar tablicy w pamięci / ROM, **nie** pomiar wykorzystania zasobów FPGA. "
        "Zasoby (LUT, BRAM, DSP) mierzy później Vivado."
    )
    lines.append("")
    lines.append("## Przykładowe pary wejście–wyjście")
    lines.append("")
    for name in FUNCTION_NAMES:
        if name not in data:
            continue
        rows, _ = data[name]
        out_scale, out_zp = OUTPUT_PARAMS[name]
        lines.append(f"### {name}")
        lines.append("")
        lines.append(f"Skala wyjścia `{out_scale}`, zero point `{out_zp}`.")
        lines.append("")
        lines.append(
            "| q (int8) | hex wejścia | y float | q_out | hex wyjścia | y_deq | |e| |"
        )
        lines.append(
            "|----------|-------------|---------|-------|-------------|-------|-----|"
        )
        shown: set[int] = set()
        for q in SAMPLE_CODES:
            r = _row_by_code(rows, q)
            shown.add(q)
            lines.append(_format_sample_row(r))
        sat = _saturation_sample(rows)
        if sat is not None and int(sat["input_int8"]) not in shown:
            lines.append(_format_sample_row(sat) + " ← nasycenie do 127")
        lines.append("")

    lines.append("## Ścieżki wykresów")
    lines.append("")
    for name in FUNCTION_NAMES:
        if name in PLOT_PATHS:
            rel = _rel_to_project(PLOT_PATHS[name])
            lines.append(f"- `{name}`: `{rel}`")
    lines.append(f"- zestawienie metryk: `{_rel_to_project(METRICS_COMPARISON_PLOT_PATH)}`")
    lines.append("")

    path.write_text("\n".join(lines), encoding="utf-8", newline="\n")


def _format_sample_row(r: dict[str, object]) -> str:
    q = int(r["input_int8"])
    q_out = int(r["output_int8"])
    return (
        f"| {q} | {int8_to_hex_byte(q)} | {_fmt(float(r['output_float']))} | "
        f"{q_out} | {int8_to_hex_byte(q_out)} | {_fmt(float(r['output_dequantized']))} | "
        f"{_fmt(float(r['absolute_error']))} |"
    )


def _rel_to_project(path: Path) -> str:
    try:
        return path.resolve().relative_to(PROJECT_ROOT.resolve()).as_posix()
    except ValueError:
        return path.as_posix()


def generate_analysis(
    names: Iterable[str] | None = None,
) -> dict[str, Metrics]:
    """Policz metryki, zapisz wykresy, raport ``metryki.md`` oraz notatki docs/.

    Zwraca mapę nazwa → ``Metrics``.
    """
    PLOTS_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    data = compute_all_metrics(names)
    metrics_only = {name: m for name, (_, m) in data.items()}

    for name, (rows, _) in data.items():
        plot_function_comparison(name, rows, PLOT_PATHS[name])

    plot_metrics_comparison(metrics_only, METRICS_COMPARISON_PLOT_PATH)
    write_metrics_report(data, METRICS_REPORT_PATH)

    # Import lokalny: unika cykli handoff → analysis przy starcie modułu
    from model.handoff import generate_handoff_docs

    generate_handoff_docs(data=data)
    return metrics_only


def main() -> None:
    metrics = generate_analysis()
    for name, m in metrics.items():
        print(
            f"{name}: MAE={_fmt(m.mae)} MaxError={_fmt(m.max_error)} RMSE={_fmt(m.rmse)}"
        )
        print(f"  plot: {PLOT_PATHS[name]}")
    print(f"comparison: {METRICS_COMPARISON_PLOT_PATH}")
    print(f"report: {METRICS_REPORT_PATH}")
    print(
        f"LUT size per function: {LUT_ENTRIES} entries, "
        f"{LUT_BYTES} bytes, {LUT_BITS} bits"
    )
    from model.config import DOCS_KAROL_PATH, DOCS_KINGA_PATH

    print(f"docs: {DOCS_KAROL_PATH}, {DOCS_KINGA_PATH}")


if __name__ == "__main__":
    main()
