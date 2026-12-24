#!/usr/bin/env python3
"""Validate cvil-ai/skills repository for skills.sh compatibility and release hygiene.

Checks:
  1. Every skill lives at skills/<kebab-name>/SKILL.md with matching YAML frontmatter `name`.
  2. Required frontmatter fields (`name`, `description`, `license`, `metadata`) are present and well-formed.
  3. Zero leaked secrets, live API keys, presigned S3 signatures, or local machine home paths.
  4. All CVIL/DeepChart API/MCP/site URLs belong to the verified canonical endpoint allowlist.
  5. Any bundled Python scripts under skills/*/scripts/ compile cleanly without syntax errors.
"""
from __future__ import annotations

import py_compile
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SKILLS_DIR = ROOT / "skills"

EXPECTED_SKILLS = {
    "deepchart-extract",
    "deepchart-pdf-tables",
    "chart-paper-explainer",
}

NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
URL_RE = re.compile(r"https?://[^\s\)\"'>`]+")

CANONICAL_CVIL_URLS = {
    "https://cvil.ai",
    "https://cvil.ai/deepchart",
    "https://cvil.ai/benchmarks",
    "https://cvil.ai/auth.md",
    "https://cvil.ai/llms.txt",
    "https://cvil.ai/pricing.json",
    "https://api.cvil.ai/openapi.json",
    "https://api.cvil.ai/v1/extract",
    "https://api.cvil.ai/v1/extract?include_audit=true",
    "https://api.cvil.ai/v1/extract/pdf",
    "https://api.cvil.ai/v1/extract/pdf?pages=1-5&include_audit=true",
    "https://api.cvil.ai/v1/tools/chart-to-csv",
    "https://api.cvil.ai/v1/tools/pdf-chart-extractor",
    "https://api.cvil.ai/v1/auth/register",
    "https://api.cvil.ai/v1/billing/checkout",
    "https://api.cvil.ai/v1/usage",
    "https://mcp.cvil.ai/mcp",
    "https://mcp.cvil.ai/mcp/oauth",
    "https://openchartbench.org",
    "https://openchartbench.org/try",
    "https://github.com/cvil-ai/chart-eval-harness",
    "https://example.com/chart.png",
    "https://example.com/report.pdf",
}

FORBIDDEN_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("local macOS path", re.compile("/" + "Users/" + r"[A-Za-z0-9._-]+")),
    ("local Linux home path", re.compile("/" + "home/" + r"[A-Za-z0-9._-]+")),
    ("live DeepChart API key", re.compile("dc_live_" + r"[0-9a-fA-F]{16,}")),
    ("Anthropic API key", re.compile("sk-ant-" + r"[A-Za-z0-9_-]{16,}")),
    ("OpenAI API key", re.compile("sk-proj-" + r"[A-Za-z0-9_-]{16,}")),
    ("AWS access key", re.compile("AKIA" + r"[0-9A-Z]{16}")),
    ("GitHub token", re.compile(r"gh[pousr]_" + r"[A-Za-z0-9]{20,}")),
    ("presigned URL signature", re.compile("X-Amz-" + "Signature=", re.IGNORECASE)),
]


def parse_frontmatter(text: str) -> tuple[dict[str, object], str]:
    """Minimal dependency-free YAML frontmatter parser supporting nested `metadata:` keys."""
    if not text.startswith("---\n"):
        raise ValueError("Missing opening YAML frontmatter delimiter '---'.")
    end_idx = text.find("\n---\n", 4)
    if end_idx == -1:
        raise ValueError("Missing closing YAML frontmatter delimiter '---'.")

    raw_fm = text[4:end_idx]
    body = text[end_idx + 5 :]
    data: dict[str, object] = {}
    current_map: dict[str, str] | None = None

    for line in raw_fm.splitlines():
        if not line.strip() or line.strip().startswith("#"):
            continue
        if line.startswith("  ") and current_map is not None:
            if ":" not in line:
                raise ValueError(f"Malformed nested YAML line: {line!r}")
            k, v = line.strip().split(":", 1)
            current_map[k.strip()] = v.strip().strip('"').strip("'")
            continue
        current_map = None
        if ":" not in line:
            raise ValueError(f"Malformed YAML line: {line!r}")
        k, v = line.split(":", 1)
        k = k.strip()
        v = v.strip()
        if not v:
            nested: dict[str, str] = {}
            data[k] = nested
            current_map = nested
        else:
            if not (v.startswith('"') and v.endswith('"')) and not (v.startswith("'") and v.endswith("'")):
                if ": " in v or " #" in v:
                    raise ValueError(
                        f"Unquoted YAML value for {k!r} contains ': ' or ' #' which breaks strict YAML parsers; wrap in quotes."
                    )
            data[k] = v.strip('"').strip("'")
    return data, body


