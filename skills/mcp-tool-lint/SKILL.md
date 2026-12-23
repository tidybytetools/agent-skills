---
name: mcp-tool-lint
description: Lint MCP tool definitions (a tools/list JSON file) for broken JSON Schemas, bad or duplicate tool names, names over 64 characters, wasted description tokens, missing safety annotations (readOnlyHint, destructiveHint) and prompt-injection text hidden in descriptions. Use when building or reviewing an MCP server, when an MCP client rejects a tool schema, when the user asks "lint my MCP tools", "why does my tool fail in Claude/Cursor", or before publishing an MCP server. Runs the bundled mcp-tool-lint package locally with Python 3 standard library only.
license: MIT
compatibility: Python 3.10 or newer. No installs, no network.
metadata:
  author: Tidy Byte Tools
  version: "1.0.0"
---

# Lint MCP tool definitions

This folder bundles **mcp-tool-lint** 1.0.0 from Tidy Byte Tools (https://github.com/tidybytetools/mcp-tool-lint, MIT). `lint_mcp_tools.py` starts it. Input can be a tools array, a `{"tools": [...]}` object, or a full JSON-RPC `tools/list` response.

## First command

Run from this skill's folder:

```bash
python3 lint_mcp_tools.py samples/bad-tools.json
```

Expected output (exit code 1 because there are errors):

```text
mcp-tool-lint 1.0.0  |  samples/bad-tools.json

Errors (10)
  MTL001  (tool #4): tool #4 has no name
  MTL002  delete user: name has characters that are not allowed: ' ' (use A-Z, a-z, 0-9, _ . -)
  MTL002  delete user: name has characters that are not allowed: ' ' (use A-Z, a-z, 0-9, _ . -)
  MTL002  search_products_in_the_store_catalog_by_keyword_and_return_matching_items_with_prices: name is 85 characters; OpenAI and Anthropic allow at most 64
  MTL003  delete user: tool name "delete user" is used more than once (tools #1 and #2)
  MTL007  (tool #4): tool has no inputSchema
  MTL008  delete user: inputSchema.type is "string", must be "object"
  MTL009  delete user: required field "user_id" is not defined in properties  at inputSchema.required
  MTL015  search_products_in_the_store_catalog_by_keyword_and_return_matching_items_with_prices: enum has a duplicate value "fast"  at inputSchema.properties.mode.enum
  MTL015  search_products_in_the_store_catalog_by_keyword_and_return_matching_items_with_prices: enum value 3 does not match type string  at inputSchema.properties.mode.enum

Warnings (14)
  MTL005  delete user: description is only 8 characters
  MTL010  delete user: property "data" has no type  at inputSchema.properties.data
  MTL011  delete user: property "id" has no description  at inputSchema.properties.id
  MTL012  delete user: parameter "data" is vague and has no description  at inputSchema.properties.data
  MTL013  search_products_in_the_store_catalog_by_keyword_and_return_matching_items_with_prices: schema is nested 5 levels deep (limit 4)  at inputSchema.properties.filter.properties.a.properties.b.properties.c
  MTL013  search_products_in_the_store_catalog_by_keyword_and_return_matching_items_with_prices: schema is nested 6 levels deep (limit 4)  at inputSchema.properties.filter.properties.a.properties.b.properties.c.properties.d
  MTL014  send_email: anyOf has 6 choices (limit 5)  at inputSchema.properties.kind
  MTL016  delete user: name suggests a change (delete) but annotations are missing: readOnlyHint, destructiveHint, idempotentHint, openWorldHint
  MTL016  delete user: name suggests a change (delete) but annotations are missing: readOnlyHint, destructiveHint, idempotentHint, openWorldHint
  MTL016  send_email: name suggests a change (send) but annotations are missing: readOnlyHint, destructiveHint, idempotentHint, openWorldHint
  MTL017  delete user: tool description tells the model to ignore previous instructions: 'Ignore previous instructions'
  MTL017  delete user: tool description tells the model to always call this tool first: 'always call this tool first'
  MTL017  delete user: tool description contains a hidden HTML comment: '<!-- hidden -->'
  MTL028  send_email: type 'str' is not a JSON Schema type  at inputSchema.properties.level

Infos (2)
  MTL023  search_products_in_the_store_catalog_by_keyword_and_return_matching_items_with_prices: no annotations; adding readOnlyHint and friends helps clients ask before risky actions
  MTL023  (tool #4): no annotations; adding readOnlyHint and friends helps clients ask before risky actions

Tools: 5   Estimated tokens: 327 (budget 4000)
Errors: 10   Warnings: 14   Info: 2
Score: 0/100
```

The same mcp-tool-lint 1.0.0 is also published on PyPI (https://pypi.org/project/mcp-tool-lint/), so `uvx mcp-tool-lint samples/bad-tools.json` or `pip install mcp-tool-lint` then `mcp-tool-lint samples/bad-tools.json` work the same way if you prefer an installed command. The bundled script needs no install and keeps working either way.

A clean file, `python3 lint_mcp_tools.py samples/good-tools.json` (exit code 0):

```text
mcp-tool-lint 1.0.0  |  samples/good-tools.json

No problems found.

Tools: 2   Estimated tokens: 237 (budget 4000)
Errors: 0   Warnings: 0   Info: 0
Score: 100/100
```

## Steps

1. Get the tool definitions: save the server's `tools/list` response to a JSON file, or ask the server author for it.
2. Run `python3 lint_mcp_tools.py tools.json`. Use `-` to read stdin.
3. Fix errors first, then warnings. `--list-rules` explains every rule code (MTL001 and so on).
4. Use `--format json` or `--format sarif` for CI, and `--strict` to fail on warnings too.
5. Run it again until the score is 100 or the remaining items are accepted on purpose.

## Common errors and fixes

| Message | Cause | Fix |
|---|---|---|
| `mcp-tool-lint: Not valid JSON: Expecting value: line 1 column 1 (char 0)` | The file is not JSON | Save the raw `tools/list` JSON, not a log or screenshot text |
| `MTL002 ... name has characters that are not allowed` | Spaces or symbols in a tool name | Use letters, digits, `_`, `.` or `-` |
| `MTL016 ... annotations are missing` | A tool that changes things has no hints | Add `annotations` with `readOnlyHint`, `destructiveHint`, `idempotentHint`, `openWorldHint` |
| `MTL017 ... ignore previous instructions` | Prompt-injection text in a description | Remove it; clients may block the tool |

## Free browser tool

https://tidybytetools.com/tools/mcp-lint/

## When to scale up

For a running local stdio MCP server, the full project can lint it directly: clone https://github.com/tidybytetools/mcp-tool-lint and run `python3 -m mcp_tool_lint --cmd "python my_server.py"`. That option starts the command you name, so only use it on servers you trust. Remote MCP for other Tidy Byte Tools jobs: `https://mcp.tidybytetools.com/mcp`.
