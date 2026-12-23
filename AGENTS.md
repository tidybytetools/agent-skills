# AGENTS.md

This repository holds the Tidy Byte Tools Agent Skills. Each skill is `skills/<name>/SKILL.md` and follows the Agent Skills specification (https://agentskills.io/specification).

## Skills

- `skills/json-repair/`: repair broken JSON with the local `repair_json.py`.
- `skills/pdf-table-pull/`: pull PDF tables into CSV with `uvx pdf-table-pull-lite`.
- `skills/doc-to-markdown/`: convert PDF/HTML to Markdown with `uvx doc2md-lite`, or web pages with `https://api.tidybytetools.com/r/<url>`.
- `skills/broken-link-checker/`: check links with the local `check_links.py`.
- `skills/mcp-tool-lint/`: lint MCP tool definitions with the local `lint_mcp_tools.py`.
- `skills/markdown-rag-chunker/`: chunk Markdown with the local `chunk_markdown.py`.
- `skills/llms-txt-validator/`: validate llms.txt with the local `validate_llms_txt.py`.

Codex reads skills from `.agents/skills/` in a project or `~/.agents/skills/`. `npx skills add tidybytetools/agent-skills` puts them there. The Codex plugin manifest is `.codex-plugin/plugin.json`, and each skill has `agents/openai.yaml` display metadata.

## Rules for changes

- Keep helper scripts local and standard-library only. Never add commands that download and run remote code.
- When you change a command or its output, run it on the bundled sample and update the expected output in `SKILL.md` with what it really printed.
- Run `python3 -m pytest -v` before committing. CI runs the same tests.
