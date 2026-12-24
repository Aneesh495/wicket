"""Give every published asset one content-derived URL version.

GitHub Pages caches files independently for ten minutes. A new HTML document
can otherwise combine with old JavaScript, CSS, or JSON in a returning browser.
"""

from __future__ import annotations

import argparse
from collections import Counter
from hashlib import sha256
from pathlib import Path
import re
import stat
import tempfile


ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "docs"
HTML = SITE / "index.html"
ASSET_REFERENCE = re.compile(
    r"""(\s(?:src|href)=)(["'])(\./(?:styles\.css|app\.js|vendor/echarts\.min\.js))"""
    r"(?:\?v=[0-9a-f]+)?\2"
)
HTML_BUILD = re.compile(r'<html lang="en"(?: data-build="[0-9a-f]+")?>')


def build_version() -> str:
    files = [
        SITE / "app.js",
        SITE / "styles.css",
        SITE / "vendor" / "echarts.min.js",
        *sorted((SITE / "data").rglob("*.json")),
    ]
    digest = sha256()
    for path in files:
        digest.update(path.relative_to(SITE).as_posix().encode())
        digest.update(b"\0")
        digest.update(path.read_bytes())
    return digest.hexdigest()[:16]


def expected_html(html: str, version: str) -> str:
    # Comments are inert: do not let a commented-out root or reference satisfy
    # or invalidate the contract (or rewrite an example inside a comment).
    parts = re.split(r"(<!--.*?(?:-->|\Z))", html, flags=re.DOTALL)
    count = 0
    for i in range(0, len(parts), 2):
        parts[i], roots = HTML_BUILD.subn(f'<html lang="en" data-build="{version}">', parts[i])
        count += roots
    if count != 1:
        raise ValueError("Expected one HTML root")
    expected = Counter(("./styles.css", "./app.js", "./vendor/echarts.min.js"))
    found = Counter(match.group(3) for part in parts[::2] for match in ASSET_REFERENCE.finditer(part))
    if found != expected:
        raise ValueError(f"Expected one reference to each frontend asset, found {dict(found)}")
    for i in range(0, len(parts), 2):
        parts[i] = ASSET_REFERENCE.sub(
            lambda match: f"{match.group(1)}{match.group(2)}{match.group(3)}?v={version}{match.group(2)}",
            parts[i],
        )
    return "".join(parts)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Fail if HTML is stale")
    args = parser.parse_args()
    version = build_version()
    original = HTML.read_text()
    updated = expected_html(original, version)
    if args.check:
        if updated != original:
            raise SystemExit("Site asset version is stale. Run make assets.")
    elif updated != original:
        with tempfile.TemporaryDirectory(prefix=".wicket-index-", dir=HTML.parent) as directory:
            temporary = Path(directory) / HTML.name
            temporary.write_text(updated)
            temporary.chmod(stat.S_IMODE(HTML.stat().st_mode))
            temporary.replace(HTML)
    print(f"Site asset version: {version}")


if __name__ == "__main__":
    main()
