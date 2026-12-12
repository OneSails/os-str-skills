#!/usr/bin/env python3
"""Move exactly one reviewed and confirmed source. No archive searches or overwrites."""
import argparse
import hashlib
import json
import os
import re
import sys
from datetime import date
from pathlib import Path

sys.dont_write_bytecode = True
from check_docs import BUILDS, DECISIONS, DOCS, STANDARD, PROTECTED, document, local_links, safe, work_item


def verified_target(path, section, fingerprint):
    target = Path(path)
    if (target.suffix != ".md" or len(target.parts) < 3 or target.parts[0] != "docs"
            or target.parts[1] not in STANDARD.keys() - PROTECTED.keys() - {"80-dev"}
            or BUILDS in target.parents or target.name == "README.md"
            or (target.parts[1] == "50-planning" and target.name not in {"路线图.md", "变更记录.md"})):
        raise ValueError(f"非法事实目标 {target}")
    if hashlib.sha256(safe(target).read_bytes()).hexdigest() != fingerprint:
        raise ValueError(f"复核后目标已变 {target}")
    adr = target.parent == DECISIONS
    fields, lines = document(target, ("status", "adr", "date") if adr else None)
    if fields["status"] != ("accepted" if adr else "current"):
        raise ValueError(f"{target} 必须为已核实现行文档或已接受 ADR")
    positions = [i for i, line in enumerate(lines) if re.fullmatch(r"#{2,6}\s+" + re.escape(section), line.strip())]
    if len(positions) != 1:
        raise ValueError(f"{target} 找不到唯一章节 {section}")
    index = positions[0]
    level = len(lines[index].strip().split()[0])
    for line in lines[index+1:]:
        if re.match(r"^#{1,%d}\s+" % level, line.strip()):
            break
        if line.strip() and not line.lstrip().startswith(("#", "<!--")):
            return target
    raise ValueError(f"{target} 章节缺少正文 {section}")


def check_targets(targets):
    for target, _, fingerprint in targets:
        if hashlib.sha256(safe(target).read_bytes()).hexdigest() != fingerprint:
            raise ValueError(f"复核后目标已变 {target}")


def archive(args):
    path = args.source
    item = work_item(path)
    if not item["eligible"] or item["sha256"] != args.sha256:
        raise ValueError("未到期或源文件已变，保留原位")
    today = date.today()
    destination = DOCS / "99-archive" / today.strftime("%Y/%m") / path.name
    if args.destination != destination:
        raise ValueError(f"归档位置与当前月份不符，请复核清单 {destination}")
    if not args.evidence.strip() or "\n" in args.evidence:
        raise ValueError("请提供可复核的单行验收或取消证据")
    verified = [(verified_target(*entry), *entry[1:]) for entry in args.target or []]
    for source, target, _ in local_links():
        if source != path and (target == path or (target.name.casefold() == path.name.casefold()
                and target.is_file() and target.samefile(path))):
            raise ValueError(f"仍有活跃引用，请先复核 {source}")
    if safe(destination).exists():
        raise ValueError("归档同名，跳过")
    content = safe(path).read_bytes()
    if hashlib.sha256(content).hexdigest() != args.sha256:
        raise ValueError("确认后源文件已变化")
    raw = content.decode("utf-8-sig")
    newline = "\r\n" if raw.startswith("---\r\n") else "\n"
    header, sep, body = raw.partition(newline + "---" + newline)
    if "列正向、边界和异常场景的预期、实际结果与证据。" in body:
        raise ValueError("验收结果仍为模板提示，请先复核工作记录")
    if not sep or re.search(r"^(?:archived-at|source-path|superseded-by|verified-targets|archive-evidence):", header, re.M):
        raise ValueError("元数据格式异常或已归档，保留原位")
    header = re.sub(r"^status:[^\r\n]*", "status: historical", header, flags=re.M)
    targets = json.dumps(list(dict.fromkeys(str(x[0]) for x in verified)), ensure_ascii=False)
    details = json.dumps([{"path": str(p), "section": title, "sha256": sha}
                          for p, title, sha in verified], ensure_ascii=False)
    header += newline.join(("", f"archived-at: {today}", "source-path: " + json.dumps(str(path), ensure_ascii=False),
                            f"superseded-by: {targets}", f"verified-targets: {details}",
                            "archive-evidence: " + json.dumps(args.evidence, ensure_ascii=False)))
    payload = (header + sep + body).encode("utf-8")
    check_targets(verified)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("xb") as out:
        out.write(payload)
        out.flush()
        os.fsync(out.fileno())
    if destination.read_bytes() != payload or safe(path).read_bytes() != content:
        raise ValueError("归档后校验冲突，保留源文件，需人工复核")
    check_targets(verified)
    path.unlink()
    print(f"archived: {destination}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--confirmed", required=True, action="store_true", help="only after explicit approval of this list")
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--sha256", required=True)
    parser.add_argument("--destination", type=Path, required=True)
    parser.add_argument("--evidence", required=True, help="verified acceptance or cancellation reference")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--target", nargs=3, metavar=("FILE", "SECTION", "SHA256"), action="append")
    mode.add_argument("--only", action="store_true")
    try:
        archive(parser.parse_args())
    except (OSError, ValueError) as exc:
        sys.exit(f"docs:archive: {exc}")
