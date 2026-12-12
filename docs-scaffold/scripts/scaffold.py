#!/usr/bin/env python3
"""Install missing skeletons only. Project-specific facts and runner edits stay with the skill."""
from __future__ import annotations

import argparse
import hashlib
import os
import tempfile
import re
import sys
from datetime import date
from pathlib import Path
from urllib.parse import quote

SKILL = Path(__file__).resolve().parents[1]
SCRIPTS = SKILL / "assets/scripts"
sys.dont_write_bytecode = True
sys.path.insert(0, str(SCRIPTS))
import check_docs as checks

TEMPLATES = (SKILL / "references/模板.md").read_text(encoding="utf-8")
TODAY = date.today().isoformat()
REFS = SKILL / "references"
TOPICS = dict(re.findall(r"^### ([^\n]+)\n(.*?)(?=^### |\Z)",
                         (REFS / "专题模板.md").read_text(encoding="utf-8"), re.M | re.S))
ARCH = checks.DOCS / "20-architecture"
ENGINEERING = checks.DOCS / "30-engineering"


def page(name, body, status="draft"):
    reviewed = "" if status == "draft" else f"last-reviewed: {TODAY}\n"
    return (f"---\nstatus: {status}\nowner: Dev Team\n{reviewed}---\n\n"
            f"# {name}\n\n{body.strip()}\n")


def short_name(name):
    if not re.fullmatch(r"[\w-]+", name) or not checks.HAN.search(name):
        raise ValueError(f"请提供中文短名 {name}")
    return name


def navigate(output, pages):
    overview = ARCH / "架构概览.md"
    for section, paths in pages.items():
        links = "".join(f"\n- [{p.stem}](./{p.relative_to(ARCH).as_posix()})" for p in paths)
        heading = "## " + section
        if links:
            output[overview] = output[overview].replace(heading + "\n", heading + "\n" + links + "\n\n", 1)


def topic_pages(result, modules, views, flows, concepts, practices, task):
    pages = {"分层与模块导航": [], "核心运行流程": [], "约束与取舍": []}
    for view in dict.fromkeys(views):
        path = ARCH / f"{view}.md"
        result[path] = page(view, TOPICS[view])
        pages["分层与模块导航"].append(path)
    if ARCH / "数据模型.md" in result:
        pages["分层与模块导航"].append(ARCH / "数据模型.md")
    for name in dict.fromkeys(modules):
        path = ARCH / "modules" / f"{short_name(name)}.md"
        result[path] = block("## 7. 可选模块文档").replace("{模块名}", name)
        pages["分层与模块导航"].append(path)
    for names, folder, kind, section in (
        (flows, ARCH / "flows", "关键流程", "核心运行流程"),
        (concepts, ARCH / "cross-cutting", "横切设计", "约束与取舍"),
        (practices, ENGINEERING / "practices", "工程实践", None),
    ):
        for name in dict.fromkeys(names):
            path = folder / f"{short_name(name)}.md"
            result[path] = page(name, TOPICS[kind])
            if section:
                pages[section].append(path)
    navigate(result, pages)
    if practices:
        result[ENGINEERING / "README.md"] += "\n\n## 工程实践\n" + "".join(
            f"- [{name}](./practices/{name}.md)\n" for name in dict.fromkeys(practices)
        )
    if task:
        name = short_name(task)
        result[checks.DOCS / "80-dev" / f"{TODAY}-{name}.md"] = block("### 80-dev 工作记录").replace("{主题}", name)


PROTECTED_SECTIONS = {
    "60-marketing": "受众与场景 / 价值与证据 / 渠道与版本",
    "70-research": "研究问题与来源 / 方案与证据 / 结论与局限",
}


def block(title):
    start = TEMPLATES.index("\n" + title + "\n")
    section = TEMPLATES[start + len(title) + 2:]
    match = re.match(r"(?:^(?!##|```)[^\n]*\n)*(`{3,})(?:markdown|text)\n(.*?)^\1$", section, re.M | re.S)
    if not match:
        raise ValueError(f"缺少模板 {title}")
    return match[2].replace(r"\`", "`").replace("last-reviewed: YYYY-MM-DD", "last-reviewed: " + TODAY)


def skeleton(directory, name):
    if directory not in PROTECTED_SECTIONS:
        return page(name, TOPICS[name])
    body = block("### 其余必选文件最小骨架（逐个建，替换 {占位}）").replace("{文件主题}", name)
    for index, heading in zip("一二三", PROTECTED_SECTIONS[directory].split(" / ")):
        body = body.replace("{目录内容格式的第" + index + "部分}", heading)
    return body


