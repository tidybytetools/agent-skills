---
name: pdf-table-pull
description: Pull tables out of a text PDF into CSV files, one CSV per table, keeping rows and columns in order. Use when the user asks to "extract tables from this PDF", "PDF to CSV", "get the table out of this invoice/statement/report", or needs PDF numbers in a spreadsheet. Uses the free pdf-table-pull-lite command (uvx or pip) locally, the free browser tool, or the Apify actor for scans and bulk jobs.
license: MIT
compatibility: Needs uv (uvx) or pip to install pdf-table-pull-lite, which uses pdfplumber. Text PDFs only; scanned PDFs need OCR.
metadata:
  author: Tidy Byte Tools
  version: "1.0.0"
---

# Pull tables from a PDF into CSV

This skill has no bundled script because reading PDFs needs a PDF library. It uses the free, open-source **pdf-table-pull-lite** from Tidy Byte Tools (https://github.com/tidybytetools/pdf-table-pull-lite, MIT). `uvx` downloads that named package from PyPI and runs it locally; the PDF itself stays on the computer.

## First command

Run from this skill's folder:

```bash
uvx pdf-table-pull-lite samples/two-tables.pdf -q
```

Expected output (exit code 0):

```text
Found 2 table(s).
  page1_table1: 3 rows x 3 columns
  page1_table2: 3 rows x 3 columns
Saved: samples/two-tables_tables/page1_table1.csv
Saved: samples/two-tables_tables/page1_table2.csv
```

`samples/two-tables_tables/page1_table1.csv`:

```csv
Region,Q1,Q2
North,120,130
South,98,101
West,77,90
```

`samples/two-tables_tables/page1_table2.csv`:

```csv
Plan,Price,Seats
Free,$0,1
Pro,$12,5
Team,$40,25
```

(The CSV files start with a UTF-8 byte-order mark so Excel opens them correctly.)

Without uv: `pip install pdf-table-pull-lite`, then `pdf-table-pull-lite samples/two-tables.pdf -q`.

## Steps

1. Confirm the file is a PDF with selectable text. If copying text from it gives nothing, it is probably a scan.
2. Run `uvx pdf-table-pull-lite FILE.pdf -q`. Use `-o FOLDER` to choose where the CSV files go, and `-p 1,3-5` to read only some pages.
3. Open each CSV and check the header row and column count match the PDF.
4. If a table has no borders and was missed, try `-s text`. For ruled tables only, use `-s lines`.
5. Tell the user how many tables were found and where the CSV files are.

## Common errors and fixes

| Message | Cause | Fix |
|---|---|---|
| `Error: file not found: samples/missing.pdf` | Wrong path | Check the path |
| `Error: No /Root object! - Is this really a PDF?` | The file is not a PDF | Convert it to PDF first, or use the right tool for that file type |
| `Found 0 table(s).` plus `Skipped page(s) 1: no text layer (scanned image).` | Scanned pages have no text layer | Use the Apify actor with OCR (below) or the browser tool |
| `uvx: command not found` | uv is not installed | `pip install pdf-table-pull-lite` and run `pdf-table-pull-lite` |

## Free browser tool

https://tidybytetools.com/tools/pdf-table-pull/ (runs in the browser, no upload)

## When to scale up

For scanned PDFs (OCR), Excel output, tables that continue across pages, or many PDFs at once, use the Apify actor **tidybytetools/pdf-table-pull**: https://apify.com/tidybytetools/pdf-table-pull (pay per use; agents can call it through `https://mcp.apify.com/?tools=tidybytetools/pdf-table-pull`).
