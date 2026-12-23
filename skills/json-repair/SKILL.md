---
name: json-repair
description: Repair broken JSON from AI chats, logs, tool output or exports (markdown fences, trailing commas, smart quotes, single quotes, unquoted keys, // comments, Python True/False/None, missing closing brackets). Use when JSON fails to parse, when the user says "fix this JSON", "this JSON is invalid", "clean up the JSON the model returned", or when a JSON.parse / json.loads error blocks the next step. Runs a local Python 3 standard-library script; nothing is uploaded.
license: MIT
compatibility: Python 3.9 or newer. No installs, no network.
metadata:
  author: Tidy Byte Tools
  version: "1.0.0"
---

# Repair broken JSON

The script `repair_json.py` is in the same folder as this file. Run commands from this skill's folder, or give the full path to the script.

## First command

```bash
python3 repair_json.py samples/broken.json --report
```

Expected output on stdout (exit code 0):

```json
{
  "name": "Ada Lovelace",
  "active": true,
  "email": "ada@example.com",
  "tags": [
    "math",
    "programming"
  ]
}
```

Expected report on stderr:

```text
Repaired. pulled JSON out of a markdown code fence; stripped // or /* */ comments; swapped Python True/False/None for JSON; swapped single quotes for double quotes; quoted unquoted keys; removed trailing commas
```

## Steps

1. Save the broken text to a file if it is not one already, or pipe it in with `-` as the file name.
2. Run `python3 repair_json.py FILE --report`. Add `-o fixed.json` to write a file, or `--compact` for one line.
3. Tell the user whether the JSON was already valid or what was fixed (the stderr report lists each step).
4. Check the result parses: `python3 -m json.tool fixed.json`.
5. If the script exits with an error, say so plainly. Do not invent keys or values.

## Common errors and fixes

| Message | Cause | Fix |
|---|---|---|
| `error: file not found: missing.json` (exit 2) | Wrong path | Use the path to the file, or pipe the text with `-` |
| `error: Could not repair this JSON. Common leftover problems: truncated strings, mixed-in prose, or invalid numbers.` (exit 1) | Text cut off mid-string, or prose mixed in without a code fence | Ask for the original output, or copy only the JSON part into the file |
| `error: The JSON text is empty.` | Empty input | Check the file or pipe has content |

## No Python? Use the free API

```bash
curl -s -X POST https://api.tidybytetools.com/v1/json-repair -H 'content-type: application/json' -d '{"text":"{name: '"'"'Ada'"'"', tags: [1, 2,],}"}'
```

The response is JSON with `result.text` holding the repaired JSON, for example `{"name":"Ada","tags":[1,2]}`. The free API has a daily quota per caller.

Remote MCP (same repair, tool `json_repair`): `https://mcp.tidybytetools.com/mcp` (Streamable HTTP).

## Free browser tool

https://tidybytetools.com/tools/json-repair-lite/

## When to scale up

For hundreds of records, files, or JSON that must also match a schema, use the Apify actor **tidybytetools/json-repair**: https://apify.com/tidybytetools/json-repair (pay per use; agents can call it through `https://mcp.apify.com/?tools=tidybytetools/json-repair`).
