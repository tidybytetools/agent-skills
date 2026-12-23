#!/usr/bin/env python3
"""Run the vendored mcp-tool-lint package (MIT, https://github.com/tidybytetools/mcp-tool-lint).

Usage: python3 lint_mcp_tools.py FILE [--format json|sarif] [--strict]
The package folder mcp_tool_lint/ sits next to this file. Standard library only.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from mcp_tool_lint.cli import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
