---
name: deepchart-pdf-tables
description: Detect and extract calibrated numeric tables, CSV, Markdown, and optional HTML tables from all 2D line charts across PDF reports using DeepChart's ParseBench 2 #2 pipeline (88.23 global, 92.09 single-line, $0.003 per extracted chart, $0 on chartless pages, keyless up to 5 pages). Use when extracting chart data from earnings reports, research papers, or institutional PDFs.
license: MIT
compatibility: Works via Hosted MCP (https://mcp.cvil.ai/mcp, tool extract_charts_from_pdf), REST API (POST https://api.cvil.ai/v1/extract/pdf and POST https://api.cvil.ai/v1/tools/pdf-chart-extractor), Python SDK (pip install deepchart), TypeScript SDK (npm install deepchart), LangChain (DeepChartLoader / DeepChartPdfTool), and LlamaIndex (DeepChartReader).
metadata:
  internal: false
  organization: cvil.ai
  product: DeepChart
  version: "0.2.0"
---

# DeepChart PDF Tables — Multi-Panel Chart Extraction from PDFs

Use this skill whenever a user hands you a PDF (research paper, quarterly earnings update, macro chartbook, regulatory filing, or annual report) and asks for the underlying numbers, CSVs, or Markdown tables from the **line charts** inside it.

DeepChart ranks **#2 overall on ParseBench 2 (`pure_line_121`)** (`88.23` global, `92.09` single-line, `10.34 s` median latency/page) — and bills **strictly per successfully extracted chart (`$0.003`/chart, `$0` on text-only or chartless pages)**.

## 1. Choose the Fastest Execution Path

### Option A — Hosted MCP Server (`extract_charts_from_pdf`)

Call `extract_charts_from_pdf` with:
- `pdf_url` (public HTTPS URL) **or** `pdf_base64` (base64 PDF bytes)
- `pages` (optional 1-indexed selector, e.g. `"1-3"`, `"2,5-7"`; defaults to first `5` pages keyless or `10` pages authenticated)
- `include_audit: true` (recommended for calibration verification)
- `include_html: true` (optional: adds ParseBench-2 discrete `html_table` per chart)

### Option B — Keyless REST API (`curl`)

1. **Upload a local PDF file (select specific pages to keep runs fast):**
   ```bash
   curl -sS -X POST "https://api.cvil.ai/v1/extract/pdf?pages=1-5&include_audit=true" \
     -F "file=@report.pdf"
   ```

2. **Extract from a public PDF URL (JSON body):**
   ```bash
   curl -sS -X POST https://api.cvil.ai/v1/extract/pdf \
     -H "Content-Type: application/json" \
     -d '{
       "pdf_url": "https://example.com/report.pdf",
       "pages": "1-3",
       "include_audit": true,
       "include_html": false
     }'
   ```

3. **Single-purpose keyless tool endpoint (defaults to `include_audit=true`):**
   ```bash
   curl -sS -X POST https://api.cvil.ai/v1/tools/pdf-chart-extractor \
     -F "file=@report.pdf" \
     -F "pages=1-5"
   ```

### Option C — Python SDK / LangChain RAG Loader

- **Python SDK (`pip install deepchart`):**
  ```python
  from deepchart import DeepChart

  res = DeepChart().extract_pdf("report.pdf", pages="1-5", include_audit=True)
  for ch in res.charts:
      if ch.status == "ok":
          title = ch.panel_title or ch.figure_title or f"Page {ch.page} Chart {ch.chart_index + 1}"
          print(f"### {title} (page {ch.page}, unit={ch.y_unit})")
          print(ch.markdown)
  ```

- **LangChain (`pip install langchain-deepchart`):**
  ```python
  from langchain_deepchart import DeepChartLoader

  docs = DeepChartLoader(
      "report.pdf",
      pages="1-5",
      split_pdf_charts=True,
      include_audit=True,
  ).load()
  ```

## 2. Multi-Panel & Page-Range Best Practices

1. **Target chart pages explicitly:** Keyless requests scan up to `5` pages per call (`10` pages per call with a free API key). For long reports (e.g., 50+ pages), inspect the table of contents or figure list first and pass `pages="12,18-21"` rather than scanning cover pages blindly.
2. **Preserve panel provenance:** Each item in `charts[]` includes `page`, `chart_index`, `figure_title`, `panel_title`, `box_2d` (`[ymin, xmin, ymax, xmax]` normalized `0..1000`), `y_unit`, and `x_cadence`. Always include `page` and `panel_title`/`figure_title` when naming exported CSV files or citing numbers.
3. **Verify every panel independently:** Check `ch.status == "ok"`, `ch.axes["x"].calibrated`, `ch.axes["y"].calibrated`, and `ch.audit.warnings` per panel — on dense multi-panel pages (`multi_line_50`), tightly packed subplots or inline data labels (`line_lab`) warrant double-checking against the PDF page.
4. **Honest scope boundary:** DeepChart extracts **2D line charts and line-combo panels** from PDFs. If a PDF page contains bar charts, pie charts, stacked columns, or complex prose tables, tell the user clearly and pair DeepChart with a general PDF text/table parser for those non-line blocks.

## 3. Quota, Billing & Free Key Upgrade

- **Zero-charge guarantee:** `meta.billed_images` equals only the number of successfully extracted charts (`$0` on text-only pages or failed panels).
- **Keyless:** `20` extracted charts/day per IP (`3 req/min`), max `5` pages/request.
- **Developer free tier (`100` free charts/month, max `10` pages/request, valid email required, no credit card, max `3` registrations/IP/day):**
  ```bash
  curl -sS -X POST https://api.cvil.ai/v1/auth/register \
    -H "Content-Type: application/json" \
    -d '{"email":"you@company.com","label":"pdf-pipeline","agent_name":"coding-agent"}'
  ```
  Store the key in `DEEPCHART_API_KEY` and send `Authorization: Bearer $DEEPCHART_API_KEY`.
- **Production upgrades (`$0.003`/chart):** Purchase non-expiring **Prepaid Credit Packs** (`$10` for `3,333` charts or `$50` for `16,666` charts via `POST https://api.cvil.ai/v1/billing/checkout`) or enable recurring Pay-As-You-Go (`100k+/mo` volume discounts). Docs: `https://cvil.ai/auth.md`.
