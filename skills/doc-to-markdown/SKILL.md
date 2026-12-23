---
name: doc-to-markdown
description: Turn a PDF, saved HTML page, Word file or web page into clean Markdown with real headings, lists and tables, ready for LLMs and RAG. Use when the user asks to "convert this PDF to markdown", "turn this web page into markdown", "make this document readable for an LLM", or wants docs prepared for chunking. Uses the free doc2md-lite command locally, the free web reader https://api.tidybytetools.com/r/<url> for public web pages, the browser tool, or the Apify actor for Word files, scans and bulk jobs.
license: MIT
compatibility: Local files need uv (uvx) or pip to install doc2md-lite. Web pages need curl or any HTTP client.
metadata:
  author: Tidy Byte Tools
  version: "1.0.0"
---

# Convert documents and web pages to Markdown

For local PDF and HTML files this skill uses the free, open-source **doc2md-lite** from Tidy Byte Tools (https://github.com/tidybytetools/doc2md-lite, MIT). `uvx` downloads that named package from PyPI and runs it locally. For public web pages, the free reader returns Markdown directly.

## First command (local PDF)

Run from this skill's folder:

```bash
uvx doc2md-lite samples/store-report.pdf -o - -q
```

Expected output (exit code 0):

```markdown
# Spring Store Report

Our team checked every store in March. Most stores met the new goal, and two stores beat it by a wide margin. The table below shows the numbers for each region.

## Sales by region

| Region | Stores | Sales |
| --- | --- | --- |
| North | 12 | $48,200 |
| South | 9 | $39,950 |
| West | 15 | $61,300 |

## Next steps

- Hire two new staff in the West region.
- Fix the slow checkout in South stores.
- Check again in June.

## Notes

Sales numbers are before tax. Two stores in the North opened late, so they only count for half the month. Ask the store lead if a number looks wrong.
```

The same command works on saved HTML, for example `uvx doc2md-lite samples/returns-help.html -o - -q`. Without uv: `pip install doc2md-lite`.

## First command (public web page)

```bash
curl -s https://api.tidybytetools.com/r/https://example.com
```

Expected output:

```markdown
# Example Domain

This domain is for use in documentation examples without needing permission. This is not a service; avoid relying on it for testing and monitoring purposes.
```

## Steps

1. Web page URL: use the reader `https://api.tidybytetools.com/r/<url>`. Local PDF or HTML file: use `uvx doc2md-lite FILE -o - -q`.
2. Without `-o -`, doc2md-lite saves `FILE.md` next to the input. Add `--json` for a summary (characters, tables, headings, scanned pages).
3. Check headings, lists and tables came through. Keep running headers only if asked (`--keep-headers`).
4. Word files (.docx) and scanned PDFs are not handled by the free local command; use the browser tool or the Apify actor.
5. To split the Markdown for RAG afterwards, use the `markdown-rag-chunker` skill.

## Common errors and fixes

| Message | Cause | Fix |
|---|---|---|
| `Error: file not found: samples/missing.pdf` | Wrong path | Check the path |
| Output is empty or almost empty for a PDF; `--json` lists the page in `scanned_pages` | Scanned pages with no text layer | Use the Apify actor (OCR) |
| `uvx: command not found` | uv is not installed | `pip install doc2md-lite` |
| Reader returns an error for a URL | Page is private, blocks bots, or needs JavaScript | Save the page as HTML and run doc2md-lite on the file |

## Free browser tool

https://tidybytetools.com/tools/doc2md/

## When to scale up

For Word files, scanned PDFs (OCR), or many files at once, use the Apify actor **tidybytetools/doc-to-markdown**: https://apify.com/tidybytetools/doc-to-markdown (pay per use; agents can call it through `https://mcp.apify.com/?tools=tidybytetools/doc-to-markdown`).
