# Tidy Byte Tools Agent Skills

[![Tests](https://github.com/tidybytetools/agent-skills/actions/workflows/test.yml/badge.svg)](https://github.com/tidybytetools/agent-skills/actions/workflows/test.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

Seven task skills that help AI coding agents (Claude Code, Cursor, Codex, Gemini CLI, GitHub Copilot and other Agent Skills tools) finish common data and docs jobs on the first try. Each skill says when to use it, gives one first command, shows the exact output that command printed when we ran it on the bundled sample (Dec 22, 2026), and lists common errors with fixes.

## Install

```bash
npx skills add tidybytetools/agent-skills
```

Install one skill:

```bash
npx skills add tidybytetools/agent-skills --skill json-repair
```

List the skills without installing:

```bash
npx skills add tidybytetools/agent-skills --list
```

## Skills

| Skill | Job | Install one skill | Free browser tool | Hosted / bulk (Apify) |
|---|---|---|---|---|
| [`json-repair`](skills/json-repair/SKILL.md) | Repair broken JSON from AI chats, logs and exports | `npx skills add tidybytetools/agent-skills --skill json-repair` | [JSON repair](https://tidybytetools.com/tools/json-repair-lite/) | [tidybytetools/json-repair](https://apify.com/tidybytetools/json-repair) |
| [`pdf-table-pull`](skills/pdf-table-pull/SKILL.md) | Pull tables out of a text PDF into CSV | `npx skills add tidybytetools/agent-skills --skill pdf-table-pull` | [PDF Table Pull](https://tidybytetools.com/tools/pdf-table-pull/) | [tidybytetools/pdf-table-pull](https://apify.com/tidybytetools/pdf-table-pull) |
| [`doc-to-markdown`](skills/doc-to-markdown/SKILL.md) | Turn PDFs, HTML files and web pages into clean Markdown | `npx skills add tidybytetools/agent-skills --skill doc-to-markdown` | [Doc to Markdown](https://tidybytetools.com/tools/doc2md/) | [tidybytetools/doc-to-markdown](https://apify.com/tidybytetools/doc-to-markdown) |
| [`broken-link-checker`](skills/broken-link-checker/SKILL.md) | Check a list of links for 404s and redirects | `npx skills add tidybytetools/agent-skills --skill broken-link-checker` | [Link check](https://tidybytetools.com/tools/link-check/) | [tidybytetools/broken-link-checker](https://apify.com/tidybytetools/broken-link-checker) |
| [`mcp-tool-lint`](skills/mcp-tool-lint/SKILL.md) | Lint MCP tool definitions for broken schemas, token waste and injection text | `npx skills add tidybytetools/agent-skills --skill mcp-tool-lint` | [MCP tool lint](https://tidybytetools.com/tools/mcp-lint/) | none needed; full project at [mcp-tool-lint](https://github.com/tidybytetools/mcp-tool-lint) |
| [`markdown-rag-chunker`](skills/markdown-rag-chunker/SKILL.md) | Split Markdown into heading-aware chunks for RAG | `npx skills add tidybytetools/agent-skills --skill markdown-rag-chunker` | [Markdown chunker](https://tidybytetools.com/tools/markdown-chunker/) | [tidybytetools/markdown-rag-chunker](https://apify.com/tidybytetools/markdown-rag-chunker) |
| [`llms-txt-validator`](skills/llms-txt-validator/SKILL.md) | Check an llms.txt file against the llmstxt.org v2.1 proposal | `npx skills add tidybytetools/agent-skills --skill llms-txt-validator` | [llms.txt checker](https://tidybytetools.com/tools/llms-txt/) | none needed; free and local |

## Which tool for which agent

| Tool | Skills only | Skills + MCP server |
|---|---|---|
| Claude Code | `npx skills add tidybytetools/agent-skills` | `/plugin marketplace add tidybytetools/agent-skills` then `/plugin install tidybytetools@tidybytetools-agent-skills` (adds the skills and the free remote MCP server) |
| Cursor | `npx skills add tidybytetools/agent-skills` | The Cursor plugin in this repo (`.cursor-plugin/plugin.json`), which bundles the skills and `https://mcp.tidybytetools.com/mcp` |
| OpenAI Codex | `npx skills add tidybytetools/agent-skills` (lands in `.agents/skills/`) | The Codex plugin in this repo (`.codex-plugin/plugin.json`), or add the MCP server in `~/.codex/config.toml` |
| Gemini CLI, GitHub Copilot and other Agent Skills tools | `npx skills add tidybytetools/agent-skills` | Skills plus the MCP server `https://mcp.tidybytetools.com/mcp` |
| Any Agent Plugins client | | This repo: `plugin.json`, `mcp.json` and `skills/` |
| Manual | Copy `skills/<name>` into your agent's skills folder | |

The free remote MCP server at `https://mcp.tidybytetools.com/mcp` has tools for small text jobs, including `json_repair` and `md_chunk`. PDF, link and document jobs that need more go to the Apify actors above.

## Safety

- Every bundled script is local Python 3 and uses only the standard library: `json-repair`, `broken-link-checker`, `markdown-rag-chunker`, `llms-txt-validator`, and `mcp-tool-lint` (the mcp-tool-lint 1.0.0 package copied into the skill).
- No skill downloads or runs a remote script: nothing pipes downloaded content from curl or wget into a shell.
- `pdf-table-pull` and `doc-to-markdown` call the free, open-source `pdf-table-pull-lite` and `doc2md-lite` packages from PyPI with `uvx` (or `pip`), because reading PDFs needs a PDF library. Those packages run on your computer.
- Network use: `broken-link-checker` requests the links you give it, `llms-txt-validator` fetches a URL only if you pass one, and `doc-to-markdown` can use the free reader `https://api.tidybytetools.com/r/<url>` for public web pages.
- The skills only read files and print results. They do not edit, delete or upload your files.

## First commands (run from each skill folder)

| Skill | Command |
|---|---|
| json-repair | `python3 repair_json.py samples/broken.json --report` |
| pdf-table-pull | `uvx pdf-table-pull-lite samples/two-tables.pdf -q` |
| doc-to-markdown | `uvx doc2md-lite samples/store-report.pdf -o - -q` |
| broken-link-checker | `python3 check_links.py samples/links.txt` |
| mcp-tool-lint | `python3 lint_mcp_tools.py samples/bad-tools.json` |
| markdown-rag-chunker | `python3 chunk_markdown.py samples/guide.md -o - -q --max-chars 600` |
| llms-txt-validator | `python3 validate_llms_txt.py samples/good-llms.txt` |

The expected output of each command is in that skill's `SKILL.md`.

## Tests

```bash
python3 -m pip install pytest pyyaml
python3 -m pytest -v
```

The tests check every `SKILL.md` (frontmatter, name matches folder, required sections), run every first command and compare its output with the expected output written in the skill, run the error cases, check that every plugin manifest is valid JSON with the required fields, and scan for remote download-and-execute commands and personal details. The network checks (link checker, web reader, free API) are skipped when `TBT_SKIP_NETWORK=1`.

## License

MIT. See [LICENSE](LICENSE). The bundled scripts come from [json-repair-skill](https://github.com/tidybytetools/json-repair-skill), [link-check-lite](https://github.com/tidybytetools/link-check-lite), [md-chunk-lite](https://github.com/tidybytetools/md-chunk-lite) and [mcp-tool-lint](https://github.com/tidybytetools/mcp-tool-lint), all MIT.

Made by Tidy Byte Tools · https://tidybytetools.com
