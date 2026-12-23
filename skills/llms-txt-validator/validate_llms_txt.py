#!/usr/bin/env python3
"""Validate an llms.txt file against the llms.txt proposal v2.1 (llmstxt.org).

Standard library only. Reads a local file, or fetches an http(s) URL.
Exit code: 0 when there are no errors, 1 when there is at least one error, 2 on input problems.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.request
from urllib.parse import urljoin, urlsplit

__version__ = "1.0.0"
LARGE_BYTES = 50 * 1024
LARGE_TOKENS = 8000
BT = chr(96)
FENCE_RX = re.compile(r"^\s{0,3}(" + BT + "{3,}|~{3,})")
CODE_RX = re.compile(BT + "[^" + BT + "]*" + BT)
LINK_RX = re.compile(
    r"\[((?:\\.|[^\]\\])*)\]\(\s*<?([^()\s]*(?:\([^()]*\)[^()\s]*)*)>?"
    r"(?:\s+\"[^\"]*\"|\s+'[^']*')?\s*\)"
)


def byte_length(s: str) -> int:
    return len(s.encode("utf-8"))


def estimate_tokens(text: str) -> int:
    s = str(text or "")
    chars = len(s)
    words = len(re.findall(r"\S+", s))
    links = len(re.findall(r"\]\((?:[^()\s]|\([^()]*\))*\)", s))
    blended = round(chars / 4 * 0.6 + words * 1.3 * 0.4 + links)
    return max(1, blended) if s.strip() else 0


def classify_url(url: str, base_url: str | None) -> dict:
    u = str(url or "").strip()
    if not u:
        return {"kind": "empty"}
    if re.match(r"^https://", u, re.I):
        return check_abs(u, "https")
    if re.match(r"^http://", u, re.I):
        return check_abs(u, "http")
    m = re.match(r"^([a-z][a-z0-9+.-]*):", u, re.I)
    if m:
        return {"kind": "scheme", "scheme": m.group(1).lower()}
    if u.startswith("//"):
        return {"kind": "protocol-relative"}
    if re.search(r"[\s<>]", u):
        return {"kind": "bad"}
    resolved = None
    if base_url:
        try:
            resolved = urljoin(base_url, u)
        except ValueError:
            resolved = None
    return {"kind": "relative", "resolved": resolved}


def check_abs(u: str, kind: str) -> dict:
    try:
        p = urlsplit(u)
        h = p.hostname or ""
    except ValueError:
        return {"kind": "bad"}
    if not h or ("." not in h and h != "localhost" and not h.startswith("[")):
        return {"kind": "bad"}
    return {"kind": kind, "resolved": u}


def mask_code(line: str) -> str:
    return CODE_RX.sub(lambda m: " " * len(m.group(0)), line)


def unclosed_issues(line: str) -> list[str]:
    out = []
    s = mask_code(line)
    ticks = line.count(BT)
    if ticks % 2 == 1 and not FENCE_RX.match(line):
        out.append("backtick")
    open_ = 0
    i = 0
    while i < len(s):
        c = s[i]
        if c == "\\":
            i += 2
            continue
        if c == "[":
            open_ += 1
        elif c == "]":
            open_ = max(0, open_ - 1)
        i += 1
    if open_ > 0:
        out.append("bracket")
    for m in re.finditer(r"\]\(", s):
        depth, closed = 1, False
        for j in range(m.end(), len(s)):
            if s[j] == "(":
                depth += 1
            elif s[j] == ")":
                depth -= 1
                if depth == 0:
                    closed = True
                    break
        if not closed:
            out.append("paren")
            break
    return out


def validate(raw: str) -> dict:
    issues: list[dict] = []

    def add(level, line, rule, msg):
        issues.append({"level": level, "line": line or 0, "rule": rule, "message": msg})

    text = raw
    had_bom = text.startswith("\ufeff")
    if had_bom:
        text = text[1:]
    crlf = "\r" in text
    lines = re.sub(r"\r\n?", "\n", text).split("\n")
    nbytes = byte_length(raw)
    tokens = estimate_tokens(text)
    stats = {"lines": len(lines), "bytes": nbytes, "tokens": tokens, "h1": 0, "h2": 0,
             "links": 0, "sections": [], "baseUrl": None, "hasSummary": False, "bom": had_bom}

    if not text.strip():
        add("error", 1, "empty", 'The file is empty. An llms.txt file needs at least one line: an H1 title like "# My Project".')
        return finish(issues, stats, 0, [])
    if had_bom:
        add("info", 1, "bom", "The file starts with a byte-order mark (BOM). The spec allows it, but some tools show it as a stray character.")
    if crlf:
        add("info", 0, "crlf", "The file uses Windows line endings (CRLF). Most tools accept them; plain LF is the usual choice.")

    in_fence, fence_char, fence_start, first_content = False, "", 0, -1
    h1_lines: list[int] = []
    info: list[str] = []
    for i, ln in enumerate(lines):
        fm = FENCE_RX.match(ln)
        if fm:
            if not in_fence:
                in_fence, fence_char, fence_start = True, fm.group(1)[0], i + 1
                info.append("code")
                continue
            if fm.group(1)[0] == fence_char:
                in_fence = False
                info.append("code")
                continue
        if in_fence:
            info.append("code")
            continue
        t = ln.strip()
        if not t:
            info.append("blank")
            continue
        if first_content < 0:
            first_content = i
        if re.match(r"^#(\s+\S.*)?$", t):
            info.append("h1"); h1_lines.append(i); continue
        if re.match(r"^#[^#\s]", t):
            info.append("h1bad"); h1_lines.append(i); continue
        if re.match(r"^##(\s+.*)?$", t):
            info.append("h2"); continue
        if re.match(r"^##[^#\s]", t):
            info.append("h2bad"); continue
        if re.match(r"^#{3,}", t):
            info.append("h3"); continue
        if (re.match(r"^(=+|-{2,})\s*$", t) and i > 0 and lines[i - 1].strip()
                and not re.match(r"^\s*([-*+]|\d+[.)])\s", lines[i - 1]) and not re.match(r"^\s*#", lines[i - 1])):
            info.append("setext"); continue
        if t.startswith(">"):
            info.append("quote"); continue
        if re.match(r"^\s*([-*+]|\d+[.)])\s+", ln):
            info.append("item"); continue
        if re.match(r"^</?(!doctype|html|head|body)\b", t, re.I):
            info.append("html"); continue
        if re.match(r"^<?https?://\S+>?$", t):
            info.append("bareurl"); continue
        info.append("text")
    if in_fence:
        add("error", fence_start, "fence", "A code block opened here with " + fence_char * 3 + " is never closed.")

    stats["h1"] = len(h1_lines)
    if not h1_lines:
        add("error", 1, "h1-missing", 'No H1 title found. The spec requires an H1 with the project or site name, like "# My Project". It is the only required part.')
    else:
        h1 = h1_lines[0]
        if h1 != first_content:
            add("error", h1 + 1, "h1-position", "The H1 title should be the first thing in the file. There is content above it on line " + str(first_content + 1) + ".")
        if info[h1] == "h1bad":
            add("warn", h1 + 1, "h1-space", 'Put a space after the # in the title: "# ' + re.sub(r"^#+", "", lines[h1].strip()) + '".')
        if re.match(r"^#\s*$", lines[h1].strip()):
            add("error", h1 + 1, "h1-empty", 'The H1 title is empty. Add the project or site name after "# ".')
        for k in range(1, len(h1_lines)):
            add("error", h1_lines[k] + 1, "h1-multiple", "Extra H1 heading. An llms.txt file has exactly one H1 (the title). Use ## for sections.")
    h1_idx = h1_lines[0] if h1_lines else -1

    first_section = -1
    for s0 in range(len(lines)):
        if info[s0] in ("h2", "h2bad"):
            first_section = s0
            break
    top_end = len(lines) if first_section < 0 else first_section

    summary_idx = -1
    for q in range(len(lines)):
        if info[q] == "quote":
            summary_idx = q
            break
    if summary_idx >= 0:
        between = all(info[b] == "blank" for b in range(h1_idx + 1, summary_idx))
        if h1_idx >= 0 and summary_idx > h1_idx and between and summary_idx < top_end:
            stats["hasSummary"] = True
            qt = re.sub(r"^\s*>\s?", "", lines[summary_idx]).strip()
            nxt = lines[summary_idx + 1] if summary_idx + 1 < len(lines) else ""
            next_q = bool(re.match(r"^\s*>\s*\S", nxt))
            if not qt and not next_q:
                add("warn", summary_idx + 1, "summary-empty", "The summary blockquote is empty. Write one or two sentences about the project.")
            elif len(qt) > 300:
                add("info", summary_idx + 1, "summary-long", "The summary is long (" + str(len(qt)) + " characters). Keep it to a short paragraph with the key facts.")
        else:
            add("warn", summary_idx + 1, "summary-position", 'A blockquote is here, but the summary should be a "> short summary" line right after the H1 title.')
    else:
        add("info", max(0, h1_idx) + 1, "summary-missing", 'No summary blockquote. It is optional, but a "> short summary" right after the title helps agents understand the rest of the file.')

    for bu, ln in enumerate(lines):
        bm = re.match(r"^\s*Base URL:\s*(\S+)\s*$", ln, re.I)
        if not bm or info[bu] == "code":
            continue
        if bu >= top_end:
            add("warn", bu + 1, "base-position", 'The "Base URL:" line must be in the top section, before the first ## heading.')
            continue
        if stats["baseUrl"]:
            add("warn", bu + 1, "base-duplicate", 'More than one "Base URL:" line. Keep only one.')
            continue
        bv = bm.group(1)
        if not re.match(r"^https?://[^\s]+$", bv, re.I):
            add("error", bu + 1, "base-invalid", 'The Base URL "' + bv + '" is not a full http(s) URL.')
            continue
        if not bv.endswith("/"):
            add("warn", bu + 1, "base-slash", "Add a trailing slash to the Base URL. Parsers add one anyway, but writing it avoids surprises with the last path part.")
        if re.match(r"^http:", bv, re.I):
            add("warn", bu + 1, "base-http", "The Base URL uses http://. Use https:// if your site supports it.")
        stats["baseUrl"] = bv if bv.endswith("/") else bv + "/"

    for h in range(len(lines)):
        if info[h] == "h2bad":
            add("warn", h + 1, "h2-space", "Put a space after ## in the section heading.")
        if info[h] == "setext":
            add("warn", h + 1, "setext", "This looks like an underlined (Setext) heading. Use # or ## headings so parsers can find sections.")
        if re.search(r"[ \t]+$", lines[h]) and lines[h].strip():
            add("info", h + 1, "trailing-space", "Trailing spaces at the end of the line.")
        if info[h] == "html" and h == first_content:
            add("error", h + 1, "html", "This looks like an HTML page, not an llms.txt Markdown file. Save the Markdown itself as /llms.txt.")
        if "\t" in lines[h] and re.match(r"^\t+[-*+]", lines[h]):
            add("info", h + 1, "tab", "This list item is indented with a tab. Spaces are safer.")

    sections: list[dict] = []
    for x in range(len(lines)):
        if info[x] in ("h2", "h2bad"):
            cur = {"title": re.sub(r"^##\s*", "", lines[x].strip()).strip(), "line": x + 1, "links": [], "items": 0, "start": x}
            sections.append(cur)
            if not cur["title"]:
                add("warn", x + 1, "h2-empty", "This section heading has no name.")
        if info[x] not in ("code", "blank", "setext"):
            for u in unclosed_issues(lines[x]):
                what = ("A backtick code span is not closed." if u == "backtick"
                        else "A [ opening bracket is never closed." if u == "bracket"
                        else "A link's ( opening parenthesis is never closed.")
                add("error", x + 1, "unclosed", what)
            if re.search(r"\]\s+\(", mask_code(lines[x])) and re.search(r"\[[^\]]*\]\s+\(", mask_code(lines[x])):
                add("warn", x + 1, "link-space", "There is a space between ] and ( in a link, so Markdown will not read it as a link.")
    stats["h2"] = len(sections)

    sec_of, cs = [], None
    for y in range(len(lines)):
        if info[y] in ("h2", "h2bad"):
            cs = next(s for s in sections if s["start"] == y)
        sec_of.append(cs)

    seen: dict[str, int] = {}
    total_links = 0

    def scan_links(idx, section):
        nonlocal total_links
        ln = lines[idx]
        is_item = info[idx] == "item" and not re.match(r"^\s", ln)
        nested = info[idx] == "item" and bool(re.match(r"^\s", ln))
        body = re.sub(r"^\s*([-*+]|\d+[.)])\s+", "", ln) if (is_item or nested) else ln
        if is_item and section and re.match(r"^\s*[*+]\s", ln):
            add("info", idx + 1, "bullet", 'Use "-" for list bullets in file lists; it is the form the spec examples use.')
        if is_item and section and re.match(r"^\s*\d+[.)]\s", ln):
            add("info", idx + 1, "bullet", 'Numbered lists work, but the spec examples use "-" bullets for file lists.')
        masked = mask_code(body)
        line_links = []
        for m in LINK_RX.finditer(masked):
            line_links.append({"text": body[m.start() + 1:m.start() + 1 + len(m.group(1))], "url": m.group(2),
                               "index": m.start(), "end": m.end()})
        if is_item and section:
            section["items"] += 1
            if not line_links:
                if not re.search(r"\]\s+\(", body):
                    if re.match(r"^<?https?://\S+>?$", body.strip()):
                        add("warn", idx + 1, "bare-link", "This list item is a bare URL. Write it as a Markdown link: - [Page name](" + re.sub(r"[<>]", "", body.strip()) + "): short description.")
                    elif not unclosed_issues(body):
                        add("info", idx + 1, "item-nolink", "This list item has no Markdown link. File list items look like - [Title](https://example.com/page.md): short description.")
            else:
                first = line_links[0]
                if body[:first["index"]].strip():
                    add("warn", idx + 1, "item-format", "Start the list item with the link: - [Title](url): description.")
                if not first["text"].strip():
                    add("warn", idx + 1, "link-notext", "The link has no title text. Give it a clear name in the [ ] brackets.")
                rest = body[first["end"]:].strip()
                if not rest:
                    add("info", idx + 1, "no-description", 'No description after this link. A short note after ": " helps agents pick the right page.')
                elif not re.match(r"^[:\-\u2013\u2014]", rest):
                    add("info", idx + 1, "desc-colon", "Put a colon between the link and its description: - [Title](url): description.")
        elif section and info[idx] == "bareurl":
            add("warn", idx + 1, "bare-link", "Bare URL in a section. Write it as a list item: - [Page name](" + re.sub(r"[<>]", "", ln.strip()) + ").")
        for lk in line_links:
            total_links += 1
            if section:
                section["links"].append(lk["url"])
            cls = classify_url(lk["url"], stats["baseUrl"])
            k = cls["kind"]
            if k == "empty":
                add("error", idx + 1, "url-empty", 'The link "' + lk["text"] + '" has an empty URL.')
            elif k == "bad":
                add("error", idx + 1, "url-bad", 'The URL "' + lk["url"] + '" is not a valid URL.')
            elif k == "scheme":
                if cls["scheme"] in ("javascript", "data", "vbscript"):
                    add("error", idx + 1, "url-scheme", "The link uses the " + cls["scheme"] + ": scheme, which agents will not follow and which can be unsafe.")
                elif cls["scheme"] != "mailto":
                    add("warn", idx + 1, "url-scheme", "The link uses the " + cls["scheme"] + ": scheme. Use an https:// URL.")
            elif k == "protocol-relative":
                add("warn", idx + 1, "url-protocol-relative", 'The URL "' + lk["url"] + '" starts with //. Write the full https:// URL.')
            elif k == "http":
                add("warn", idx + 1, "url-http", 'The link "' + lk["url"] + '" uses http://. Use https:// so agents get the secure page.')
            elif k == "relative":
                if stats["baseUrl"] and cls["resolved"]:
                    pass  # resolves fine against the Base URL
                else:
                    add("info", idx + 1, "url-relative", 'Relative link "' + lk["url"] + '". Since v2.1 this is allowed: it resolves against the address the file was fetched from. It breaks when the file is pasted into a prompt or read from a mirror, so add a "Base URL: https://yoursite.com/" line or use full URLs.')
            if k != "empty":
                key = (cls.get("resolved") or lk["url"])
                key = re.sub(r"/$", "", key).lower()
                if key in seen:
                    add("warn", idx + 1, "duplicate", 'Duplicate link: "' + lk["url"] + '" was already listed on line ' + str(seen[key]) + ".")
                else:
                    seen[key] = idx + 1

    for z in range(len(lines)):
        if info[z] in ("code", "blank", "setext"):
            continue
        if re.match(r"^ {4,}\S", lines[z]) and info[z] != "item":
            continue
        if re.match(r"^h[12]", info[z]):
            continue
        if not sec_of[z] and info[z] not in ("text", "item", "quote", "h3", "bareurl"):
            continue
        scan_links(z, sec_of[z])
    stats["links"] = total_links

    for s in sections:
        stats["sections"].append({"title": s["title"], "line": s["line"], "links": len(s["links"])})
        if not s["links"]:
            add("info", s["line"], "section-empty", 'The section "' + s["title"] + '" has no links. Add a file list, or remove the heading.')
        if s["title"].lower() == "optional":
            add("info", s["line"], "optional-legacy", 'An "Optional" section is still allowed. Since llms.txt v2 it no longer tells tools what to skip; it is just a convention for secondary links. A descriptive heading works too.')
            if s is not sections[-1]:
                add("info", s["line"], "optional-position", 'The "Optional" section is usually placed last, so the main links come first.')
    if not sections:
        add("info", 0, "no-sections", "No ## sections. That is allowed (only the H1 is required), but links grouped under ## headings are what make llms.txt useful.")
    if total_links == 0:
        add("warn", 0, "no-links", "No Markdown links found. Agents read llms.txt to find links to follow.")
    if nbytes > LARGE_BYTES:
        add("warn", 0, "size", "The file is " + str(round(nbytes / 1024)) + " KB. llms.txt should be a short curated index; move long content behind the links.")
    if tokens > LARGE_TOKENS:
        add("warn", 0, "tokens", "About " + f"{tokens:,}" + " tokens. That uses a big part of many context windows; keep llms.txt short.")

    def has_bad(rules):
        return any(i["rule"] in rules for i in issues)

    passes = []
    if len(h1_lines) == 1 and not has_bad(["h1-position", "h1-empty"]):
        passes.append("Exactly one H1 title, at the top.")
    if stats["hasSummary"]:
        passes.append("A summary blockquote follows the title.")
    if stats["baseUrl"]:
        passes.append("Base URL line found: " + stats["baseUrl"])
    if sections:
        passes.append(str(len(sections)) + " ## section" + ("s" if len(sections) > 1 else "") + ".")
    if total_links and not has_bad(["url-bad", "url-empty", "url-scheme"]):
        passes.append(str(total_links) + " link" + ("s" if total_links > 1 else "") + " found, all readable as URLs.")
    if total_links and not has_bad(["duplicate"]):
        passes.append("No duplicate links.")
    if not has_bad(["unclosed", "fence"]):
        passes.append("Brackets, parentheses and code fences are balanced.")
    if nbytes <= LARGE_BYTES:
        passes.append("File size is fine (" + f"{nbytes:,}" + " bytes).")
    return finish(issues, stats, None, passes)


def finish(issues, stats, forced, passes):
    errs = sum(1 for i in issues if i["level"] == "error")
    warns = sum(1 for i in issues if i["level"] == "warn")
    infos = sum(1 for i in issues if i["level"] == "info")
    if forced == 0:
        score = 0
    else:
        score = 100 - min(60, errs * 20) - min(30, warns * 5) - min(10, infos)
        if errs > 0:
            score = min(score, 79)
        score = max(0, min(100, score))
    order = {"error": 0, "warn": 1, "info": 2}
    checklist = sorted(issues, key=lambda i: (i["line"], order[i["level"]]))
    grade = ("Ready" if score >= 90 else "Good, small fixes help" if score >= 70
             else "Needs work" if score >= 40 else "Not valid yet")
    return {"score": score, "grade": grade, "errors": errs, "warnings": warns, "infos": infos,
            "issues": checklist, "passes": passes, "stats": stats}


def read_input(src: str) -> str:
    if src == "-":
        return sys.stdin.read()
    if re.match(r"^https?://", src, re.I):
        req = urllib.request.Request(src, headers={"User-Agent": "llms-txt-validator/" + __version__ + " (+https://github.com/tidybytetools/agent-skills)"})
        with urllib.request.urlopen(req, timeout=20) as r:
            data = r.read(5 * 1024 * 1024)
        return data.decode("utf-8", errors="replace")
    with open(src, encoding="utf-8", errors="replace", newline="") as f:
        return f.read()


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Validate an llms.txt file (llmstxt.org proposal v2.1). Standard library only.")
    p.add_argument("file", help="llms.txt file, an http(s) URL, or - for stdin")
    p.add_argument("--json", action="store_true", help="print the full result as JSON")
    p.add_argument("--strict", action="store_true", help="exit 1 on warnings too")
    p.add_argument("--version", action="version", version=__version__)
    a = p.parse_args(argv)
    try:
        raw = read_input(a.file)
    except OSError as e:
        print("error: cannot read " + a.file + ": " + str(getattr(e, "reason", e)), file=sys.stderr)
        return 2
    res = validate(raw)
    if a.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print("llms.txt check: " + a.file)
        print("Score: " + str(res["score"]) + "/100 (" + res["grade"] + ")")
        print("Errors: " + str(res["errors"]) + "   Warnings: " + str(res["warnings"]) + "   Info: " + str(res["infos"]))
        labels = {"error": "ERROR", "warn": "WARN ", "info": "INFO "}
        for i in res["issues"]:
            where = ("line " + str(i["line"])) if i["line"] else "file"
            print("  " + labels[i["level"]] + "  " + where + "  [" + i["rule"] + "] " + i["message"])
        if res["passes"]:
            print("Passed:")
            for s in res["passes"]:
                print("  OK  " + s)
    if res["errors"] or (a.strict and res["warnings"]):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
