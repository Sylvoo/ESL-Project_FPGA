"""Bezposredni test: wyjscie sprzetu (symulacja Icarus Verilog) kontra model, HEX i CSV.

Dla kazdej funkcji i wszystkich 256 kodow q = -128..127 sprawdza:

    wynik sprzetu == *_int8(q) == HEX[q + 128] == CSV.output_int8

Wymaga `iverilog` i `vvp` w PATH. Uruchamiac z korzenia repozytorium:
    python -m pytest tests/test_hardware_vs_model.py -v
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_reference_consistency import INT8_FUNCS, load_csv, load_hex  # noqa: E402

HDL_FILES = [
    ROOT / "hardware" / "relu_int8.v",
    ROOT / "hardware" / "sigmoid_lut.v",
    ROOT / "hardware" / "tanh_lut.v",
    ROOT / "hardware" / "activation_unit.v",
]
TB_FILE = ROOT / "tests" / "tb_dump_outputs.v"
FUNC_SEL = {"relu": 0, "sigmoid": 1, "tanh": 2}
UNUSED_SEL = 3
CODES = range(-128, 128)

pytestmark = pytest.mark.skipif(
    shutil.which("iverilog") is None or shutil.which("vvp") is None,
    reason="brak iverilog/vvp w PATH",
)


@pytest.fixture(scope="module")
def hw_outputs(tmp_path_factory: pytest.TempPathFactory) -> dict[tuple[int, int], int | None]:
    """Uruchamia symulacje raz i zwraca slownik {(func_sel, q_in): q_out}."""
    workdir = tmp_path_factory.mktemp("hwsim")
    vvp_file = workdir / "sim_dump.vvp"
    out_file = workdir / "sim_outputs.txt"

    compile_cmd = [
        "iverilog", "-Wall", "-g2005", "-o", str(vvp_file),
        *[str(p) for p in HDL_FILES], str(TB_FILE),
    ]
    comp = subprocess.run(compile_cmd, cwd=ROOT, capture_output=True, text=True)
    assert comp.returncode == 0, f"kompilacja nieudana:\n{comp.stdout}\n{comp.stderr}"

    # cwd = korzen repo, bo domyslne sciezki $readmemh sa wzgledne
    run = subprocess.run(
        ["vvp", str(vvp_file), f"+out={out_file.as_posix()}"],
        cwd=ROOT, capture_output=True, text=True,
    )
    assert run.returncode == 0, f"symulacja nieudana:\n{run.stdout}\n{run.stderr}"
    assert "unable to open" not in (run.stdout + run.stderr).lower(), (
        f"nie znaleziono pliku HEX ($readmemh):\n{run.stdout}\n{run.stderr}"
    )

    # Wyjscie moze byc nieokreslone (x/z), np. gdy ROM sie nie wczytal: wtedy None
    results: dict[tuple[int, int], int | None] = {}
    for line in out_file.read_text().splitlines():
        f_tok, q_tok, out_tok = line.split()
        out = int(out_tok) if out_tok.lstrip("-").isdigit() else None
        results[(int(f_tok), int(q_tok))] = out
    assert len(results) == 4 * 256, f"oczekiwano 1024 wpisow, jest {len(results)}"
    return results


@pytest.mark.parametrize("name", INT8_FUNCS)
def test_hardware_matches_model_hex_csv(
    name: str, hw_outputs: dict[tuple[int, int], int | None]
) -> None:
    fn = INT8_FUNCS[name]
    hex_vals = load_hex(name)
    rows = load_csv(name)
    sel = FUNC_SEL[name]
    errors: list[str] = []
    for q in CODES:
        got = hw_outputs[(sel, q)]
        got_txt = "x/z (nieokreslone)" if got is None else str(got)
        refs = {
            "model *_int8": int(fn(q)),
            "HEX": hex_vals[q + 128],
            "CSV output_int8": int(rows[q + 128]["output_int8"]),
        }
        for source, expected in refs.items():
            if got != expected:
                errors.append(
                    f"{name} q={q} (adres {q + 128}): sprzet daje {got_txt}, "
                    f"{source} oczekuje {expected}"
                )
    assert not errors, f"{len(errors)} rozbieznosci:\n" + "\n".join(errors[:20])


def test_unused_func_sel_outputs_zero(hw_outputs: dict[tuple[int, int], int | None]) -> None:
    """func_sel = 2'b11 jest stanem nieuzywanym; wedlug dokumentacji Karola wyjscie to 0."""
    bad = [(q, hw_outputs[(UNUSED_SEL, q)]) for q in CODES if hw_outputs[(UNUSED_SEL, q)] != 0]
    assert not bad, f"func_sel=3: niezerowe wyjscia (q, q_out): {bad[:10]}"