---
name: markdown-rag-chunker
description: Split Markdown into heading-aware chunks for RAG, embeddings, search indexes or LLM context windows. Each chunk is one JSON Lines record with its heading path, anchor and start/end line numbers; code blocks are not split at fake headings. Use when the user asks to "chunk this markdown", "split docs for RAG", "prepare markdown for embeddings", or when a document is too long for one context window. Runs a local Python 3 standard-library script.
license: MIT
compatibility: Python 3.9 or newer. No installs, no network.
metadata:
  author: Tidy Byte Tools
  version: "1.0.0"
---

# Chunk Markdown by heading for RAG

The script `chunk_markdown.py` is in the same folder as this file. It writes JSON Lines (one chunk per line).

## First command

```bash
python3 chunk_markdown.py samples/guide.md -o - -q --max-chars 600
```

Expected output (exit code 0):

```json
{"id": "guide.md#1", "source": "samples/guide.md", "index": 1, "heading_path": ["Coffee Guide"], "heading_level": 1, "anchor": "coffee-guide", "start_line": 1, "end_line": 3, "part": 1, "parts": 1, "chars": 70, "text": "# Coffee Guide\n\nBrewing good coffee at home is easy with a few basics."}
{"id": "guide.md#2", "source": "samples/guide.md", "index": 2, "heading_path": ["Coffee Guide", "Grind"], "heading_level": 2, "anchor": "grind", "start_line": 5, "end_line": 7, "part": 1, "parts": 1, "chars": 75, "text": "## Grind\n\nUse a medium grind for drip coffee and a fine grind for espresso."}
{"id": "guide.md#3", "source": "samples/guide.md", "index": 3, "heading_path": ["Coffee Guide", "Water"], "heading_level": 2, "anchor": "water", "start_line": 9, "end_line": 11, "part": 1, "parts": 1, "chars": 59, "text": "## Water\n\nUse filtered water just off the boil, about 96 C."}
```

## Steps

1. Run the command above on the user's Markdown file. Use `-` as the file name to read stdin.
2. Pick the size: `--max-chars N` (default 1500) or `--max-tokens N`. Long sections are split into parts (`part` / `parts`).
3. Add `--prefix-path` to start each chunk with its heading path, like "Coffee Guide > Grind", which helps retrieval.
4. Use `--outline` to list headings with line numbers first when the user wants to see the structure.
5. Without `-o -`, the script saves `NAME.chunks.jsonl` next to each file.

## Common errors and fixes

| Message | Cause | Fix |
|---|---|---|
| `error: file not found: nope.md` (exit 1) | Wrong path | Check the path, or pipe the Markdown with `-` |
| Chunks are bigger than expected | Size limit larger than the sections | Lower `--max-chars` or use `--max-tokens` |
| One huge chunk | The file has no headings | Add headings, or set a smaller size so it splits by paragraphs |

## No Python? Use the free API

```bash
curl -s -X POST https://api.tidybytetools.com/v1/md-chunk -H 'content-type: application/json' -d '{"text":"# Coffee Guide\n\nBasics.\n\n## Grind\n\nMedium."}'
```

Remote MCP (tool `md_chunk`): `https://mcp.tidybytetools.com/mcp` (Streamable HTTP).

## Free browser tool

https://tidybytetools.com/tools/markdown-chunker/

## When to scale up

For many files, whole folders, or chunking that starts from PDFs and Word files, use the Apify actor **tidybytetools/markdown-rag-chunker**: https://apify.com/tidybytetools/markdown-rag-chunker (pay per use; agents can call it through `https://mcp.apify.com/?tools=tidybytetools/markdown-rag-chunker`). The source of this chunker is https://github.com/tidybytetools/md-chunk-lite.
