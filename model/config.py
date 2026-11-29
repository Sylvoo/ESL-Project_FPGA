"""Parametry kwantyzacji oraz ścieżki eksportu — jedno miejsce konfiguracji."""

from __future__ import annotations

from pathlib import Path

# Zakres kodów int8 (U2)
INT8_MIN = -128
INT8_MAX = 127
LUT_SIZE = 256  # kody -128 … 127

# Wejście wspólne: skala 1/16, zero point 0 → zakres rzeczywisty -8 … 7,9375
INPUT_SCALE = 1 / 16
INPUT_ZERO_POINT = 0

# Wyjścia
RELU_OUTPUT_SCALE = 1 / 16
RELU_OUTPUT_ZERO_POINT = 0

SIGMOID_OUTPUT_SCALE = 1 / 256
SIGMOID_OUTPUT_ZERO_POINT = -128  # LiteRT LOGISTIC; kod 127 → 255/256 (jedynka się nie mieści)

TANH_OUTPUT_SCALE = 1 / 128
TANH_OUTPUT_ZERO_POINT = 0  # kod 127 → 127/128; -1 mieści się jako -128

# Ścieżki względem korzenia repozytorium
PROJECT_ROOT = Path(__file__).resolve().parent.parent
RESULTS_DIR = PROJECT_ROOT / "results"
LUT_DIR = RESULTS_DIR / "lut"
PLOTS_DIR = RESULTS_DIR / "plots"
REPORTS_DIR = RESULTS_DIR / "reports"
DOCS_DIR = PROJECT_ROOT / "docs"

HEX_PATHS = {
    "relu": LUT_DIR / "relu_lut.hex",
    "sigmoid": LUT_DIR / "sigmoid_lut.hex",
    "tanh": LUT_DIR / "tanh_lut.hex",
}

CSV_PATHS = {
    "relu": LUT_DIR / "relu_lut.csv",
    "sigmoid": LUT_DIR / "sigmoid_lut.csv",
    "tanh": LUT_DIR / "tanh_lut.csv",
}

METRICS_REPORT_PATH = REPORTS_DIR / "metryki.md"

PLOT_PATHS = {
    "relu": PLOTS_DIR / "relu_comparison.png",
    "sigmoid": PLOTS_DIR / "sigmoid_comparison.png",
    "tanh": PLOTS_DIR / "tanh_comparison.png",
}
METRICS_COMPARISON_PLOT_PATH = PLOTS_DIR / "metrics_comparison.png"

DOCS_KAROL_PATH = DOCS_DIR / "dla_karola.md"
DOCS_KINGA_PATH = DOCS_DIR / "dla_kingi.md"

# Parametry wyjścia pogrupowane po funkcji (wygodne dla generatora / analizy)
OUTPUT_PARAMS = {
    "relu": (RELU_OUTPUT_SCALE, RELU_OUTPUT_ZERO_POINT),
    "sigmoid": (SIGMOID_OUTPUT_SCALE, SIGMOID_OUTPUT_ZERO_POINT),
    "tanh": (TANH_OUTPUT_SCALE, TANH_OUTPUT_ZERO_POINT),
}
