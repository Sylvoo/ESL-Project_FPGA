"""Testy metryk, wykresów i raportu rozmiaru tablic."""

from __future__ import annotations

import numpy as np
import pytest

from model.analysis import (
    FUNCTION_NAMES,
    LUT_BITS,
    LUT_BYTES,
    LUT_ENTRIES,
    Metrics,
    compute_all_metrics,
    compute_metrics,
    generate_analysis,
    metrics_from_rows,
)
from model.config import (
    METRICS_COMPARISON_PLOT_PATH,
    METRICS_REPORT_PATH,
    PLOT_PATHS,
)
from model.lut_generator import build_csv_rows


class TestComputeMetrics:
    def test_known_absolute_errors(self) -> None:
        # błędy: 0, 2, 4 → MAE=2, Max=4, RMSE=sqrt((0+4+16)/3)=sqrt(20/3)
        err = np.array([0.0, 2.0, 4.0])
        m = compute_metrics(err)
        assert m.mae == pytest.approx(2.0)
        assert m.max_error == pytest.approx(4.0)
        assert m.rmse == pytest.approx(np.sqrt(20.0 / 3.0))

    def test_empty_raises(self) -> None:
        with pytest.raises(ValueError):
            compute_metrics(np.array([]))


class TestMetricsFromCsvRows:
    def test_uses_all_256_absolute_errors(self) -> None:
        rows = build_csv_rows("sigmoid")
        assert len(rows) == 256
        m = metrics_from_rows(rows)
        abs_err = np.array([float(r["absolute_error"]) for r in rows])
        expected = compute_metrics(abs_err)
        assert m == expected
        assert isinstance(m, Metrics)

    def test_relu_near_zero_error(self) -> None:
        """Przy tej skali ReLU int8 ≈ float po dekwantyzacji — MAE bliskie 0."""
        rows = build_csv_rows("relu")
        m = metrics_from_rows(rows)
        assert m.mae == pytest.approx(0.0)
        assert m.max_error == pytest.approx(0.0)
        assert m.rmse == pytest.approx(0.0)


class TestGenerateAnalysis:
    def test_writes_plots_and_report(self) -> None:
        metrics = generate_analysis()
        assert set(metrics) == set(FUNCTION_NAMES)
        for name in FUNCTION_NAMES:
            assert PLOT_PATHS[name].is_file()
            assert metrics[name].mae >= 0.0
            assert metrics[name].max_error >= metrics[name].mae
        assert METRICS_COMPARISON_PLOT_PATH.is_file()
        assert METRICS_REPORT_PATH.is_file()

        text = METRICS_REPORT_PATH.read_text(encoding="utf-8")
        assert "MAE" in text
        assert "Max Error" in text
        assert "RMSE" in text
        assert str(LUT_ENTRIES) in text
        assert str(LUT_BYTES) in text
        assert str(LUT_BITS) in text
        assert "Vivado" in text
        for name in FUNCTION_NAMES:
            assert name in text

    def test_compute_all_metrics_keys(self) -> None:
        data = compute_all_metrics()
        assert set(data) == set(FUNCTION_NAMES)
        for name, (rows, m) in data.items():
            assert len(rows) == 256
            assert m.rmse >= 0.0
