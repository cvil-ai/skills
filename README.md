# `cvil-ai/skills` — Agent Skills for Exact Chart-to-Data Extraction

Official agent skills maintained by **Cambridge Visual Intelligence Labs ([cvil.ai](https://cvil.ai))** for **DeepChart** — a specialized 2D line-chart extraction API delivering frontier-level accuracy (`96.40%` ChartInfo mean on OpenChartBench-190 `#1/34`, `#2` overall on ParseBench 2 pure-line PDFs) in **`2.49 s`** at **`$0.003` per extracted chart** (`$0` on failures or chartless pages).

Compatible with **`skills.sh`** (`npx skills add`) and AI coding agents including **Claude Code**, **Cursor**, **OpenAI Codex**, **Windsurf**, and **GitHub Copilot**.

---

## Install via `skills.sh`

Install all three DeepChart skills in one command:

```bash
npx skills add cvil-ai/skills
```

Or install a single skill directly:

```bash
# Flagship workflow: extract chart data from a paper/image, audit calibration, compute deltas/spreads, and re-plot cleanly
npx skills add cvil-ai/skills --skill chart-paper-explainer

# Core image-to-data extraction (PNG, JPEG, WebP -> calibrated JSON, CSV, Markdown)
npx skills add cvil-ai/skills --skill deepchart-extract

# Multi-panel PDF chart extraction (ParseBench 2 #2 pipeline, billed only per extracted chart)
npx skills add cvil-ai/skills --skill deepchart-pdf-tables
```

Install globally across all workspaces (`-g`) or target a specific agent (`-a claude-code`):

```bash
npx skills add cvil-ai/skills -g -a claude-code
```

---

## Included Skills

| Skill | Folder | What it gives your agent |
|---|---|---|
| **`deepchart-extract`** | `skills/deepchart-extract/SKILL.md` | Extract calibrated numeric `(x, y)` series, RFC-4180 CSV, and Markdown tables from static chart images (`PNG`, `JPEG`, `WebP`) via Hosted MCP (`https://mcp.cvil.ai/mcp`), keyless REST API (`https://api.cvil.ai/v1/extract`), Python/TS SDKs, or CLI — with axis calibration and verification checks. |
| **`deepchart-pdf-tables`** | `skills/deepchart-pdf-tables/SKILL.md` | Detect and extract multi-panel line charts across PDF reports using DeepChart's ParseBench 2 `#2` pipeline (`POST https://api.cvil.ai/v1/extract/pdf` or MCP `extract_charts_from_pdf`). Billed strictly per extracted chart (`$0` on text-only pages). |
| **`chart-paper-explainer`** | `skills/chart-paper-explainer/SKILL.md` | End-to-end verification workflow featured in our explainer videos: extract plotted series from a scientific figure or macro PDF via keyless DeepChart, verify axis calibration and units, compute exact deltas/spreads/crossovers/drawdowns in Python, fact-check prose claims against digitized data, and generate a clean re-plot using `scripts/verify_and_replot.py`. |

---

## Keyless by Default (No Signup Required)

Every skill works immediately out of the box with **no API key**:

- **Interactive 20-chart arena (no login):** Upload up to 20 of your own charts free at **[openchartbench.org/try](https://openchartbench.org/try)** to inspect DeepChart directly on your data.
- **Keyless API / MCP tier:** `20` chart extractions/day per IP (`3 req/min`), `$0`, no signup.
- **Developer free tier:** **`100` free charts/month**, `$0`, valid email required, no credit card (max `3` registrations/IP/day) — register via a single HTTP call:
  ```bash
  curl -sS -X POST https://api.cvil.ai/v1/auth/register \
    -H "Content-Type: application/json" \
    -d '{"email":"you@company.com","label":"skills-agent","agent_name":"claude-code"}'
  ```
- **Prepaid Credit Packs (recommended for production):** **`$10` (`3,333` charts)** or **`$50` (`16,666` charts)** at `$0.003`/chart — credits never expire (`POST https://api.cvil.ai/v1/billing/checkout`).
- **Pay-As-You-Go Metered:** `$0.003` per successfully extracted chart (`$3.00 / 1,000`; volume discounts from `100k+/mo`). Failed extractions, non-chart images, and text-only PDF pages always return `billed_images: 0`.

### Optional Hosted MCP Connection

Pair these skills with the hosted Streamable HTTP MCP server (`ai.cvil/deepchart` — keyless/Bearer at `https://mcp.cvil.ai/mcp`, or OAuth 2.1 + interactive uploader widget at `https://mcp.cvil.ai/mcp/oauth` for Claude/ChatGPT):

```bash
claude mcp add --transport http deepchart https://mcp.cvil.ai/mcp
```

Or use the local stdio wrapper when reading files from disk:

```bash
npx -y @cvil/deepchart-mcp
```

---

## Verified Benchmarks (`DeepChart`, OpenChartBench)

| Benchmark | DeepChart Result | Latency | List Price |
|---|---:|---:|---:|
| **OpenChartBench-190** (CC BY 4.0, `#1/34` VLMs+DeepChart & `#1/5` live doc parsers; 38 distinct systems total) | **96.40%** ChartInfo (`99.28%` median, `94.68%` F1@5, `0.684%` NMAE) | **2.49 s** | **$0.003 / img** |
| **OpenChartBench-2000** (`2,000` scientific charts, `0` failures) | **95.12%** ChartInfo | **2.49 s** | **$0.003 / img** |
| **Health & Finance (blind 100)** | **94.07%** HF-Sim (`96.35%` Health, `91.78%` Finance) | **2.96 s** | **$0.003 / img** |
| **ParseBench 2 (121 pure-line PDFs)** (upstream `chart_next.py`) | **#2 overall (`88.23`)**, `92.09` single-line | **10.34 s/pg med** | **$0.003 / chart** |

Reproduce every number locally in 1 command: [github.com/cvil-ai/chart-eval-harness](https://github.com/cvil-ai/chart-eval-harness) · Explore all 38 systems or test 20 of your own charts free at [openchartbench.org](https://openchartbench.org).

> **Scope note:** DeepChart specializes in **2D line charts and combo line panels**. Non-line chart types (bar, pie, stacked, heatmaps) and full-page text/form OCR are outside its current scope.

---

## Local Validation

Run the included validator before opening a PR or pushing updates:

```bash
python3 validate_skills.py
```

Checks YAML frontmatter (`name`, `description`, `license`, `metadata`), directory naming, canonical CVIL & OpenChartBench endpoints, Python script syntax, zero leaked secrets, and zero local machine paths.

## Links & License

- **Benchmark & 20-Chart Arena:** [openchartbench.org](https://openchartbench.org) · [openchartbench.org/try](https://openchartbench.org/try)
- **Product & Docs:** [cvil.ai/deepchart](https://cvil.ai/deepchart) · [cvil.ai/benchmarks](https://cvil.ai/benchmarks) · [cvil.ai/auth.md](https://cvil.ai/auth.md) · [cvil.ai/llms.txt](https://cvil.ai/llms.txt)
- **OpenAPI 3.1 Spec:** [api.cvil.ai/openapi.json](https://api.cvil.ai/openapi.json)
- **License:** MIT (`LICENSE`)
