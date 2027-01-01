# /// script
# requires-python = ">=3.10"
# dependencies = ["markdown-it-py", "pillow"]
# ///
"""Validate Transcript.md and its linked files offline using MarkdownIt and Pillow.

Tests cover local links, broken assets, and ZIP revisions. Only Markdown links
and images count toward coverage. ZIP-only deliverables are advisory.
"""

import argparse
from collections import Counter
from pathlib import Path
from urllib.parse import unquote, urlsplit
from zipfile import ZipFile

from markdown_it import MarkdownIt
from PIL import Image


def matches_member(archive, member, path):
    if path.stat().st_size != member.file_size:
        return False
    with archive.open(member) as source, path.open("rb") as local:
        while chunk := source.read(1024 * 1024):
            if chunk != local.read(len(chunk)):
                return False
    return True


def check(root):
    transcript = root / "Transcript.md"
    text = transcript.read_text()
    errors = []
    targets = set()
    if "**Check source**" in text:
        errors.append("Review outstanding capture notes")
    tokens = MarkdownIt().enable("table").parse(text)
    for block in tokens:
        for token in block.children or []:
            if token.type not in ("link_open", "image"):
                continue
            ref = token.attrGet("src" if token.type == "image" else "href")
            if ref.startswith("#"):
                continue
            url = urlsplit(ref)
            if url.scheme in ("https", "http", "mailto") and token.type == "link_open":
                if "/backend-api/" not in url.path and "sig=" not in url.query:
                    continue
            rel = Path(unquote(url.path))
            if url.scheme or url.netloc or rel.is_absolute() or ".." in rel.parts:
                errors.append(f"Nonportable link at line {block.map[0] + 1}")
                continue
            path = root / rel
            if not path.resolve().is_relative_to(root) or not path.is_file():
                errors.append(f"Missing or outside archive: {rel}")
                continue
            targets.add(path)
    if not text.strip():
        errors.append("Empty transcript")
    formats = Counter()
    for path in sorted(root.rglob("*")):
        if path == transcript or path.name == ".DS_Store":
            continue
        rel = path.relative_to(root)
        if path.is_symlink():
            errors.append(f"Symlink: {rel}")
            continue
        if not path.is_file():
            continue
        ext = path.suffix.lower()
        formats[ext] += 1
        if path not in targets:
            errors.append(f"Unlinked file: {rel}")
        try:
            if not path.stat().st_size:
                errors.append(f"Empty file: {rel}")
            elif ext in {".png", ".webp", ".jpg", ".jpeg", ".gif", ".avif", ".bmp", ".tiff"}:
                with Image.open(path) as im:
                    im.load()
            elif ext == ".zip":
                with ZipFile(path) as z:
                    if z.testzip() is not None:
                        errors.append(f"ZIP integrity failure: {rel}")
                    linked = [p for p in targets if p.is_relative_to(path.parent)]
                    extra = [
                        m.filename
                        for m in z.infolist()
                        if not m.is_dir()
                        and not any(
                            p.name == Path(m.filename).name and matches_member(z, m, p)
                            for p in linked
                        )
                    ]
                    if extra:
                        print(
                            f"Review {rel} for missing or changed files ({len(extra)}). "
                            f"First few {extra[:6]}"
                        )
        except Exception as exc:
            errors.append(f"{rel}: {exc}")
    print(f"{len(targets)} linked files. Inventory {dict(formats)}")
    if errors:
        raise SystemExit("\n".join(errors))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("directory", type=Path)
    check(cli.parse_args().directory.resolve())