def scan_hygiene(path: Path, text: str) -> list[str]:
    errs: list[str] = []
    rel = path.relative_to(ROOT)
    for label, pattern in FORBIDDEN_PATTERNS:
        for match in pattern.finditer(text):
            errs.append(f"{rel}: forbidden {label} detected ({match.group(0)!r})")
    for url_match in URL_RE.finditer(text):
        url = url_match.group(0).rstrip(".,;:")
        if any(host in url for host in ("cvil.ai", "openchartbench.org", "example.com")):
            if url not in CANONICAL_CVIL_URLS:
                errs.append(f"{rel}: non-canonical or unverified URL {url!r}")
    return errs


def validate() -> int:
    errors: list[str] = []

    for req_file in ("README.md", "LICENSE"):
        p = ROOT / req_file
        if not p.is_file():
            errors.append(f"Missing required root file: {req_file}")
        else:
            errors.extend(scan_hygiene(p, p.read_text(encoding="utf-8")))

    if not SKILLS_DIR.is_dir():
        errors.append("Missing skills/ directory.")
    else:
        found_dirs = {p.name for p in SKILLS_DIR.iterdir() if p.is_dir() and not p.name.startswith(".")}
        missing = EXPECTED_SKILLS - found_dirs
        if missing:
            errors.append(f"Missing expected skill folders: {sorted(missing)}")

        for skill_dir in sorted(p for p in SKILLS_DIR.iterdir() if p.is_dir() and not p.name.startswith(".")):
            skill_md = skill_dir / "SKILL.md"
            if not skill_md.is_file():
                errors.append(f"skills/{skill_dir.name}: missing SKILL.md")
                continue

            text = skill_md.read_text(encoding="utf-8")
            errors.extend(scan_hygiene(skill_md, text))

            try:
                fm, body = parse_frontmatter(text)
            except ValueError as exc:
                errors.append(f"skills/{skill_dir.name}/SKILL.md: {exc}")
                continue

            name = fm.get("name")
            desc = fm.get("description")
            lic = fm.get("license")
            meta = fm.get("metadata")

            if name != skill_dir.name:
                errors.append(
                    f"skills/{skill_dir.name}/SKILL.md: frontmatter name {name!r} != directory name {skill_dir.name!r}"
                )
            if not isinstance(name, str) or not NAME_RE.match(name):
                errors.append(f"skills/{skill_dir.name}/SKILL.md: invalid kebab-case name {name!r}")
            if not isinstance(desc, str) or not (40 <= len(desc) <= 450):
                errors.append(
                    f"skills/{skill_dir.name}/SKILL.md: description must be 40-450 chars (got {len(desc) if isinstance(desc, str) else 0})"
                )
            if lic != "MIT":
                errors.append(f"skills/{skill_dir.name}/SKILL.md: expected license 'MIT', got {lic!r}")
            if not isinstance(meta, dict):
                errors.append(f"skills/{skill_dir.name}/SKILL.md: missing metadata block")
            else:
                if meta.get("internal") != "false":
                    errors.append(
                        f"skills/{skill_dir.name}/SKILL.md: metadata.internal should be false for public skills.sh discovery"
                    )
                if meta.get("organization") != "cvil.ai":
                    errors.append(f"skills/{skill_dir.name}/SKILL.md: metadata.organization should be 'cvil.ai'")
            if len(body.strip()) < 300:
                errors.append(f"skills/{skill_dir.name}/SKILL.md: body too short ({len(body.strip())} chars)")

            # Validate any bundled Python scripts
            scripts_dir = skill_dir / "scripts"
            if scripts_dir.is_dir():
                for py_file in sorted(scripts_dir.glob("*.py")):
                    errors.extend(scan_hygiene(py_file, py_file.read_text(encoding="utf-8")))
                    try:
                        py_compile.compile(str(py_file), doraise=True)
                    except py_compile.PyCompileError as exc:
                        errors.append(f"{py_file.relative_to(ROOT)}: syntax error: {exc}")

    if errors:
        print("VALIDATION FAILED:")
        for err in errors:
            print(f"  - {err}")
        return 1

    print(f"OK: validated {len(EXPECTED_SKILLS)} skills in {SKILLS_DIR.name}/ (frontmatter, URLs, scripts, zero secrets, zero local paths).")
    return 0


if __name__ == "__main__":
    raise SystemExit(validate())
