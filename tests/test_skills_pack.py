"""Tests for the Tidy Byte Tools Agent Skills pack.

Run: python3 -m pytest -v
Set TBT_SKIP_NETWORK=1 to skip checks that need the internet.
"""
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parent.parent
SKILLS_DIR = ROOT / "skills"
SKILLS = [
    "json-repair",
    "pdf-table-pull",
    "doc-to-markdown",
    "broken-link-checker",
    "mcp-tool-lint",
    "markdown-rag-chunker",
    "llms-txt-validator",
]
SKIP_NETWORK = os.environ.get("TBT_SKIP_NETWORK") == "1"
HAS_UVX = shutil.which("uvx") is not None


def frontmatter(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    assert text.startswith("---\n"), f"{path} does not start with YAML frontmatter"
    end = text.find("\n---", 4)
    assert end != -1, f"{path} frontmatter is not closed"
    data = yaml.safe_load(text[4:end])
    assert isinstance(data, dict), f"{path} frontmatter is not a mapping"
    return data


def run(args, cwd, timeout=180):
    return subprocess.run(
        args, cwd=cwd, capture_output=True, text=True, timeout=timeout,
        env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "NO_COLOR": "1"},
    )


# ---------------------------------------------------------------- structure

def test_exactly_seven_skills():
    found = sorted(p.name for p in SKILLS_DIR.iterdir() if p.is_dir())
    assert found == sorted(SKILLS)


def test_license_is_mit():
    text = (ROOT / "LICENSE").read_text(encoding="utf-8")
    assert text.startswith("MIT License")
    assert "Copyright (c) 2026 Tidy Byte Tools" in text


@pytest.mark.parametrize("name", SKILLS)
def test_skill_frontmatter(name):
    fm = frontmatter(SKILLS_DIR / name / "SKILL.md")
    assert fm.get("name") == name
    assert re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", fm["name"])
    assert len(fm["name"]) <= 64
    desc = fm.get("description")
    assert isinstance(desc, str) and desc.strip()
    assert len(desc) <= 1024
    assert fm.get("license") == "MIT"


@pytest.mark.parametrize("name", SKILLS)
def test_skill_has_required_sections(name):
    text = (SKILLS_DIR / name / "SKILL.md").read_text(encoding="utf-8")
    assert "## First command" in text
    assert "## Steps" in text
    assert "## Common errors and fixes" in text


@pytest.mark.parametrize("name", SKILLS)
def test_openai_yaml_matches(name):
    p = SKILLS_DIR / name / "agents" / "openai.yaml"
    assert p.is_file(), f"missing {p}"
    data = yaml.safe_load(p.read_text(encoding="utf-8"))
    iface = data.get("interface")
    assert isinstance(iface, dict)
    display = iface.get("display_name", "")
    assert display.endswith(name), f"{p}: display_name {display!r} does not name {name}"
    assert "Tidy Byte Tools" in display
    assert isinstance(iface.get("short_description"), str) and iface["short_description"].strip()
    assert re.fullmatch(r"#[0-9A-Fa-f]{6}", str(iface.get("brand_color")))


# ---------------------------------------------------------------- manifests

MANIFESTS = [
    ".claude-plugin/plugin.json",
    ".claude-plugin/marketplace.json",
    ".cursor-plugin/plugin.json",
    ".cursor-plugin/mcp.json",
    ".codex-plugin/plugin.json",
    ".agents/plugins/marketplace.json",
    "plugin.json",
    "mcp.json",
    ".mcp.json",
    "skills.sh.json",
]


def load_json(rel):
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def test_all_manifest_files_exist():
    on_disk = sorted(
        str(p.relative_to(ROOT)) for p in ROOT.rglob("*.json")
        if ".git" not in p.parts and "samples" not in p.parts
    )
    assert on_disk == sorted(MANIFESTS)


@pytest.mark.parametrize("rel", MANIFESTS)
def test_manifest_parses(rel):
    assert isinstance(load_json(rel), (dict, list))


def test_manifest_paths_exist():
    for rel in [".cursor-plugin/plugin.json", ".codex-plugin/plugin.json"]:
        m = load_json(rel)
        assert (ROOT / m["skills"]).is_dir(), f"{rel} skills path missing"
        assert (ROOT / m["mcpServers"]).is_file(), f"{rel} mcpServers path missing"
    for rel in [".claude-plugin/marketplace.json", ".agents/plugins/marketplace.json"]:
        for plugin in load_json(rel)["plugins"]:
            src = plugin["source"]
            path = src if isinstance(src, str) else src["path"]
            assert (ROOT / path).is_dir(), f"{rel} source {path} missing"
            assert (ROOT / path / "skills").is_dir()


