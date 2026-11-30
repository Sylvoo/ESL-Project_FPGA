"""Generator notatek przekazania: ``docs/dla_karola.md`` i ``docs/dla_kingi.md``.

Źródłem prawdy są ``model/config.py`` oraz aktualne wiersze LUT / metryki —
ręczne poprawki w markdownie zostaną nadpisane przy następnym uruchomieniu.
"""

from __future__ import annotations

from pathlib import Path
from typing import Iterable

from model.analysis import (
    FUNCTION_NAMES,
    LUT_BITS,
    LUT_BYTES,
    LUT_ENTRIES,
    Metrics,
    SAMPLE_CODES,
    _fmt,
    _rel_to_project,
    _row_by_code,
    _saturation_sample,
    compute_all_metrics,
)
from model.config import (
    CSV_PATHS,
    DOCS_DIR,
    DOCS_KAROL_PATH,
    DOCS_KINGA_PATH,
    HEX_PATHS,
    INPUT_SCALE,
    INPUT_ZERO_POINT,
    INT8_MAX,
    INT8_MIN,
    METRICS_COMPARISON_PLOT_PATH,
    METRICS_REPORT_PATH,
    OUTPUT_PARAMS,
    PLOT_PATHS,
)
from model.lut_generator import CSV_COLUMNS, int8_to_hex_byte

# Znane skale potęg dwójki — czytelny zapis ułamkowy w notatkach
_SCALE_FRACTIONS: dict[float, str] = {
    1 / 16: "1/16",
    1 / 128: "1/128",
    1 / 256: "1/256",
}


def scale_label(scale: float) -> str:
    """Zwróć ułamek (np. ``1/16``) dla znanych skal, w przeciwnym razie float."""
    for known, label in _SCALE_FRACTIONS.items():
        if abs(float(scale) - known) < 1e-15:
            return label
    return _fmt(float(scale))


def _sample_rows_for(
    rows: list[dict[str, object]],
) -> list[tuple[dict[str, object], str]]:
    """Pary ze ``SAMPLE_CODES`` oraz ewentualny wiersz nasycenia do 127."""
    shown: set[int] = set()
    out: list[tuple[dict[str, object], str]] = []
    for q in SAMPLE_CODES:
        r = _row_by_code(rows, q)
        shown.add(q)
        out.append((r, ""))
    sat = _saturation_sample(rows)
    if sat is not None and int(sat["input_int8"]) not in shown:
        out.append((sat, " (nasycenie do 127)"))
    return out


def _format_io_table(rows: list[dict[str, object]]) -> list[str]:
    lines = [
        "| q (dec) | hex wejścia | q_out (dec) | hex wyjścia |",
        "|---------|-------------|-------------|-------------|",
    ]
    for r, note in _sample_rows_for(rows):
        q = int(r["input_int8"])
        q_out = int(r["output_int8"])
        lines.append(
            f"| {q} | {int8_to_hex_byte(q)} | {q_out} | "
            f"{int8_to_hex_byte(q_out)} |{note}"
        )
    return lines


def _format_io_table_kinga(rows: list[dict[str, object]]) -> list[str]:
    lines = [
        "| q (int8) | x float | y float | q_out | y_deq | |e| |",
        "|----------|---------|---------|-------|-------|-----|",
    ]
    for r, note in _sample_rows_for(rows):
        q = int(r["input_int8"])
        q_out = int(r["output_int8"])
        lines.append(
            f"| {q} | {_fmt(float(r['input_float']))} | "
            f"{_fmt(float(r['output_float']))} | {q_out} | "
            f"{_fmt(float(r['output_dequantized']))} | "
            f"{_fmt(float(r['absolute_error']))} |{note}"
        )
    return lines


