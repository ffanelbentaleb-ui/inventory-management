#!/usr/bin/env python3
"""Inventory spacing, gap and radius values across .vue/.css/.scss files.

Usage: python spacing_audit.py <src-dir> [--details]

Prints, for padding/margin/gap and border-radius, how often each literal value is
used, flags values off the 4px grid, and counts var(--...) token usage so you can
compare before/after a redesign.
"""
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

PROPS = re.compile(
    r"(?P<prop>padding(?:-[a-z]+)?|margin(?:-[a-z]+)?|gap|row-gap|column-gap|border-radius)"
    r"\s*:\s*(?P<val>[^;}{]+)",
    re.I,
)
LENGTH = re.compile(r"(-?\d*\.?\d+)(px|rem|em)\b")
VAR = re.compile(r"var\(--[\w-]+")


def to_px(num: float, unit: str) -> float:
    return num if unit == "px" else num * 16


def style_blocks(text: str, suffix: str) -> str:
    if suffix != ".vue":
        return text
    return "\n".join(re.findall(r"<style[^>]*>(.*?)</style>", text, re.S))


def main() -> None:
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    root = Path(sys.argv[1])
    details = "--details" in sys.argv
    spacing, radius = Counter(), Counter()
    where = defaultdict(set)
    tokens = Counter()
    files = [p for p in root.rglob("*") if p.suffix in {".vue", ".css", ".scss"} and "node_modules" not in p.parts]

    for path in files:
        css = style_blocks(path.read_text(encoding="utf-8", errors="ignore"), path.suffix)
        for m in PROPS.finditer(css):
            prop, val = m.group("prop").lower(), m.group("val")
            tokens["var() in " + ("radius" if "radius" in prop else "spacing")] += len(VAR.findall(val))
            bucket = radius if "radius" in prop else spacing
            for num, unit in LENGTH.findall(val):
                px = to_px(abs(float(num)), unit)
                if px == 0:
                    continue
                key = f"{num}{unit}"
                bucket[(px, key)] += 1
                where[key].add(path.relative_to(root).as_posix())

    def report(title: str, counter: Counter) -> None:
        print(f"\n## {title}: {sum(counter.values())} literal values, {len({k[1] for k in counter})} distinct")
        for (px, key), n in sorted(counter.items()):
            flag = "" if px % 4 == 0 or px in (1, 2) or px >= 999 else "  <- off 4px grid"
            line = f"  {key:>9} ({px:g}px) x{n}{flag}"
            if details:
                line += "  [" + ", ".join(sorted(where[key])) + "]"
            print(line)

    print(f"# Spacing audit: {len(files)} files under {root}")
    report("padding / margin / gap", spacing)
    report("border-radius", radius)
    print("\n## Token usage")
    for k, n in tokens.items():
        print(f"  {k}: {n}")


if __name__ == "__main__":
    main()