def test_skills_sh_grouping_references_existing_skills():
    cfg = load_json("skills.sh.json")
    listed = [s for g in cfg["groupings"] for s in g["skills"]]
    assert sorted(listed) == sorted(SKILLS)
    assert len(listed) == len(set(listed)), "a skill is grouped twice"
    for s in listed:
        assert (SKILLS_DIR / s / "SKILL.md").is_file()


@pytest.mark.parametrize("rel", ["mcp.json", ".mcp.json", ".cursor-plugin/mcp.json"])
def test_mcp_manifest_servers(rel):
    servers = load_json(rel)["mcpServers"]
    assert servers
    for cfg in servers.values():
        assert cfg["url"].startswith("https://")


def test_plugin_names_consistent():
    for rel in ["plugin.json", ".claude-plugin/plugin.json", ".cursor-plugin/plugin.json", ".codex-plugin/plugin.json"]:
        m = load_json(rel)
        assert m["name"] == "tidybytetools"
        assert m["license"] == "MIT"


# ---------------------------------------------------------------- scripts

def assert_clean(proc, allowed=(0,)):
    assert "Traceback" not in proc.stderr, proc.stderr
    assert proc.returncode in allowed, f"exit {proc.returncode}\n{proc.stdout}\n{proc.stderr}"


def test_json_repair_sample():
    d = SKILLS_DIR / "json-repair"
    p = run([sys.executable, "repair_json.py", "samples/broken.json", "--report"], d)
    assert_clean(p)
    data = json.loads(p.stdout)
    assert data["name"] == "Ada Lovelace" and data["active"] is True


def test_markdown_chunker_sample():
    d = SKILLS_DIR / "markdown-rag-chunker"
    p = run([sys.executable, "chunk_markdown.py", "samples/guide.md", "-o", "-", "-q", "--max-chars", "600"], d)
    assert_clean(p)
    rows = [json.loads(line) for line in p.stdout.splitlines() if line.strip()]
    assert len(rows) == 3
    assert rows[1]["heading_path"] == ["Coffee Guide", "Grind"]


def test_llms_txt_validator_samples():
    d = SKILLS_DIR / "llms-txt-validator"
    good = run([sys.executable, "validate_llms_txt.py", "samples/good-llms.txt"], d)
    assert_clean(good)
    assert "Score: 100/100" in good.stdout
    bad = run([sys.executable, "validate_llms_txt.py", "samples/bad-llms.txt"], d)
    assert_clean(bad, allowed=(1,))
    assert "ERROR" in bad.stdout


def test_mcp_tool_lint_samples():
    d = SKILLS_DIR / "mcp-tool-lint"
    good = run([sys.executable, "lint_mcp_tools.py", "samples/good-tools.json"], d)
    assert_clean(good)
    assert "Score: 100/100" in good.stdout
    mod = run([sys.executable, "-m", "mcp_tool_lint", "samples/good-tools.json"], d)
    assert_clean(mod)
    bad = run([sys.executable, "lint_mcp_tools.py", "samples/bad-tools.json"], d)
    assert_clean(bad, allowed=(1,))
    assert "MTL001" in bad.stdout


@pytest.mark.skipif(SKIP_NETWORK, reason="needs network")
def test_broken_link_checker_sample(tmp_path):
    d = SKILLS_DIR / "broken-link-checker"
    p = run([sys.executable, "check_links.py", "samples/links.txt"], d)
    assert_clean(p, allowed=(1,))  # the sample has one deliberately broken link
    assert "4 checked, 3 ok, 1 broken" in p.stdout
    ok_file = tmp_path / "ok.txt"
    ok_file.write_text("https://example.com/\nhttps://github.com/tidybytetools\n")
    ok = run([sys.executable, "check_links.py", str(ok_file)], d)
    assert_clean(ok)
    assert "2 checked, 2 ok, 0 broken" in ok.stdout


@pytest.mark.skipif(not HAS_UVX, reason="uvx not installed")
def test_pdf_table_pull_sample(tmp_path):
    d = SKILLS_DIR / "pdf-table-pull"
    pdf = tmp_path / "two-tables.pdf"
    shutil.copy(d / "samples" / "two-tables.pdf", pdf)
    p = run(["uvx", "pdf-table-pull-lite", str(pdf), "-q"], tmp_path)
    assert_clean(p)
    assert "Found 2 table(s)." in p.stdout
    csvs = sorted((tmp_path / "two-tables_tables").glob("*.csv"))
    assert len(csvs) == 2