def prototype_index():
    rows = []
    for path in sorted(checks.DESIGN.iterdir()):
        if path.name.startswith("."):
            continue
        if checks.safe(path).is_dir() and checks.safe(path / "index.html").is_file():
            path = path / "index.html"
        target = quote(path.as_posix())
        rows.append(f"| [原型 {len(rows)+1}](../../{target}) | 待确认 | 验证中 | [页面清单](./页面清单.md) |")
    return block("## 8. 原型索引.md（条件文件）").replace("\n\n## 状态说明", "\n" + "\n".join(rows) + "\n\n## 状态说明")


def script_files():
    return {Path("scripts/docs") / p.name: p.read_text(encoding="utf-8")
            for p in sorted(SCRIPTS.iterdir()) if p.suffix in {".py", ".sh"}}


def files(mode, storage, modules, agent, views=(), flows=(), concepts=(), practices=(), task=None):
    agent = agent or checks.agent_enabled(mode)
    proto = checks.safe(checks.DESIGN).is_dir()
    result = {checks.PROFILE: mode + "\n"}
    for heading in ["AGENTS.md（canonical AI 指令源）", "CLAUDE.md（桥接）", "GEMINI.md（桥接）",
                    "README.md（给人）", ".env.example（只放占位值）", ".gitignore（补齐关键项）"]:
        result[Path(heading.split("（")[0])] = block("### " + heading).replace("{Project Name}", Path.cwd().name)
    result[Path("docs/README.md")] = block("## 2. docs/README.md 模板")
    for folder, names in checks.layout(mode).items():
        directory = checks.DOCS / folder
        result[directory / "README.md"] = block(f"### {folder}/README.md")
        for name in names:
            path = directory / f"{name}.md"
            if path not in (checks.CONSTRAINTS, checks.GUIDE):
                result[path] = skeleton(folder, name)
    for name in ("文档编写规范", "构建与发布"):
        content = (REFS / f"{name}.md").read_text(encoding="utf-8")
        result[ENGINEERING / f"{name}.md"] = page(name, content.partition("\n")[2], "current")
    result[checks.GUIDE] = block("### 30-engineering/AI编码指南.md（★ AI 编码指南）")
    result[checks.CONSTRAINTS] = block("### 00-context/硬约束.md（★ 最关键）")
    result[Path("docs/templates/ADR模板.md")] = block("## 5. docs/templates/ADR模板.md")
    result.update(script_files())
    if storage:
        result[Path("docs/20-architecture/数据模型.md")] = skeleton("20", "数据模型")
    topic_pages(result, modules, views, flows, concepts, practices, task)
    if proto:
        result[checks.INDEX] = prototype_index()
        readme = checks.INDEX.parent / "README.md"
        result[readme] = result[readme].replace("## 放什么\n", "## 放什么\n原型登记见 [原型索引](./原型索引.md)。\n")
    else:
        result[Path("AGENTS.md")] = re.sub(r"^- 原型文件.*\n", "", result[Path("AGENTS.md")], flags=re.M)
    if agent:
        policy = (SKILL / "references/智能体与确定性代码边界规范.md").read_text(encoding="utf-8")
        result[checks.POLICY] = re.sub("^last-reviewed: .*", "last-reviewed: " + TODAY, policy, count=1, flags=re.M)
        result[checks.MAP] = block("### 9.2 智能体决策清单.md")
        result[checks.REVIEW] = block("### 9.3 AI变更评审清单.md")
    else:
        for path in [Path("AGENTS.md"), Path("docs/README.md"), checks.CONSTRAINTS, checks.GUIDE]:
            body = re.sub(r"(?ms)^(?:## [^\n]*（条件：.*?\n)?<!-- generated-from: .*?<!-- /generated-from -->\n", "", result[path])
            result[path] = re.sub(r"(?m)^(?:\| 智能体相关变更|5\. 涉及智能体|- \[ \] (?:智能体路径|是否没有新增第二套|若改变智能体)).*\n", "", body)
    return result


# Only these unmodified scripts from the previous bundle can be replaced explicitly.
PREVIOUS = {
    "archive_record.py": "adfefcafb3c8958c4044847509a09ad095439c6e056105c13382e8d6a9ac703f",
    "build_record.py": "0a4c7569947a291c92ef4d63fed6c1e6fd88c10b8f0b2fe6095bcc66614dc349",
    "check_docs.py": "9a043836eafa93bd05ba0161684296cd02460417f068dee7d7729abac6d9bb85",
}


