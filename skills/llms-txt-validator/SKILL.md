---
name: llms-txt-validator
description: 'Check an llms.txt file against the llms.txt proposal v2.1 (llmstxt.org) - one H1 title at the top, optional summary blockquote and Base URL line, H2 sections with "- [Title](url): description" lists, broken or duplicate links, http links and unclosed brackets. Gives a 0-100 score with line numbers and fixes. Use when the user asks "is my llms.txt valid", "check llms.txt", "why don''t agents read my llms.txt", or before publishing /llms.txt. Runs a local Python 3 standard-library script on a file, stdin or a URL.'
license: MIT
compatibility: Python 3.9 or newer. No installs. Network only when checking a URL.
metadata:
  author: Tidy Byte Tools
  version: "1.0.0"
---

# Validate llms.txt (v2.1)

The script `validate_llms_txt.py` is in the same folder as this file. It follows the same rules as the free browser checker at https://tidybytetools.com/tools/llms-txt/.

## First command

```bash
python3 validate_llms_txt.py samples/good-llms.txt
```

Expected output (exit code 0):

```text
llms.txt check: samples/good-llms.txt
Score: 100/100 (Ready)
Errors: 0   Warnings: 0   Info: 0
Passed:
  OK  Exactly one H1 title, at the top.
  OK  A summary blockquote follows the title.
  OK  1 ## section.
  OK  2 links found, all readable as URLs.
  OK  No duplicate links.
  OK  Brackets, parentheses and code fences are balanced.
  OK  File size is fine (219 bytes).
```

A file with problems, `python3 validate_llms_txt.py samples/bad-llms.txt` (exit code 1):

```text
llms.txt check: samples/bad-llms.txt
Score: 62/100 (Needs work)
Errors: 1   Warnings: 3   Info: 3
  ERROR  line 3  [h1-position] The H1 title should be the first thing in the file. There is content above it on line 1.
  INFO   line 3  [summary-missing] No summary blockquote. It is optional, but a "> short summary" right after the title helps agents understand the rest of the file.
  INFO   line 6  [no-description] No description after this link. A short note after ": " helps agents pick the right page.
  WARN   line 7  [duplicate] Duplicate link: "https://example.com/guide/" was already listed on line 6.
  INFO   line 7  [no-description] No description after this link. A short note after ": " helps agents pick the right page.
  WARN   line 8  [bare-link] This list item is a bare URL. Write it as a Markdown link: - [Page name](https://example.com/faq): short description.
  WARN   line 9  [url-http] The link "http://example.com/old" uses http://. Use https:// so agents get the secure page.
Passed:
  OK  1 ## section.
  OK  3 links found, all readable as URLs.
  OK  Brackets, parentheses and code fences are balanced.
  OK  File size is fine (189 bytes).
```

## Steps

1. Run the script on the local `llms.txt`, or on the live URL: `python3 validate_llms_txt.py https://example.com/llms.txt`.
2. Fix every ERROR first (missing or misplaced H1, extra H1, unclosed brackets, bad URLs), then WARN lines.
3. INFO lines are suggestions, such as adding a description after each link.
4. Run it again until there are no errors. Add `--strict` to also fail on warnings, or `--json` for machine-readable output.
5. The checker does not fetch the linked pages. Use the `broken-link-checker` skill to see if the listed links work.

Exit codes: 0 = no errors, 1 = errors (or warnings with `--strict`), 2 = the file or URL could not be read.

## Common errors and fixes

| Message | Cause | Fix |
|---|---|---|
| `error: cannot read https://example.com/llms.txt: Not Found` (exit 2) | No llms.txt at that URL | Check the address; most sites serve it at `/llms.txt` |
| `[h1-missing]` | No `# Title` line | Add `# Project name` as the first line |
| `[html]` | The URL returned an HTML page | Save the Markdown itself as `/llms.txt` |
| `[url-relative]` (info) | Relative links and no Base URL | Add `Base URL: https://yoursite.com/` or use full URLs |

## Free browser tool

https://tidybytetools.com/tools/llms-txt/ (validator and generator)

## When to scale up

This checker is free and local. To see whether the links inside the llms.txt are alive, run the `broken-link-checker` skill, or for whole sites use the Apify actor **tidybytetools/broken-link-checker**: https://apify.com/tidybytetools/broken-link-checker.