@pytest.mark.skipif(not HAS_UVX, reason="uvx not installed")
def test_doc_to_markdown_samples():
    d = SKILLS_DIR / "doc-to-markdown"
    p = run(["uvx", "doc2md-lite", "samples/store-report.pdf", "-o", "-", "-q"], d)
    assert_clean(p)
    assert "# Spring Store Report" in p.stdout
    h = run(["uvx", "doc2md-lite", "samples/returns-help.html", "-o", "-", "-q"], d)
    assert_clean(h)
    assert h.stdout.strip()


def expected_blocks(skill_md: Path):
    """Yield (command, expected_text, expected_exit) for each first-command block."""
    text = skill_md.read_text(encoding="utf-8")
    pat = re.compile(
        r"```bash\n(?P<cmd>[^\n]+)\n```\n\n"
        r"Expected output[^(\n]*\(exit code (?P<exit>\d)[^)]*\)[^:\n]*:\n\n"
        r"```[a-z]*\n(?P<out>.*?)```",
        re.S,
    )
    for m in pat.finditer(text):
        yield m["cmd"].strip(), m["out"], int(m["exit"])


@pytest.mark.parametrize("name", SKILLS)
def test_documented_first_command_output_matches(name):
    d = SKILLS_DIR / name
    blocks = list(expected_blocks(d / "SKILL.md"))
    assert blocks, f"no documented first command with expected output in {name}"
    for cmd, expected, code in blocks:
        if cmd.startswith("curl"):
            continue
        if SKIP_NETWORK and name == "broken-link-checker":
            continue
        if cmd.startswith("uvx") and not HAS_UVX:
            continue
        args = cmd.split()
        if args[0] == "python3":
            args[0] = sys.executable
        try:
            p = run(args, d)
            assert "Traceback" not in p.stderr, p.stderr
            assert p.returncode == code, f"{cmd}: exit {p.returncode}, documented {code}"
            assert p.stdout.strip() == expected.strip(), f"{cmd}: output differs from SKILL.md\n--- got ---\n{p.stdout}\n--- expected ---\n{expected}"
        finally:
            for gen in d.glob("samples/*_tables"):
                shutil.rmtree(gen, ignore_errors=True)
            for gen in d.glob("samples/*.chunks.jsonl"):
                gen.unlink()


# ---------------------------------------------------------------- safety

TEXT_SUFFIXES = {".md", ".py", ".json", ".yaml", ".yml", ".txt", ".csv", ".html", ".sh", ".toml", ""}


def text_files():
    for p in ROOT.rglob("*"):
        if not p.is_file() or ".git" in p.parts or "__pycache__" in p.parts:
            continue
        if p.suffix.lower() in TEXT_SUFFIXES or p.name in {"LICENSE", ".gitignore"}:
            try:
                yield p, p.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                continue


BANNED = [
    re.compile(r"curl\b[^\n|]*\|\s*(sudo\s+)?(ba|z|da)?sh\b", re.I),
    re.compile(r"wget\b[^\n|]*\|\s*(sudo\s+)?(ba|z|da)?sh\b", re.I),
    re.compile(r"snow" + r"rsps", re.I),
    re.compile(r"rune" + r"scape", re.I),
]
SECRETS = [
    re.compile(r"gh[pousr]_[A-Za-z0-9]{30,}"),
    re.compile(r"github_pat_[A-Za-z0-9_]{30,}"),
    re.compile(r"apify_api_[A-Za-z0-9]{20,}"),
    re.compile(r"sk-[A-Za-z0-9_-]{20,}"),
    re.compile(r"sk_(live|test)_[A-Za-z0-9]{20,}"),
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"xox[abprs]-[A-Za-z0-9-]{10,}"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    re.compile(r"npm_[A-Za-z0-9]{30,}"),
    re.compile(r"AIza[0-9A-Za-z_-]{35}"),
    re.compile(r"(?i)(password|passwd|secret|api[_-]?key|token)\s*[:=]\s*['\"][A-Za-z0-9_\-]{16,}['\"]"),
]


def test_no_banned_strings_or_secrets():
    hits = []
    for p, text in text_files():
        for rx in BANNED + SECRETS:
            for m in rx.finditer(text):
                hits.append(f"{p.relative_to(ROOT)}: {m.group(0)[:40]}")
    assert not hits, hits


def test_no_pycache_committed():
    ignore = (ROOT / ".gitignore").read_text(encoding="utf-8").split()
    assert "__pycache__/" in ignore
    if (ROOT / ".git").exists():
        tracked = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True).stdout
        assert "__pycache__" not in tracked and ".pyc" not in tracked
