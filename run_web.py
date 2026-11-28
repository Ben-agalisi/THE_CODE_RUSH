"""Build or serve the browser game with the missing BrowserFS asset fixed."""

import subprocess
import sys
import urllib.request
from pathlib import Path

from pygbag.app import DEFAULT_CDN


_BROWSERFS_TAG = '<script src="{{cookiecutter.cdn}}/browserfs.min.js"></script>'
_BROWSERFS_URL = "https://cdnjs.cloudflare.com/ajax/libs/BrowserFS/2.0.0/browserfs.min.js"


def main() -> None:
    template_url = f"{DEFAULT_CDN.rstrip('/')}/default.tmpl"
    with urllib.request.urlopen(template_url, timeout=30) as response:
        template = response.read().decode("utf-8")

    if template.count(_BROWSERFS_TAG) != 1:
        raise RuntimeError(f"Unexpected Pygbag template at {template_url}: BrowserFS script tag not found once")

    cache_dir = Path("build") / "web-cache"
    cache_dir.mkdir(parents=True, exist_ok=True)
    template_path = cache_dir / "code-rush.tmpl"
    template_path.write_text(
        template.replace(_BROWSERFS_TAG, f'<script src="{_BROWSERFS_URL}"></script>'),
        encoding="utf-8",
    )

    command = [
        sys.executable,
        "-m",
        "pygbag",
        "--template",
        str(template_path.resolve()),
        *sys.argv[1:],
        "main.py",
    ]
    subprocess.run(command, check=True)


if __name__ == "__main__":
    main()
