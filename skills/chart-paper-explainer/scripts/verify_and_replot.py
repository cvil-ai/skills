#!/usr/bin/env python3
"""Deterministic verification, delta/spread computation, and clean re-plot helper.

Consumes a JSON response produced by DeepChart (`POST https://api.cvil.ai/v1/extract`
or `POST https://api.cvil.ai/v1/extract/pdf` with `include_audit=true`), verifies
axis calibration and audit warnings, exports clean CSV + summary JSON, and
optionally renders a clean publication-style verification plot (requires matplotlib).
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from pathlib import Path
from typing import Any


def _select_chart_payload(raw: dict[str, Any], chart_index: int) -> dict[str, Any]:
    """Handle both single-image ExtractResponse and multi-chart ExtractPdfResponse."""
    if "charts" in raw and isinstance(raw["charts"], list):
        valid = [c for c in raw["charts"] if c.get("status") == "ok"]
        if not valid:
            raise ValueError(f"PDF response contains no valid charts (status={raw.get('status')}).")
        if chart_index < 0 or chart_index >= len(valid):
            raise IndexError(f"--chart-index {chart_index} out of range (found {len(valid)} valid charts).")
        return valid[chart_index]
    if raw.get("status") != "ok":
        err = (raw.get("error") or {}).get("message") or raw.get("status")
        raise ValueError(f"Extraction did not succeed (status={raw.get('status')}): {err}")
    return raw


def _try_float(val: Any) -> float | None:
    if isinstance(val, (int, float)) and not isinstance(val, bool) and math.isfinite(val):
        return float(val)
    if isinstance(val, str):
        try:
            f = float(val.strip())
            return f if math.isfinite(f) else None
        except ValueError:
            return None
    return None


def _summarize_series(series: dict[str, Any]) -> dict[str, Any]:
    pts = [p for p in series.get("points", []) if _try_float(p.get("y")) is not None]
    if not pts:
        return {
            "name": series.get("name", "unnamed"),
            "point_count": 0,
        }

    ys = [float(p["y"]) for p in pts]
    xs = [p["x"] for p in pts]
    start_y, end_y = ys[0], ys[-1]
    min_idx = min(range(len(ys)), key=lambda i: ys[i])
    max_idx = max(range(len(ys)), key=lambda i: ys[i])
    abs_delta = end_y - start_y
    pct_delta = ((abs_delta / abs(start_y)) * 100.0) if abs(start_y) > 1e-12 else None

    # Peak-to-trough drawdown (max drop after running peak)
    running_peak = ys[0]
    max_drawdown = 0.0
    for y in ys:
        if y > running_peak:
            running_peak = y
        drop = y - running_peak
        if drop < max_drawdown:
            max_drawdown = drop

    return {
        "name": series.get("name", "unnamed"),
        "point_count": len(pts),
        "start": {"x": xs[0], "y": round(start_y, 6)},
        "end": {"x": xs[-1], "y": round(end_y, 6)},
        "min": {"x": xs[min_idx], "y": round(ys[min_idx], 6)},
        "max": {"x": xs[max_idx], "y": round(ys[max_idx], 6)},
        "delta_abs": round(abs_delta, 6),
        "delta_pct": round(pct_delta, 3) if pct_delta is not None else None,
        "peak_to_trough_change": round(max_drawdown, 6),
    }


def _compute_pairwise_spreads(table: dict[str, Any] | None) -> list[dict[str, Any]]:
    if not table:
        return []
    cols = table.get("columns") or []
    rows = table.get("rows") or []
    if len(cols) < 3 or not rows:
        return []

    spreads: list[dict[str, Any]] = []
    n_series_cols = len(cols) - 1
    for i in range(1, min(n_series_cols + 1, 6)):
        for j in range(i + 1, min(n_series_cols + 1, 6)):
            diffs: list[tuple[Any, float]] = []
            for row in rows:
                if len(row) <= j:
                    continue
                a = _try_float(row[i])
                b = _try_float(row[j])
                if a is not None and b is not None:
                    diffs.append((row[0], a - b))
            if not diffs:
                continue
            vals = [d[1] for d in diffs]
            max_pos = max(diffs, key=lambda t: t[1])
            min_neg = min(diffs, key=lambda t: t[1])
            spreads.append(
                {
                    "pair": f"{cols[i]} minus {cols[j]}",
                    "overlap_points": len(diffs),
                    "start_spread": {"x": diffs[0][0], "diff": round(diffs[0][1], 6)},
                    "end_spread": {"x": diffs[-1][0], "diff": round(diffs[-1][1], 6)},
                    "mean_spread": round(sum(vals) / len(vals), 6),
                    "max_spread": {"x": max_pos[0], "diff": round(max_pos[1], 6)},
                    "min_spread": {"x": min_neg[0], "diff": round(min_neg[1], 6)},
                }
            )
    return spreads


def _write_csv(chart: dict[str, Any], out_path: Path) -> None:
    if chart.get("csv"):
        out_path.write_text(str(chart["csv"]), encoding="utf-8")
        return
    table = chart.get("table")
    if not table:
        raise ValueError("No 'csv' or 'table' field present in DeepChart output.")
    with out_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(table.get("columns", []))
        for row in table.get("rows", []):
            writer.writerow(row)


def _render_replot(chart: dict[str, Any], out_path: Path) -> bool:
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("Note: matplotlib not installed; skipping PNG re-plot.", file=sys.stderr)
        return False

    series_list = chart.get("series") or []
    if not series_list:
        return False

    axes_meta = chart.get("axes") or {}
    x_meta = axes_meta.get("x") or {}
    y_meta = axes_meta.get("y") or {}

    fig, ax = plt.subplots(figsize=(9, 5.2), dpi=160)
    palette = ["#0F4C81", "#D94E3B", "#1E8E6E", "#E09F3E", "#6C5CE7", "#2D3436"]

    for idx, s in enumerate(series_list):
        pts = [p for p in s.get("points", []) if _try_float(p.get("y")) is not None]
        if not pts:
            continue
        raw_xs = [p["x"] for p in pts]
        num_xs = [_try_float(v) for v in raw_xs]
        ys = [float(p["y"]) for p in pts]
        xs_plot: list[Any] = [v for v in num_xs] if all(v is not None for v in num_xs) else list(range(len(raw_xs)))
        color = palette[idx % len(palette)]
        label = str(s.get("name") or f"Series {idx + 1}")
        ax.plot(xs_plot, ys, label=label, color=color, linewidth=2.1)
        ax.scatter([xs_plot[0], xs_plot[-1]], [ys[0], ys[-1]], color=color, s=28, zorder=4)
        if not all(v is not None for v in num_xs) and idx == 0:
            step = max(1, len(raw_xs) // 8)
            ticks = list(range(0, len(raw_xs), step))
            ax.set_xticks(ticks)
            ax.set_xticklabels([str(raw_xs[t]) for t in ticks], rotation=25, ha="right", fontsize=8)

    if str(x_meta.get("scale", "")).lower() == "log":
        ax.set_xscale("log")
    if str(y_meta.get("scale", "")).lower() == "log":
        ax.set_yscale("log")

    title = chart.get("panel_title") or chart.get("figure_title") or chart.get("title") or "Verified Chart Re-Plot"
    x_label = x_meta.get("label") or "X"
    y_label = y_meta.get("label") or "Value"
    y_unit = y_meta.get("unit") or chart.get("y_unit")
    if y_unit and y_unit not in y_label:
        y_label = f"{y_label} ({y_unit})"

    ax.set_title(title, fontsize=12, fontweight="bold", pad=12)
    ax.set_xlabel(x_label, fontsize=10)
    ax.set_ylabel(y_label, fontsize=10)
    ax.grid(True, linestyle="--", alpha=0.35)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.legend(frameon=False, fontsize=9)

    footer = "Digitized & verified via DeepChart (cvil.ai)"
    fig.text(0.99, 0.01, footer, ha="right", va="bottom", fontsize=7.5, color="#555555")

    fig.tight_layout(rect=[0, 0.03, 1, 1])
    fig.savefig(out_path)
    plt.close(fig)
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify DeepChart extraction output, compute deltas/spreads, and re-plot.")
    parser.add_argument("--input", required=True, help="Path to DeepChart JSON response file.")
    parser.add_argument("--chart-index", type=int, default=0, help="0-based index of valid chart when input is a PDF response.")
    parser.add_argument("--csv-out", help="Optional path to write clean RFC-4180 CSV.")
    parser.add_argument("--summary-out", help="Optional path to write verified summary JSON.")
    parser.add_argument("--plot-out", help="Optional path to render clean verification PNG re-plot.")
    args = parser.parse_args()

    raw = json.loads(Path(args.input).read_text(encoding="utf-8"))
    chart = _select_chart_payload(raw, args.chart_index)

    axes = chart.get("axes") or {}
    audit = chart.get("audit") or {}
    summary: dict[str, Any] = {
        "title": chart.get("panel_title") or chart.get("figure_title") or chart.get("title"),
        "chart_type": chart.get("chart_type", "2d_line_plot"),
        "audit_gate": {
            "x_calibrated": bool((axes.get("x") or {}).get("calibrated", False)),
            "y_calibrated": bool((axes.get("y") or {}).get("calibrated", False)),
            "x_scale": (axes.get("x") or {}).get("scale", "unknown"),
            "y_scale": (axes.get("y") or {}).get("scale", "unknown"),
            "y_unit": (axes.get("y") or {}).get("unit") or chart.get("y_unit"),
            "warnings": audit.get("warnings") or [],
        },
        "series_summary": [_summarize_series(s) for s in (chart.get("series") or [])],
        "pairwise_spreads": _compute_pairwise_spreads(chart.get("table")),
    }

    if args.csv_out:
        _write_csv(chart, Path(args.csv_out))
    if args.summary_out:
        Path(args.summary_out).write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    if args.plot_out:
        _render_replot(chart, Path(args.plot_out))

    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
