#!/usr/bin/env python3
"""Index Markdown files into the configured tenant's knowledge base."""

from __future__ import annotations

import argparse
import re
from pathlib import Path

from knowledge.service import ingest_document


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tenant-id", required=True, help="Tenant that owns these documents")
    parser.add_argument("--source", required=True, help="Markdown file or folder of Markdown files")
    args = parser.parse_args()
    source = Path(args.source)
    files = [source] if source.is_file() else sorted(source.rglob("*.md"))
    if not files:
        parser.error("--source must point to a Markdown file or a folder containing Markdown files")

    for path in files:
        content = path.read_text(encoding="utf-8")
        heading = re.search(r"^#\s+(.+?)\s*$", content, re.MULTILINE)
        result = ingest_document(
            tenant_id=args.tenant_id,
            source_id=path.stem,
            title=heading.group(1) if heading else path.stem,
            content=content,
            metadata={"filename": path.name},
        )
        print(f"Indexed {path}: {result['chunks_indexed']} chunks")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
