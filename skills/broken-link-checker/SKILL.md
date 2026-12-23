---
name: broken-link-checker
description: Check a list of links for broken pages (404, 410, 5xx), redirects and redirect loops, and report the HTTP status of each URL. Use when the user asks "check these links", "find broken links", "which URLs are 404", "does this link redirect", or before publishing docs, a README, a sitemap list or a site migration. Runs a local Python 3 standard-library script that sends one polite request per link.
license: MIT
compatibility: Python 3.9 or newer. No installs. Needs network access to the links being checked.
metadata:
  author: Tidy Byte Tools
  version: "1.0.0"
---

# Check links for broken pages and redirects

The script `check_links.py` is in the same folder as this file. It reads a text file with one link per line (lines starting with `#` are skipped, duplicates are checked once).

## First command

```bash
python3 check_links.py samples/links.txt
```

Expected output (exit code 1 because one link is broken):

```text
OK   200 https://example.com/
OK   200 https://tidybytetools.com/tools/link-check/
FAIL 404 https://example.com/this-page-does-not-exist-ms91
OK   200 https://github.com/tidybytetools

4 checked, 3 ok, 1 broken
```

## Steps

1. Collect the links to check into a text file, one per line.
2. Run `python3 check_links.py links.txt`. Exit code 0 means every link is OK, 1 means at least one is broken or unreachable.
3. A redirected link prints `-> final-url (N redirects)`. Suggest updating the link to the final URL.
4. Report each FAIL line with its status. Open a FAIL link in a browser before calling it dead: some sites answer 403 or 429 to scripts.
5. For status codes and response times, run `python3 check_links.py status links.txt`.

Options: `-w N` links at a time (default 5, max 10), `--timeout S` seconds per link (default 10).

## Common errors and fixes

| Message | Cause | Fix |
|---|---|---|
| `error: [Errno 2] No such file or directory: 'missing.txt'` | Wrong path to the links file | Check the path |
| `error: no links found` | File is empty or only comments | Add one link per line |
| `FAIL --- URL (not an http(s) link)` | A mailto:, ftp: or file: link | Skip it, or check it by hand |
| `FAIL 403` or `FAIL 429` | The site blocks scripted requests or rate-limits | Retry later with fewer workers; confirm in a browser |

## Free browser tool

https://tidybytetools.com/tools/link-check/

## When to scale up

For whole sites, sitemaps, scheduled checks or CSV/JSON reports, use the Apify actor **tidybytetools/broken-link-checker**: https://apify.com/tidybytetools/broken-link-checker (pay per use; agents can call it through `https://mcp.apify.com/?tools=tidybytetools/broken-link-checker`). The source of this checker is https://github.com/tidybytetools/link-check-lite.
