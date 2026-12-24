---
name: chart-paper-explainer
description: "End-to-end workflow to audit and explain any scientific figure or financial/macro chart from an image or PDF paper: extract calibrated (x, y) data via keyless DeepChart API/MCP, verify axis calibration and units, compute exact deltas/spreads/crossovers/drawdowns in Python, fact-check prose claims, and generate a clean publication-grade re-plot."
license: MIT
compatibility: "Works with Claude Code, Cursor, Codex, and any agent with bash/Python or Hosted MCP (https://mcp.cvil.ai/mcp). Uses DeepChart keyless tier (20 charts/day, no API key required) or DEEPCHART_API_KEY (100 free charts/month, valid email required)."
metadata:
  internal: false
  organization: cvil.ai
  product: DeepChart
  version: "0.2.1"
---

# Chart & Paper Explainer — Extract, Audit, Compute & Re-Plot

Use this skill whenever a user shares a **scientific paper figure**, **macroeconomic chart**, **earnings slide**, or **PDF report** and asks you to:
- explain what the chart actually shows without 20 minutes of manual clicking,
- verify a headline claim or abstract number against the plotted curves,
- compute exact changes, spreads, peaks, crossovers, or drawdowns in Python/Pandas, or
- regenerate a clean, editable chart from the underlying CSV.

**Golden Rule:** Never estimate plotted numbers by eye. Extract calibrated numeric series with DeepChart first (`2.49 s`, `$0.003`/chart, keyless `20`/day), audit axis calibration, run deterministic Python math, and cite exact units.

---

## Step 1 — Extract Calibrated Series via DeepChart (Keyless)

Always request `include_audit: true` so you can verify axis calibration and extraction diagnostics.

- **If Hosted MCP (`ai.cvil/deepchart`, `https://mcp.cvil.ai/mcp`) is connected:**
  - Single image (`PNG`/`JPEG`/`WebP`): call `extract_chart` with `image_url` or `image_base64` and `include_audit: true`.
  - PDF paper/report: call `extract_charts_from_pdf` with `pdf_url` or `pdf_base64`, `pages: "<figure-pages>"`, and `include_audit: true`.
- **Via keyless REST API (`curl`, zero setup, 20 charts/day):**
  ```bash
  # Image -> full JSON (save to disk for deterministic analysis & re-plotting)
  curl -sS -X POST "https://api.cvil.ai/v1/extract?include_audit=true" \
    -F "file=@figure.png" > deepchart_output.json

  # Or PDF pages -> full JSON
  curl -sS -X POST "https://api.cvil.ai/v1/extract/pdf?pages=1-5&include_audit=true" \
    -F "file=@paper.pdf" > deepchart_pdf_output.json
  ```
- **If `DEEPCHART_API_KEY` is set in the environment**, pass `-H "Authorization: Bearer $DEEPCHART_API_KEY"`. If you hit HTTP `429`, register a free **`100` charts/month** key (valid email required, no credit card) via `POST https://api.cvil.ai/v1/auth/register` (`-d '{"email":"you@company.com","label":"paper-explainer","agent_name":"coding-agent"}'`), or upgrade with non-expiring `$10` (`3,333` charts) / `$50` (`16,666` charts) Prepaid Credit Packs via `POST https://api.cvil.ai/v1/billing/checkout` (`https://cvil.ai/auth.md`).

---

## Step 2 — Run the Audit Gate Before Trusting Any Number

Check the returned JSON before doing any downstream math:

1. **Confirm `status == "ok"`** (for PDFs, inspect each item in `charts[]`). If `no_chart_detected` or `extraction_error`, stop and report it cleanly (`billed_images == 0`).
2. **Inspect axes (`axes.x`, `axes.y`):**
   - Are `axes.x.calibrated` and `axes.y.calibrated` both `true`?
   - Note `axes.x.scale` and `axes.y.scale` (`linear`, `log`, `datetime`, `categorical`).
   - Record exact `axes.y.unit` and `axes.y.label` (never silently drop `%`, `°C`, `W/m^2`, `bps`, `$B`, or log-scale multipliers).
3. **Inspect audit diagnostics (`audit`):**
   - Check `audit.warnings` and surface any non-empty warnings transparently to the user.
4. **Scope check:** DeepChart is specialized for **2D line charts**. If the figure is a bar/pie/heatmap or has extreme high-frequency chirp oscillations, explicitly warn the user and do not extrapolate unreliable points.

---

## Step 3 — Verify, Compute Deltas & Spreads, and Re-Plot Cleanly

Use the bundled helper script `scripts/verify_and_replot.py` (or equivalent Python/Pandas code) so **zero arithmetic is done in your head**:

```bash
python3 scripts/verify_and_replot.py \
  --input deepchart_output.json \
  --csv-out verified_data.csv \
  --summary-out verified_summary.json \
  --plot-out replotted_figure.png
```

For multi-chart PDF responses, pass `--chart-index 0` (or iterate over all valid panels).

What the verification pass computes deterministically for every series:
- **Start / End values & total change** (absolute delta and percentage change where start != 0)
- **Global Minimum & Maximum** with exact `x` locations
- **Peak-to-trough drawdown / swing**
- **Inter-series spreads** (when 2+ series share an aligned X grid: max positive spread, max negative spread, mean spread, and endpoint divergence)
- **Clean verification re-plot** (respecting linear vs log Y-axis, axis labels, units, and subtle annotation of endpoints)

---

## Step 4 — Fact-Check Prose Claims Against Extracted Data

If the user provided a paper abstract, caption, post, or analyst summary alongside the chart:

1. Map each quantitative claim (e.g., crossover year, divergence in `°C`, breakout day, peak-to-trough drawdown, or inter-series spread) to the exact digitized coordinates from `verified_summary.json` / `verified_data.csv`.
2. Label each claim explicitly as **Confirmed**, **Partially Accurate (show exact delta)**, or **Contradicted by Plotted Data (show exact extracted values)**.
3. Note inherent digitization tolerance (`0.684%` mean penalized NMAE on OpenChartBench-190 across calibrated line plots). Avoid overclaiming 5 decimal places from a raster screenshot.

---

## Step 5 — Deliver the Final Explainer Package

Present a crisp, high-signal report containing:

1. **3-Bullet Executive Takeaway:** What the curves actually show, the biggest verified delta/spread/crossover, and any discrepancy vs the surrounding prose.
2. **Audit Metadata Strip:** `status`, `series_count`, `axes.x.calibrated`, `axes.y.calibrated`, `axes.y.scale` & `axes.y.unit`, and any warnings.
3. **Key Numbers Table:** Clean Markdown table of verified start, peak, trough, end, total delta, drawdown, and inter-series spreads (with units in headers).
4. **Artifacts Saved:** Paths to `verified_data.csv`, `verified_summary.json`, and `replotted_figure.png` so the user can drop the data straight into Pandas, Excel, or slides.