def script_plan(output, upgrade):
    scripts = {path: body for path, body in output.items() if path.parent == Path("scripts/docs")}
    changed = {}
    for path, body in scripts.items():
        if checks.safe(path).is_file():
            content = path.read_bytes()
            if content != body.encode():
                changed[path] = hashlib.sha256(content).hexdigest()
    if changed and (not upgrade or any(PREVIOUS.get(p.name) != sha for p, sha in changed.items())):
        names = ", ".join(str(p) for p in changed)
        message = f"脚本组存在版本差异 {names}。保留整组，比较 assets/scripts/ 后一起合并并验证各入口"
        if upgrade:
            raise ValueError(message)
        print(f"warning: {message}。原版可预览 --upgrade-scripts", file=sys.stderr)
        for path in scripts:
            del output[path]
    elif not upgrade:
        commands = ENGINEERING / "命令清单.md"
        output[commands] += (
            "| 文档检查 | `python3 scripts/docs/check_docs.py` | 项目根，只读 | docs:check passed | scripts/docs/check_docs.py |\n"
            "| AI 入口 | `python3 scripts/docs/check_docs.py --ai` | 项目根，只读 | ai:check passed | scripts/docs/check_docs.py |\n"
            "| 归档复核 | `python3 scripts/docs/check_docs.py --candidates` | 项目根，只读 | JSON 中 errors 为空 | scripts/docs/check_docs.py |\n"
        )
    return changed


def replace_script(path, body, expected):
    with tempfile.NamedTemporaryFile("w", dir=path.parent, encoding="utf-8", delete=False) as fp:
        tmp = Path(fp.name)
        fp.write(body)
    try:
        tmp.chmod(0o755)
        if hashlib.sha256(checks.safe(path).read_bytes()).hexdigest() != expected:
            raise ValueError(f"预检后脚本变化，请核对 {path}")
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", choices=checks.PROFILES)
    parser.add_argument("--agent", action="store_true", help="add agent docs to the existing profile")
    parser.add_argument("--storage", action="store_true")
    parser.add_argument("--module", action="append", default=[])
    parser.add_argument("--view", action="append", default=[], choices=("分层设计", "接口设计", "部署架构"))
    parser.add_argument("--flow", action="append", default=[])
    parser.add_argument("--concept", action="append", default=[])
    parser.add_argument("--practice", action="append", default=[])
    parser.add_argument("--task", help="optional new active 80-dev topic")
    parser.add_argument("--upgrade-scripts", action="store_true", help="only upgrade verified stock project scripts")
    parser.add_argument("--apply", action="store_true", help="create missing files (default preview)")
    args = parser.parse_args()
    markers = (".git", "package.json", "pyproject.toml", "go.mod", "Cargo.toml", "Makefile", "justfile", "Taskfile.yml")
    if not any(Path(p).exists() for p in markers):
        raise ValueError("请从项目根运行")
    if args.upgrade_scripts:
        if any((args.profile, args.storage, args.module, args.agent, args.view, args.flow,
                args.concept, args.practice, args.task)):
            parser.error("--upgrade-scripts 仅处理脚本，不能和初始化参数组合")
        output = script_files()
    else:
        mode = args.profile or checks.profile()
        if checks.safe(checks.PROFILE).exists() and checks.profile() != mode:
            raise ValueError("与现有规格冲突，请先核对迁移范围")
        output = files(mode, args.storage, args.module, args.agent, args.view, args.flow, args.concept, args.practice, args.task)
    changed = script_plan(output, args.upgrade_scripts)
    paths = list(output) if args.upgrade_scripts else [checks.DECISIONS, *output]
    for path in paths:
        checks.safe(path)
        if path.exists() and (path == checks.DECISIONS) != path.is_dir():
            raise ValueError(f"文件与目录冲突 {path}")
        for parent in path.parents:
            if parent.exists() and not parent.is_dir():
                raise ValueError(f"父目录被占用 {parent}")
    if args.apply and not args.upgrade_scripts:
        checks.DECISIONS.mkdir(parents=True, exist_ok=True)
    for path, body in output.items():
        if path in changed:
            if args.apply:
                replace_script(path, body, changed[path])
            print("upgraded" if args.apply else "plan upgrade", path)
        elif path.exists():
            print("skip", path)
        elif args.apply:
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("x", encoding="utf-8") as handle:
                handle.write(body)
            if path.suffix in {".sh", ".py"}:
                path.chmod(0o755)
            print("created", path)
        else:
            print("plan", path)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError) as exc:
        sys.exit(f"scaffold: {exc}")
