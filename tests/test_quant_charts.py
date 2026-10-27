"""Chart positions preserve distinct periods/bases and signed, separated units."""
import copy
from decimal import Decimal

from src.analysis_artifacts import chart_data, render_chart


def row(sid="C1", **changes):
    result = {"source_id": sid, "company": "AMD", "fiscal_year": 2025, "period": "Q2", "basis": "quarter", "accounting_basis": "US GAAP consolidated", "metric": "operating_cash_flow", "unit": "USD", "value": "2011000000", **changes}
    result.setdefault("label", f"{result['company']} FY{result['fiscal_year']} {result['period']} operating cash flow")
    return result


def test_quarter_ytd_and_duplicate_labels_have_distinct_numeric_positions(monkeypatch):
    from matplotlib.axes import Axes
    rows = [row(), row("C2", basis="ytd", value="2950000000"), row("C3")]
    original_rows = copy.deepcopy(rows)
    series = chart_data(rows)
    calls = []
    original = Axes.barh
    def capture(axis, y, width, *args, **kwargs):
        calls.append((y, width))
        return original(axis, y, width, *args, **kwargs)
    monkeypatch.setattr(Axes, "barh", capture)
    assert render_chart(series).startswith(b"\x89PNG")
    assert calls == [([0, 1, 2], [2.011, 2.95, 2.011])]
    labels = [r["label"] for r in series[0]["rows"]]
    assert "quarter only" in labels[0] and "YTD" in labels[1]
    assert all("AMD FY2025 Q2" in label and "US GAAP consolidated" in label for label in labels)
    assert rows == original_rows


def test_two_year_negative_values_and_incompatible_units_stay_separate():
    rows = [row(value="-2011000000", fiscal_year=2024), row("C2", fiscal_year=2025), row("C3", unit="percent", metric="operating_margin", value="-12.5"), row("C4", unit="percentage_points", metric="operating_margin", value="2.1")]
    series = chart_data(rows)
    assert [g["axis_label"] for g in series] == ["USD billions", "%", "percentage points"]
    assert Decimal(series[0]["rows"][0]["value"]) == Decimal("-2.011")
    assert "FY2024" in series[0]["rows"][0]["label"] and "FY2025" in series[0]["rows"][1]["label"]
    assert render_chart(series).startswith(b"\x89PNG")
