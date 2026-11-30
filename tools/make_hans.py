#!/usr/bin/env python3
"""Build the simplified-character edition (简化字版) of the plates from quadrature_plates.tex.

    pip install opencc
    python3 tools/make_hans.py            # → quadrature_plates_hans.pdf

Only Han characters are rewritten (OpenCC t2s, plus a few variant forms OpenCC leaves alone);
coordinates and layout are untouched, so every sheet keeps its page number.
The CJK font is switched to the SC cut of Noto Serif CJK.
"""
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import opencc

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "quadrature_plates.tex"
OUT = ROOT / "quadrature_plates_hans.pdf"

# variant forms outside the simplified standard that OpenCC does not map
EXTRA = {"乗": "乘", "緫": "总", "垜": "垛", "筭": "算", "疎": "疏"}


def to_hans(text: str) -> str:
    cc = opencc.OpenCC("t2s")
    text = "".join(EXTRA.get(ch, ch) for ch in text)
    # convert runs of non-ASCII only, leaving TeX markup alone
    return re.sub(r"[^\x00-\x7f]+", lambda m: cc.convert(m.group(0)), text)


def main() -> int:
    tex = to_hans(SRC.read_text(encoding="utf-8"))
    tex = re.sub(r"\\IfFontExistsTF\{Noto Serif CJK KR\}\{\\setCJKmainfont\{Noto Serif CJK KR\}\}\{\\setCJKmainfont\{NanumMyeongjo\}\}",
                 r"\\IfFontExistsTF{Noto Serif CJK SC}{\\setCJKmainfont{Noto Serif CJK SC}}{\\setCJKmainfont{Noto Serif CJK KR}}", tex)
    engine = shutil.which("xelatex")
    if not engine:
        print("xelatex not found", file=sys.stderr)
        return 1
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "plates_hans.tex"
        p.write_text(tex, encoding="utf-8")
        r = subprocess.run([engine, "-interaction=nonstopmode", "-halt-on-error", p.name], cwd=d,
                           capture_output=True, text=True)
        if r.returncode != 0:
            print(r.stdout[-3000:], file=sys.stderr)
            return r.returncode
        shutil.copy(Path(d) / "plates_hans.pdf", OUT)
    print(f"wrote {OUT.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