def build_karol_markdown(
    data: dict[str, tuple[list[dict[str, object]], Metrics]],
) -> str:
    """Zbuduj treść ``docs/dla_karola.md`` (MyHDL / sprzęt)."""
    lines: list[str] = []
    lines.append("# Notatka dla Karola — HEX i model int8 (MyHDL)")
    lines.append("")
    lines.append(
        "Dokument generowany automatycznie z `model/config.py` i aktualnych LUT. "
        "Nie poprawiaj liczb ręcznie — przy następnym generowaniu zostaną nadpisane."
    )
    lines.append("")

    lines.append("## Pliki HEX")
    lines.append("")
    lines.append(
        "Trzy tablice po 256 bajtów. Adres w pamięci = `q + 128` "
        "(linia 0 → `q = -128`, linia 128 → `q = 0`)."
    )
    lines.append("")
    lines.append("| Funkcja | Ścieżka | Rola w sprzęcie |")
    lines.append("|---------|---------|-----------------|")
    lines.append(
        f"| relu | `{_rel_to_project(HEX_PATHS['relu'])}` | "
        "Tylko porównanie z logiką kombinacyjną `max(q, 0)` "
        "(multiplekser po bicie znaku). **Nie** ładuj tej LUT jako bazowej implementacji ReLU. |"
    )
    lines.append(
        f"| sigmoid | `{_rel_to_project(HEX_PATHS['sigmoid'])}` | "
        "Wariant bazowy: pełna LUT + `$readmemh`. |"
    )
    lines.append(
        f"| tanh | `{_rel_to_project(HEX_PATHS['tanh'])}` | "
        "Wariant bazowy: pełna LUT + `$readmemh`. |"
    )
    lines.append("")

    lines.append("## Format `$readmemh`")
    lines.append("")
    lines.append("- dokładnie **256 linii**")
    lines.append("- jedna wartość na linię: **dwa znaki hex wielkimi literami**, bez `0x`")
    lines.append("- kodowanie **U2** (np. `-128` → `80`, `-1` → `FF`, `127` → `7F`)")
    lines.append("- koniec linii **LF** (`\\n`), bez nagłówka, bez pustych linii w środku")
    lines.append("- linia o numerze `q + 128` to wyjście dla kodu wejściowego `q`")
    lines.append("")

    lines.append("## Parametry kwantyzacji")
    lines.append("")
    lines.append("### Wejście (wspólne dla wszystkich funkcji)")
    lines.append("")
    lines.append(f"- skala: `{scale_label(INPUT_SCALE)}` (`{INPUT_SCALE}`)")
    lines.append(f"- zero point: `{INPUT_ZERO_POINT}`")
    lines.append(
        f"- zakres rzeczywisty: ok. `{INT8_MIN * INPUT_SCALE}` … "
        f"`{(INT8_MAX - INPUT_ZERO_POINT) * INPUT_SCALE}`"
    )
    lines.append("")
    lines.append("### Wyjścia")
    lines.append("")
    lines.append("| Funkcja | Skala | Zero point |")
    lines.append("|---------|-------|------------|")
    for name in FUNCTION_NAMES:
        scale, zp = OUTPUT_PARAMS[name]
        lines.append(
            f"| {name} | `{scale_label(scale)}` (`{scale}`) | `{zp}` |"
        )
    lines.append("")
    lines.append("### Wzory")
    lines.append("")
    lines.append("- **Dekwantyzacja:** `x = (q - zero_point) * scale`")
    lines.append(
        "- **Kwantyzacja:** "
        "`q_out = clip(round_half_even(y / scale_out) + zero_point_out, -128, 127)`"
    )
    lines.append(
        "- **Half-to-even** (banker's rounding): `2.5 → 2`, `3.5 → 4`, "
        "`-2.5 → -2`, `-3.5 → -4`"
    )
    lines.append(
        f"- **Saturacja** do `[{INT8_MIN}, {INT8_MAX}]` **przed** rzutowaniem na int8 "
        "(zwykłe `astype(int8)` zawija — tego nie używaj)"
    )
    lines.append("")

    lines.append("## Co robi sprzęt")
    lines.append("")
    lines.append(
        "Implementacja sigmoid i tanh **nie liczy** funkcji float. "
        "Dla każdego kodu `q` odczytuje gotowy bajt z tablicy HEX."
    )
    lines.append("")
    lines.append(
        "Wynik symulacji MyHDL dla każdego `q` ∈ [−128, 127] musi być **bitowo równy**:"
    )
    lines.append("")
    lines.append("1. bajtowi z odpowiadającej linii HEX (`adres = q + 128`),")
    lines.append("2. wynikowi modelu Python `sigmoid_int8(q)` / `tanh_int8(q)` / `relu_int8(q)`.")
    lines.append("")
    lines.append(
        "Dla ReLU wariant bazowy to logika kombinacyjna równoważna `max(q, 0)` "
        "(przy tej skali wejścia i wyjścia). Pełna LUT ReLU służy wyłącznie do porównania."
    )
    lines.append("")

    lines.append("## Przykładowe pary wejście–wyjście")
    lines.append("")
    lines.append(
        "Kody dziesiętne i hex (U2). Wśród nich: `q = -128, -1, 0, 1, 127` "
        "oraz pierwszy kod z nasyceniem wyjścia do 127 (jeśli występuje)."
    )
    lines.append("")
    for name in FUNCTION_NAMES:
        if name not in data:
            continue
        rows, _ = data[name]
        out_scale, out_zp = OUTPUT_PARAMS[name]
        lines.append(f"### {name}")
        lines.append("")
        lines.append(
            f"Skala wyjścia `{scale_label(out_scale)}`, zero point `{out_zp}`. "
            f"HEX: `{_rel_to_project(HEX_PATHS[name])}`."
        )
        lines.append("")
        lines.extend(_format_io_table(rows))
        lines.append("")

    lines.append("## Wartość rzeczywista z kodu")
    lines.append("")
    lines.append(
        f"`x = (q - {INPUT_ZERO_POINT}) * {scale_label(INPUT_SCALE)}` "
        f"dla wejścia; analogicznie dla wyjścia z parametrami danej funkcji."
    )
    lines.append("")
    lines.append(
        "**Uwaga:** wartość `+1` **nie mieści się** w int8 dla sigmoid "
        f"(skala `{scale_label(OUTPUT_PARAMS['sigmoid'][0])}`, zp "
        f"`{OUTPUT_PARAMS['sigmoid'][1]}` → max ≈ `255/256`) ani dla tanh "
        f"(skala `{scale_label(OUTPUT_PARAMS['tanh'][0])}` → max = `127/128`). "
        "Nasycenie do kodu `127` jest oczekiwane dla dużych dodatnich wejść."
    )
    lines.append("")

    lines.append("## Czego nie używać w sprzęcie")
    lines.append("")
    lines.append(
        "Pliki CSV, wykresy w `results/plots/` oraz raport metryk "
        f"`{_rel_to_project(METRICS_REPORT_PATH)}` **nie są** wejściem sprzętu. "
        "Służą analizie błędu kwantyzacji (Kinga / dokumentacja)."
    )
    lines.append("")

    return "\n".join(lines)


