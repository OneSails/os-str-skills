#!/usr/bin/env python3
"""Render one proposed ADR without rewriting any existing decision."""
import argparse
import re
import sys
from datetime import date

from check_docs import DECISIONS, DOCS, safe, text


def create(title):
    if "\n" in title or "\r" in title:
        raise ValueError("标题须为单行")
    slug = re.sub(r"[\s/\\-]+", "-", title).strip("-")
    if not slug:
        raise ValueError("标题转换后的文件名为空")
    template = text(DOCS / "templates/ADR模板.md")
    safe(DECISIONS).mkdir(parents=True, exist_ok=True)
    lock = DECISIONS / ".new-adr.lock"
    with lock.open("x"):
        try:
            numbers = [int(m[1]) for p in DECISIONS.glob("*.md") if (m := re.match(r"^([0-9]+)-", p.name))]
            number = max(numbers, default=0) + 1
            if number > 9999 or len(set(numbers)) != len(numbers):
                raise ValueError("ADR 序号溢出或已有重复")
            key = f"{number:04d}"
            for pattern, value in [
                (r"^adr:.*$", f'adr: "{key}"'),
                (r"^status:.*$", "status: proposed"),
                (r"^date:.*$", f"date: {date.today()}"),
                (r"^# ADR-NNNN[:：].*$", f"# ADR-{key}：{title.strip()}"),
            ]:
                template, count = re.subn(pattern, lambda _: value, template, flags=re.M)
                if count != 1:
                    raise ValueError(f"ADR 模板缺失或重复 {pattern}")
            target = DECISIONS / f"{key}-{slug}.md"
            with target.open("x", encoding="utf-8") as output:
                output.write(template)
            return target
        finally:
            lock.unlink()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("title")
    try:
        print("Created", create(parser.parse_args().title))
    except (OSError, ValueError) as exc:
        sys.exit(f"docs:new-adr: {exc}")
