"""Entry point: writes entry.png (1024x1024) for news-image-20261125.

Output directory: MAKEFUN_OUTPUT_DIR, else /output, else out/.
Standard library only; deterministic output.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from frontpage import render_png_bytes


def output_dir():
    env = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if env:
        return env
    if os.path.isdir("/output"):
        return "/output"
    return "out"


def main():
    dest = output_dir()
    os.makedirs(dest, exist_ok=True)
    data = render_png_bytes()
    path = os.path.join(dest, "entry.png")
    with open(path, "wb") as fh:
        fh.write(data)
    print("wrote %s (%d bytes)" % (path, len(data)))


if __name__ == "__main__":
    main()