def build_kinga_markdown(
    data: dict[str, tuple[list[dict[str, object]], Metrics]],
) -> str:
    """Zbuduj treść ``docs/dla_kingi.md`` (testy / synteza / dokumentacja)."""
    lines: list[str] = []
    lines.append("# Notatka dla Kingi — modele, CSV, metryki i weryfikacja")
    lines.append("")
    lines.append(
        "Dokument generowany automatycznie z `model/config.py` oraz aktualnych "
        "wyników LUT / analizy. Nie poprawiaj liczb ręcznie — przy następnym "
        "generowaniu zostaną nadpisane."
    )
    lines.append("")

    lines.append("## Modele referencyjne")
    lines.append("")
    lines.append(
        "Oczekiwanym wynikiem sprzętu jest model **int8**, nie float:"
    )
    lines.append("")
    lines.append("- `relu_int8(q)`, `sigmoid_int8(q)`, `tanh_int8(q)` z `model.reference`")
    lines.append(
        "- pipeline: dekwantyzacja wejścia → funkcja float → kwantyzacja wyjścia "
        "(half-to-even + saturacja)"
    )
    lines.append(
        "- funkcje `*_float` służą do metryk i wykresów; **nie** są złotym "
        "wzorem bitowym dla FPGA"
    )
    lines.append("")
    lines.append("### Uruchomienie")
    lines.append("")
    lines.append("```powershell")
    lines.append("python -m venv .venv")
    lines.append(".\\.venv\\Scripts\\Activate.ps1")
    lines.append("python -m pip install -r requirements.txt")
    lines.append("python -m pytest")
    lines.append("python -m model.lut_generator")
    lines.append("python -m model.analysis")
    lines.append("```")
    lines.append("")
    lines.append(
        "`lut_generator` i `analysis` odświeżają też tę notatkę oraz "
        "`docs/dla_karola.md`."
    )
    lines.append("")

    lines.append("## Parametry kwantyzacji (do ręcznego policzenia oczekiwanego kodu)")
    lines.append("")
    lines.append(
        f"**Wejście:** skala `{scale_label(INPUT_SCALE)}` (`{INPUT_SCALE}`), "
        f"zero point `{INPUT_ZERO_POINT}`."
    )
    lines.append("")
    lines.append("| Funkcja | Skala wyjścia | Zero point wyjścia |")
    lines.append("|---------|---------------|--------------------|")
    for name in FUNCTION_NAMES:
        scale, zp = OUTPUT_PARAMS[name]
        lines.append(
            f"| {name} | `{scale_label(scale)}` (`{scale}`) | `{zp}` |"
        )
    lines.append("")
    lines.append("- Dekwantyzacja: `x = (q - zp) * scale`")
    lines.append(
        "- Kwantyzacja: "
        "`q_out = clip(round_half_even(y / scale_out) + zp_out, -128, 127)`"
    )
    lines.append(
        "- Half-to-even: `2.5 → 2`, `3.5 → 4`, `-2.5 → -2`, `-3.5 → -4`"
    )
    lines.append(
        f"- Saturacja do `[{INT8_MIN}, {INT8_MAX}]` przed rzutowaniem na int8"
    )
    lines.append("")

    lines.append("## Pliki CSV")
    lines.append("")
    lines.append("Kolumny (w tej kolejności):")
    lines.append("")
    lines.append(", ".join(f"`{c}`" for c in CSV_COLUMNS))
    lines.append("")
    lines.append("- **błąd bezwzględny:** `|output_float − output_dequantized|`")
    lines.append(
        "- **błąd względny:** `|y − y_deq| / |y|`; gdy `output_float == 0` → `NaN` "
        "(te wiersze pomijane w statystyce błędu względnego)"
    )
    lines.append(
        "- kolumna **`output_int8`** = oczekiwany wynik testu sprzętu / MyHDL "
        "dla danego `input_int8`"
    )
    lines.append("")
    lines.append("| Funkcja | CSV | HEX (obraz tablicy ładowanej w MyHDL) |")
    lines.append("|---------|-----|--------------------------------------|")
    for name in FUNCTION_NAMES:
        lines.append(
            f"| {name} | `{_rel_to_project(CSV_PATHS[name])}` | "
            f"`{_rel_to_project(HEX_PATHS[name])}` |"
        )
    lines.append("")

    lines.append("## Metryki (aktualne)")
    lines.append("")
    lines.append(
        "Liczone z błędu bezwzględnego po **wszystkich 256** kodach, "
        "w dziedzinie float po dekwantyzacji wyjścia."
    )
    lines.append("")
    lines.append("- **MAE** — średnia `|y − y_deq|`")
    lines.append("- **Max Error** — maksimum `|y − y_deq|`")
    lines.append("- **RMSE** — `sqrt(średnia((y − y_deq)²))`")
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
    lines.append(
        f"Pełny raport: `{_rel_to_project(METRICS_REPORT_PATH)}`."
    )
    lines.append("")
    lines.append("### Wykresy")
    lines.append("")
    for name in FUNCTION_NAMES:
        if name in PLOT_PATHS:
            lines.append(
                f"- `{name}`: `{_rel_to_project(PLOT_PATHS[name])}`"
            )
    lines.append(
        f"- zestawienie metryk: `{_rel_to_project(METRICS_COMPARISON_PLOT_PATH)}`"
    )
    lines.append("")

    lines.append("## Rozmiar tablic LUT")
    lines.append("")
    lines.append(
        f"Na funkcję: **{LUT_ENTRIES} wpisów**, **{LUT_BYTES} bajtów**, "
        f"**{LUT_BITS} bitów** (1 bajt int8 na kod)."
    )
    lines.append("")
    lines.append(
        "To jest rozmiar tablicy w pamięci / ROM, **nie** wykorzystanie FPGA. "
        "LUT / BRAM / DSP mierzy Vivado po syntezie."
    )
    lines.append("")

    lines.append("## Przykładowe pary (z aktualnej LUT)")
    lines.append("")
    for name in FUNCTION_NAMES:
        if name not in data:
            continue
        rows, _ = data[name]
        out_scale, out_zp = OUTPUT_PARAMS[name]
        lines.append(f"### {name}")
        lines.append("")
        lines.append(
            f"Skala wyjścia `{scale_label(out_scale)}`, zero point `{out_zp}`."
        )
        lines.append("")
        lines.extend(_format_io_table_kinga(rows))
        lines.append("")

    lines.append("## Sposób weryfikacji")
    lines.append("")
    lines.append(
        "1. Dla wszystkich **256** kodów `q ∈ [-128, 127]`: wynik sprzętu / MyHDL "
        "== `*_int8(q)` == bajt HEX pod adresem `q + 128` == kolumna `output_int8` w CSV."
    )
    lines.append(
        "2. ReLU: logika kombinacyjna `max(q, 0)` i LUT ReLU muszą dać **ten sam** kod "
        "(przy tej skali wejścia i wyjścia)."
    )
    lines.append(
        "3. Test 256 kodów **nie zastępuje** pomiaru zasobów Vivado ani testu całego bloku "
        "w systemie."
    )
    lines.append("")
    lines.append("## Odtworzenie wyników")
    lines.append("")
    lines.append("```powershell")
    lines.append("python -m model.lut_generator   # HEX, CSV, notatki docs/")
    lines.append("python -m model.analysis        # wykresy, metryki.md, notatki docs/")
    lines.append("python -m pytest")
    lines.append("```")
    lines.append("")

    return "\n".join(lines)


def write_handoff_docs(
    data: dict[str, tuple[list[dict[str, object]], Metrics]],
    karol_path: Path = DOCS_KAROL_PATH,
    kinga_path: Path = DOCS_KINGA_PATH,
) -> tuple[Path, Path]:
    """Zapisz obie notatki; zwróć ścieżki plików."""
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    karol_path.write_text(build_karol_markdown(data), encoding="utf-8", newline="\n")
    kinga_path.write_text(build_kinga_markdown(data), encoding="utf-8", newline="\n")
    return karol_path, kinga_path


def generate_handoff_docs(
    names: Iterable[str] | None = None,
    data: dict[str, tuple[list[dict[str, object]], Metrics]] | None = None,
) -> tuple[Path, Path]:
    """Policz metryki (jeśli nie podano) i odśwież ``dla_karola.md`` / ``dla_kingi.md``."""
    if data is None:
        data = compute_all_metrics(names)
    return write_handoff_docs(data)


def main() -> None:
    karol, kinga = generate_handoff_docs()
    print(f"wrote {karol}")
    print(f"wrote {kinga}")


if __name__ == "__main__":
    main()
