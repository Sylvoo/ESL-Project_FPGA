"""Bezposredni test: wyjscie sprzetu (symulacja Icarus Verilog) kontra model, HEX i CSV.

Wariant 0: dla kazdej funkcji i wszystkich 256 kodow q = -128..127
    wynik sprzetu == *_int8(q) == HEX[q + 128] == CSV.output_int8

Warianty 1 i 2 (aproksymacje): wynik sprzetu porownywany z *_int8(q) z tolerancja
(blad maksymalny i sredni w LSB wyjscia int8). ReLU i func_sel = 2'b11 musza byc
dokladne w kazdym wariancie.

Wymaga `iverilog` i `vvp` w PATH. Uruchamiac z korzenia repozytorium:
    python -m pytest tests/test_hardware_vs_model.py -v
Wariant, ktorego plikow HDL nie ma w repozytorium, jest pomijany.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_reference_consistency import INT8_FUNCS, load_csv, load_hex  # noqa: E402

HW = ROOT / "hardware"
TB_FILE = ROOT / "tests" / "tb_dump_outputs.v"
FUNC_SEL = {"relu": 0, "sigmoid": 1, "tanh": 2}
UNUSED_SEL = 3
CODES = range(-128, 128)


@dataclass(frozen=True)
class Variant:
    name: str
    top: str
    files: tuple[Path, ...]
    # (maksymalny dopuszczalny blad w LSB, maksymalne dopuszczalne MAE w LSB)
    limits: dict[str, tuple[int, float]] = field(default_factory=dict)


# Limity bledu dla V1 i V2 to zmierzone wartosci (zgodne z raportem Karola:
# V1 sigmoid max 1 / MAE 0.113, tanh max 1 / MAE 0.309; V2 sigmoid max 1 / MAE 0.305,
# tanh max 3 / MAE 0.414) zaokraglone w gore do dwoch cyfr po przecinku.
# Zmiana projektu wariantu wymaga swiadomej zmiany limitow.
VARIANTS = (
    Variant(
        "v0", "activation_unit",
        (HW / "relu_int8.v", HW / "sigmoid_lut.v", HW / "tanh_lut.v", HW / "activation_unit.v"),
        {"sigmoid": (0, 0.0), "tanh": (0, 0.0)},
    ),
    Variant(
        "v1", "activation_unit_v1",
        (HW / "relu_int8.v", HW / "activation_unit_v1.v"),
        {"sigmoid": (1, 0.12), "tanh": (1, 0.31)},
    ),
    Variant(
        "v2", "activation_unit_v2",
        (HW / "relu_int8.v", HW / "activation_unit_v2.v"),
        {"sigmoid": (1, 0.31), "tanh": (3, 0.42)},
    ),
)

pytestmark = pytest.mark.skipif(
    shutil.which("iverilog") is None or shutil.which("vvp") is None,
    reason="brak iverilog/vvp w PATH",
)


@pytest.fixture(scope="module", params=VARIANTS, ids=[v.name for v in VARIANTS])
def sim(request: pytest.FixtureRequest, tmp_path_factory: pytest.TempPathFactory):
    """Uruchamia symulacje wariantu raz; zwraca (wariant, {(func_sel, q_in): q_out | None})."""
    variant: Variant = request.param
    missing = [str(p.relative_to(ROOT)) for p in variant.files if not p.exists()]
    if missing:
        pytest.skip(f"brak plikow wariantu {variant.name}: {missing}")

    workdir = tmp_path_factory.mktemp(f"hwsim_{variant.name}")
    vvp_file = workdir / "sim_dump.vvp"
    out_file = workdir / "sim_outputs.txt"

    compile_cmd = [
        "iverilog", "-Wall", "-g2005", f"-DDUT={variant.top}", "-o", str(vvp_file),
        *[str(p) for p in variant.files], str(TB_FILE),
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
    return variant, results


def _txt(v: int | None) -> str:
    return "x/z (nieokreslone)" if v is None else str(v)


def test_relu_exact(sim) -> None:
    """ReLU jest dokladny w kazdym wariancie."""
    variant, hw = sim
    fn = INT8_FUNCS["relu"]
    errors = [
        f"{variant.name} relu q={q}: sprzet {_txt(hw[(0, q)])}, model {int(fn(q))}"
        for q in CODES if hw[(0, q)] != int(fn(q))
    ]
    assert not errors, "\n".join(errors[:20])


def test_unused_func_sel_outputs_zero(sim) -> None:
    """func_sel = 2'b11 jest stanem nieuzywanym; wyjscie ma byc 0 w kazdym wariancie."""
    variant, hw = sim
    bad = [(q, hw[(UNUSED_SEL, q)]) for q in CODES if hw[(UNUSED_SEL, q)] != 0]
    assert not bad, f"{variant.name} func_sel=3: niezerowe wyjscia (q, q_out): {bad[:10]}"


@pytest.mark.parametrize("name", ("sigmoid", "tanh"))
def test_error_vs_int8_model_within_limits(name: str, sim) -> None:
    """Blad sprzetu wzgledem *_int8 miesci sie w limitach wariantu (V0: dokladnie 0)."""
    variant, hw = sim
    fn = INT8_FUNCS[name]
    sel = FUNC_SEL[name]
    max_limit, mae_limit = variant.limits[name]

    errs: list[int] = []
    problems: list[str] = []
    for q in CODES:
        got = hw[(sel, q)]
        expected = int(fn(q))
        if got is None:
            problems.append(f"{variant.name} {name} q={q}: sprzet daje x/z, model {expected}")
            continue
        err = abs(got - expected)
        errs.append(err)
        if err > max_limit:
            problems.append(
                f"{variant.name} {name} q={q} (adres {q + 128}): sprzet {got}, "
                f"model {expected}, blad {err} LSB > limit {max_limit}"
            )
    assert not problems, f"{len(problems)} naruszen:\n" + "\n".join(problems[:20])

    mae = sum(errs) / len(errs)
    print(f"[{variant.name} {name}] max={max(errs)} LSB, MAE={mae:.6f} LSB")
    assert mae <= mae_limit, (
        f"{variant.name} {name}: MAE {mae:.6f} LSB > limit {mae_limit}"
    )


@pytest.mark.parametrize("name", INT8_FUNCS)
def test_v0_matches_hex_and_csv_exactly(name: str, sim) -> None:
    """Tylko wariant 0: rownosc bitowa z HEX i CSV (wariant 0 to pelne tablice)."""
    variant, hw = sim
    if variant.name != "v0":
        pytest.skip("rownosc bitowa dotyczy tylko wariantu 0")
    hex_vals = load_hex(name)
    rows = load_csv(name)
    sel = FUNC_SEL[name]
    errors: list[str] = []
    for q in CODES:
        got = hw[(sel, q)]
        for source, expected in (
            ("HEX", hex_vals[q + 128]),
            ("CSV output_int8", int(rows[q + 128]["output_int8"])),
        ):
            if got != expected:
                errors.append(
                    f"{name} q={q} (adres {q + 128}): sprzet {_txt(got)}, "
                    f"{source} oczekuje {expected}"
                )
    assert not errors, f"{len(errors)} rozbieznosci:\n" + "\n".join(errors[:20])