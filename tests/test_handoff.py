"""Testy notatek docs/dla_karola.md i docs/dla_kingi.md."""

from __future__ import annotations

import re

from model.analysis import SAMPLE_CODES, compute_all_metrics
from model.config import (
    DOCS_KAROL_PATH,
    DOCS_KINGA_PATH,
    INPUT_SCALE,
    INPUT_ZERO_POINT,
    OUTPUT_PARAMS,
    RELU_OUTPUT_SCALE,
    RELU_OUTPUT_ZERO_POINT,
    SIGMOID_OUTPUT_SCALE,
    SIGMOID_OUTPUT_ZERO_POINT,
    TANH_OUTPUT_SCALE,
    TANH_OUTPUT_ZERO_POINT,
)
from model.handoff import generate_handoff_docs, scale_label
from model.lut_generator import generate_lut_codes, int8_to_hex_byte


def _assert_scale_and_pair_in_doc(
    text: str,
    name: str,
    *,
    with_hex: bool,
) -> None:
    """Skala z config oraz przynajmniej jedna para q → q_out z LUT są w tekście."""
    out_scale, out_zp = OUTPUT_PARAMS[name]
    assert scale_label(out_scale) in text
    assert str(out_zp) in text

    codes = generate_lut_codes(name)
    # q = 0 → adres 128; para musi być zgodna z LUT
    q = 0
    q_out = int(codes[q + 128])
    if with_hex:
        # Karol: | q | hex_in | q_out | hex_out |
        pattern = (
            rf"\|\s*{q}\s*\|\s*{int8_to_hex_byte(q)}\s*\|\s*{q_out}\s*\|\s*"
            rf"{int8_to_hex_byte(q_out)}\s*\|"
        )
    else:
        # Kinga: | q | x | y | q_out | y_deq | |e| |
        pattern = rf"\|\s*{q}\s*\|[^|\n]+\|[^|\n]+\|\s*{q_out}\s*\|"
    assert re.search(pattern, text), (
        f"{name}: expected I/O pair q={q} → q_out={q_out} in document"
    )


class TestScaleLabel:
    def test_known_fractions(self) -> None:
        assert scale_label(1 / 16) == "1/16"
        assert scale_label(1 / 128) == "1/128"
        assert scale_label(1 / 256) == "1/256"
        assert scale_label(INPUT_SCALE) == "1/16"
        assert scale_label(RELU_OUTPUT_SCALE) == "1/16"
        assert scale_label(SIGMOID_OUTPUT_SCALE) == "1/256"
        assert scale_label(TANH_OUTPUT_SCALE) == "1/128"


class TestGenerateHandoffDocs:
    def test_files_exist_and_match_config_and_lut(self) -> None:
        karol_path, kinga_path = generate_handoff_docs()
        assert karol_path == DOCS_KAROL_PATH
        assert kinga_path == DOCS_KINGA_PATH
        assert DOCS_KAROL_PATH.is_file()
        assert DOCS_KINGA_PATH.is_file()

        karol = DOCS_KAROL_PATH.read_text(encoding="utf-8")
        kinga = DOCS_KINGA_PATH.read_text(encoding="utf-8")

        # wejście wspólne
        for text in (karol, kinga):
            assert scale_label(INPUT_SCALE) in text
            assert str(INPUT_ZERO_POINT) in text
            assert scale_label(RELU_OUTPUT_SCALE) in text
            assert str(RELU_OUTPUT_ZERO_POINT) in text
            assert scale_label(SIGMOID_OUTPUT_SCALE) in text
            assert str(SIGMOID_OUTPUT_ZERO_POINT) in text
            assert scale_label(TANH_OUTPUT_SCALE) in text
            assert str(TANH_OUTPUT_ZERO_POINT) in text

        for name in ("relu", "sigmoid", "tanh"):
            _assert_scale_and_pair_in_doc(karol, name, with_hex=True)
            _assert_scale_and_pair_in_doc(kinga, name, with_hex=False)

        # przykładowe kody z planu obecne w notatce Karola
        for q in SAMPLE_CODES:
            assert f"| {q} |" in karol

    def test_kinga_contains_live_metrics(self) -> None:
        data = compute_all_metrics()
        generate_handoff_docs(data=data)
        kinga = DOCS_KINGA_PATH.read_text(encoding="utf-8")
        for name, (_, m) in data.items():
            # wartości metryk z tego samego przebiegu
            assert f"{m.mae:.8g}" in kinga or str(m.mae) in kinga
            assert name in kinga

    def test_karol_mentions_hex_paths_and_combinational_relu(self) -> None:
        generate_handoff_docs()
        karol = DOCS_KAROL_PATH.read_text(encoding="utf-8")
        assert "relu_lut.hex" in karol
        assert "sigmoid_lut.hex" in karol
        assert "tanh_lut.hex" in karol
        assert "$readmemh" in karol
        assert "max(q, 0)" in karol
        assert "CSV" in karol  # CSV nie jest wejściem sprzętu — wzmianka
