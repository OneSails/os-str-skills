#!/usr/bin/env python3
"""Project-local docs and AI checks. Run from the project root, Python 3.9+."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import time
from datetime import date, datetime, timedelta
from pathlib import Path
from urllib.parse import unquote

DOCS = Path("docs")
BUILDS = DOCS / "40-operations/builds"
PROTECTED = {"60-marketing": ["产品定位", "发布说明"], "70-research": ["参考资料", "备选方案"], "99-archive": []}
LITE = {
    "00-context": ["项目简介", "硬约束"],
    "20-architecture": ["架构概览"],
    "30-engineering": ["命令清单", "AI编码指南"],
    "80-dev": [],
}
STANDARD = {
    **LITE,
    "00-context": [*LITE["00-context"], "需求清单"],
    "10-product": ["业务流程", "验收标准"],
    "30-engineering": [*LITE["30-engineering"], "环境搭建"],
    "40-operations": ["环境说明", "运维手册"],
    "50-planning": ["路线图", "变更记录"],
    "90-ui-ux": ["页面清单", "交互模式"],
    **PROTECTED,
}
POLICY = DOCS / "00-context/智能体边界规范.md"
MAP = DOCS / "20-architecture/智能体决策清单.md"
REVIEW = DOCS / "30-engineering/AI变更评审清单.md"
GUIDE = DOCS / "30-engineering/AI编码指南.md"
CONSTRAINTS = DOCS / "00-context/硬约束.md"
INDEX = DOCS / "90-ui-ux/原型索引.md"
DESIGN = Path(".trae/design")
DECISIONS = DOCS / "20-architecture/decisions"
PROFILE = DOCS / ".docs-profile"
PROFILES = ("lite", "standard", "agent")
README_HEADINGS = ("目标", "放什么", "不放什么", "命名格式", "内容格式", "编写要求")
LAWS = ("先想后写", "简单优先", "外科手术式修改", "目标驱动验证")
HAN = re.compile(r"[\u3400-\u9fff]")


def safe(path):
    """Reject symlink traversal, including linked ancestors, before opening a file."""
    if path.is_absolute() or ".." in path.parts:
        raise ValueError(f"非法相对路径 {path}")
    current = Path()
    for part in path.parts:
        current /= part
        if current.is_symlink():
            raise ValueError(f"跳过符号链接 {current}")
    return path


def text(path):
    content = safe(path).read_text(encoding="utf-8-sig")
    if not content.strip():
        raise ValueError(f"{path} 为空")
    return content


def profile():
    value = text(PROFILE).strip() if safe(PROFILE).exists() else "standard"
    if value not in PROFILES:
        raise ValueError(f"{PROFILE} 未知规格 {value}")
    return value


def layout(mode):
    files = dict(LITE if mode == "lite" else STANDARD)
    if safe(DESIGN).is_dir():
        files["90-ui-ux"] = STANDARD["90-ui-ux"]
    return files


def fields_and_body(raw):
    """Read the templates' top-level scalar fields, never examples in the body."""
    if not raw.startswith("---\n"):
        return {}, raw
    header, sep, body = raw[4:].partition("\n---\n")
    if not sep:
        return {}, raw
    fields = {}
    for key, value in re.findall(r"^([\w-]+):[ \t]*(.*)$", header, re.M):
        scalar = re.sub(r"(?:^|\s)#.*", "", value).strip().strip("\"'")
        if key in fields:
            raise ValueError(f"重复字段 {key}")
        fields[key] = scalar
    return fields, body


def prose(body):
    fence = None
    for line in body.splitlines():
        if fence:
            if re.fullmatch(r" {0,3}" + fence[0] + "{%d,}\\s*" % len(fence), line):
                fence = None
            continue
        match = re.match(r"^ {0,3}(`{3,}|~{3,})", line)
        if match:
            fence = match[1]
        else:
            yield line


def checked_date(value, label):
    try:
        parsed = date.fromisoformat(value)
    except ValueError:
        raise ValueError(f"{label} 无效") from None
    if parsed > date.today() or value != parsed.isoformat():
        raise ValueError(f"{label} 必须是非未来 YYYY-MM-DD")
    return parsed


def document(path, keys=None, headings=()):
    fields, body = fields_and_body(text(path))
    if keys is None:
        keys = ("status", "owner")
        if fields.get("status") != "draft":
            keys += ("last-reviewed",)
        if fields.get("status") not in (None, "current", "draft", "deprecated"):
            raise ValueError(f"{path} 无效事实文档状态")
        if fields.get("last-reviewed"):
            checked_date(fields["last-reviewed"], f"{path} last-reviewed")
    for key in keys:
        if fields.get(key, "").lower() in ("", "null", "~"):
            raise ValueError(f"{path} 缺少 frontmatter 字段 {key}")
    lines = list(prose(body))
    if sum(bool(re.match(r"^ {0,3}#\s+\S", line)) for line in lines) != 1:
        raise ValueError(f"{path} 必须且只能包含一个一级标题")
    for heading in headings:
        if f"## {heading}" not in lines:
            raise ValueError(f"{path} 缺少标题 {heading}")
    return fields, lines


WORK = (DOCS / "80-dev", DOCS / "50-planning")
TERMINAL = {"completed", "cancelled"}


def work_item(path):
    if path.parent not in WORK or path.suffix != ".md":
        raise ValueError(f"非工作记录 {path}")
    match = re.fullmatch(r"([0-9]{4}-[0-9]{2}-[0-9]{2})-([^\s-]\S*)", path.stem)
    if not match or not HAN.search(match[2]):
        raise ValueError(f"{path} 须使用 YYYY-MM-DD-中文主题.md")
    try:
        date.fromisoformat(match[1])
    except ValueError:
        raise ValueError(f"{path} 日期无效") from None
    dev = path.parent.name == "80-dev"
    headings = ("问题与目标", "当前实际情况", "优化方案") if dev else ("目标与范围", "里程碑与依赖", "状态与验收")
    keys = ("status", "owner") if dev else ("status", "owner", "last-reviewed")
    fields, _ = document(path, keys, headings)
    status = fields["status"]
    value = fields.get("completed-at")
    eligible = False
    notice = ""
    if status in TERMINAL:
        if not value:
            notice = "缺 completed-at，核实结束日期后再评估"
        else:
            end = checked_date(value, f"{path} completed-at")
            days = (date.today() - end).days
            eligible = days >= 7
            if eligible:
                notice = "已结束满 7 个自然日，待复核和确认归档"
    elif status not in {"active", "blocked"}:
        notice = "旧状态或未知状态，核实后再迁移"
    elif value:
        notice = "活跃或受阻记录应清除 completed-at，保留原位"
    elif time.time() - path.stat().st_mtime > 7 * 86400:
        notice = "超过 7 天未修改，请复核进度，不归档"
    return {"source": str(path), "status": status, "completed-at": value, "eligible": eligible,
            "notice": notice, "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


def work_paths():
    for directory in WORK:
        for path in sorted(safe(directory).glob("*.md")):
            if path.name == "README.md" or (directory.name == "50-planning" and path.stem in STANDARD["50-planning"]):
                continue
            yield path


def candidates():
    report = {"as_of": date.today().isoformat(), "candidates": [], "review": [], "pending": [], "errors": []}
    for path in work_paths():
        try:
            item = work_item(path)
        except (OSError, ValueError) as exc:
            report["errors"].append({"source": str(path), "error": str(exc)})
            continue
        group = "candidates" if item["eligible"] else "review" if item["notice"] else "pending"
        report[group].append(item)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if report["errors"]:
        raise ValueError("；".join(x["error"] for x in report["errors"]))


def prototypes():
    _, lines = document(INDEX, headings=("原型登记",))
    registered = set()
    for line in lines[lines.index("## 原型登记")+1:]:
        if line.startswith("## "):
            break
        if not line.startswith("|") or re.match(r"^\|\s*(原型路径|:?-+)", line):
            continue
        cells = line.strip("| ").split("|")
        if len(cells) != 4 or cells[2].strip() not in {"已定稿", "验证中", "已废弃"}:
            raise ValueError(f"{INDEX} 登记行格式或状态错误 {line}")
        if cells[2].strip() == "已废弃":
            continue
        match = re.search(r"\]\(\.\./\.\./\.trae/design/([^)]+)\)", cells[0])
        if not match:
            raise ValueError(f"{INDEX} 原型路径错误 {line}")
        suffix = Path(unquote(match[1]))
        if not suffix.parts or suffix.is_absolute() or not safe(DESIGN / suffix).exists():
            raise ValueError(f"{INDEX} 原型链接失效 {match[1]}")
        registered.add(suffix.parts[0])
    missing = sorted(p.name for p in DESIGN.iterdir() if not p.name.startswith(".") and p.name not in registered)
    if missing and not registered:
        raise ValueError(f"{INDEX} 未登记任何原型")
    if missing:
        print(f"docs:warning: 漏登原型 {missing}")


def active_markdown():
    """Read project entry points and docs. Prune before descending into excluded trees."""
    yield from sorted(Path(".").glob("*.md"))

    def fail(error):
        raise error

    for root, dirs, files in os.walk(safe(DOCS), onerror=fail):
        folder = Path(root)
        dirs[:] = sorted(d for d in dirs if not (
            (folder == DOCS and d.lower() in PROTECTED)
            or (folder / d).as_posix().lower() == BUILDS.as_posix()))
        for name in sorted(files):
            if name.endswith(".md"):
                yield folder / name


def local_links():
    """Resolve ordinary inline links and reference definitions, without opening targets."""
    for source in active_markdown():
        for line in prose(safe(source).read_text(encoding="utf-8-sig")):
            if source == INDEX and "已废弃" in line and line.startswith("|"):
                continue
            line = re.sub(r"(`+).*?\1", "", line)
            for match in re.finditer(r"(?:\]\(\s*|^ {0,3}\[[^\]]+\]:\s*)(?:<([^>]+)>|((?:[^\s()]|\([^()]*\))+))", line):
                link = match[1] or match[2]
                value = unquote(re.split(r"[?#]", link, maxsplit=1)[0])
                if not value or re.match(r"^(?:[a-zA-Z][\w+.-]*:|/)", value):
                    continue
                target = Path(os.path.normpath(source.parent / value))
                if ".." in target.parts:
                    continue
                if len(target.parts) > 1 and target.parts[0].lower() == "docs" and target.parts[1].lower() in PROTECTED:
                    continue
                yield source, safe(target), link


def adrs():
    text(DOCS / "templates/ADR模板.md")
    records = {}
    for path in sorted(safe(DECISIONS).glob("*.md")):
        if path.name == "README.md":
            continue
        match = re.fullmatch(r"([0-9]{4})-\S+", path.stem)
        if not match or match[1] in records:
            raise ValueError(f"{path} 序号重复或格式错误")
        fields, lines = document(path, ("adr", "status", "date"), ("Context", "Decision", "Consequences", "Alternatives Considered"))
        number = match[1]
        if fields["adr"] != number or not any(re.match(rf"^# ADR-{number}[:：]\s*\S", line) for line in lines):
            raise ValueError(f"{path} 文件名、标题和 adr 编号不一致")
        if "superseded-by" not in fields or fields["status"] not in {"proposed", "accepted", "deprecated", "superseded"}:
            raise ValueError(f"{path} ADR 状态或取代字段错误")
        records[number] = fields
    for number, fields in records.items():
        target = fields["superseded-by"]
        if fields["status"] == "superseded":
            newer = target[4:]
            if not target.startswith("ADR-") or newer <= number or newer not in records or records[newer]["status"] == "proposed":
                raise ValueError(f"ADR-{number} 取代链无效 {target}")
        elif target:
            raise ValueError(f"ADR-{number} 尚未被取代")


def agent_enabled(mode):
    return mode == "agent" or any(safe(p).exists() for p in (POLICY, MAP, REVIEW))


def agent_docs():
    policy, _ = document(POLICY, headings=("3. 总原则", "4. 运行模式", "12. 新增确定性逻辑的六问门禁", "17. 评测和测试"))
    mapping, _ = document(MAP, headings=("路径清单", "决策命题", "正式副作用", "已批准例外与 ADR", "待确认"))
    review, _ = document(REVIEW, headings=("变更记录", "评审结论"))
    if policy.get("normative") != "true" or policy.get("policy-id") != "agent-deterministic-boundary" or not policy.get("policy-version"):
        raise ValueError(f"{POLICY} 缺少规范标识或版本")
    if mapping.get("policy-version") != policy["policy-version"] or any(d.get("policy-source") != str(POLICY) for d in (mapping, review)):
        raise ValueError(f"{MAP} 或 {REVIEW} 规范引用或版本不一致")
    return policy["policy-version"]


LABEL = r"[a-zA-Z0-9][a-zA-Z0-9_.+-]{0,95}"


def build_key(kind, head, digest):
    return hashlib.sha256(f"{kind}\n{head}\n{digest}".encode()).hexdigest()[:24]


def render_build(name, version, kind, digest, head, now):
    return f"""---
status: built
component: "{name}"
version: "{version}"
built-at: "{now}"
git-head: "{head}"
artifact-type: {kind}
digest: "{digest}"
---

# {name} · {version} 构建凭据

- 首次记录时间（UTC） `{now}`
- 构建前本地 Git HEAD `{head}`（未核实工作树是否干净）
- 产物标识（{kind}） `{digest}`

本记录只证明打包成功。推送、部署和上线状态需另查发布系统。
"""


def artifact_path(path):
    safe(path)
    if len(path.parts) > 1 and path.parts[0].lower() == "docs" and path.parts[1].lower() in PROTECTED:
        raise ValueError("产物不能位于受保护目录")
    return path


def file_digest(path):
    if not artifact_path(path).is_file() or not path.stat().st_size:
        raise ValueError("打包命令成功但缺少非空产物")
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return "sha256:" + digest.hexdigest()


def check_build(page, artifact=None):
    if page.parent.parent.parent != BUILDS or page.suffix != ".md":
        raise ValueError(f"构建凭据路径错误 {page}")
    raw = text(page)
    fields, _ = fields_and_body(raw)
    name, version = page.parent.parent.name, page.parent.name
    kind, head, digest, now = (fields.get(k, "") for k in ("artifact-type", "git-head", "digest", "built-at"))
    try:
        stamp = datetime.fromisoformat(now)
    except ValueError:
        raise ValueError(f"{page} 构建时间无效") from None
    if (stamp.utcoffset() != timedelta(0) or stamp.isoformat() != now
            or not all(re.fullmatch(LABEL, x) for x in (name, version))
            or kind not in ("docker-iid", "file-sha256")
            or not re.fullmatch(r"unknown|[0-9a-f]{40}|[0-9a-f]{64}", head)
            or not re.fullmatch(r"sha256:[0-9a-f]{64}", digest)
            or page.stem != build_key(kind, head, digest)
            or raw != render_build(name, version, kind, digest, head, now)):
        raise ValueError(f"{page} 构建凭据不一致")
    if artifact is not None and (kind != "file-sha256" or file_digest(artifact) != digest):
        raise ValueError(f"{page} 无法匹配指定文件产物")


def check_docs(mode):
    for path in [Path("AGENTS.md"), Path("README.md"), DOCS / "README.md"]:
        text(path)
    for folder, files in layout(mode).items():
        directory = DOCS / folder
        if folder in PROTECTED:
            for name in ["README", *files]:
                path = directory / f"{name}.md"
                if not safe(path).is_file():
                    raise ValueError(f"{path} 缺失（只检查路径）")
            continue
        headings = list(prose(text(directory / "README.md")))
        for heading in README_HEADINGS:
            if "## " + heading not in headings:
                raise ValueError(f"{directory}/README.md 缺少标题 {heading}")
        for name in files:
            document(directory / f"{name}.md")
    for path in work_paths():
        item = work_item(path)
        if item["notice"]:
            print(f'docs:reminder: {item["source"]} {item["notice"]}')
    arch = DOCS / "20-architecture"
    overview = "\n".join(prose(text(arch / "架构概览.md")))
    for folder in ("modules", "flows", "cross-cutting"):
        for page in safe(arch / folder).glob("*.md"):
            if page.name == "README.md":
                continue
            document(page)
            if str(page.relative_to(arch)) not in unquote(overview):
                print(f"docs:warning: {page} 缺少架构概览导航")
    for name in ("分层设计", "数据模型", "部署架构", "接口设计"):
        page = arch / f"{name}.md"
        if safe(page).exists():
            document(page)
            if page.name not in unquote(overview):
                print(f"docs:warning: {page} 缺少架构概览导航")
    for name in ("文档编写规范", "构建与发布"):
        page = DOCS / f"30-engineering/{name}.md"
        if safe(page).exists():
            document(page)
    for page in safe(DOCS / "30-engineering/practices").glob("*.md"):
        if page.name != "README.md":
            document(page)
    if DESIGN.is_dir():
        prototypes()
    if agent_enabled(mode):
        agent_docs()
    adrs()
    for source, target, link in local_links():
        if not target.exists():
            raise ValueError(f"{source} 链接失效 {link}")


def require(path, *markers):
    body = "\n".join(prose(text(path)))
    for marker in markers:
        if str(marker) not in body:
            raise ValueError(f"{path} 缺少 {marker}")


def behavior(path, title, detailed=False):
    body = "\n".join(prose(text(path)))
    section = re.search(rf"^## {title}[^\n]*\n(.*?)(?=^## |\Z)", body, re.M | re.S)
    if not section or not all(law in section[1] for law in LAWS):
        raise ValueError(f"{path} {title} 缺少四律，请核实是否已有等价表述")
    if detailed:
        parts = re.split(r"^### ", section[1], flags=re.M)[1:]
        for law in LAWS:
            if not any(law in part.partition("\n")[0] and part.partition("\n")[2].strip() for part in parts):
                raise ValueError(f"{path} 缺少 {law} 详文")
        review = re.search(r"^## Review Checklist[^\n]*\n(.*?)(?=^## |\Z)", body, re.M | re.S)
        items = re.findall(r"^- \[[ xX]\] (.+)", review[1], re.M) if review else []
        if len(items) < len(LAWS):
            raise ValueError(f"{path} 缺少行为准则自检项")
        if not all(any(law in item for item in items) for law in LAWS):
            print(f"ai:warning: {path} 请按语义核实四项自检是否齐全")


def check_ai(mode):
    entry = Path("AGENTS.md")
    for bridge in ("CLAUDE.md", "GEMINI.md"):
        require(Path(bridge), "AGENTS.md")
    require(entry, "docs/README.md", *PROTECTED)
    behavior(entry, "Behavior")
    behavior(GUIDE, "行为准则", detailed=True)
    if safe(DESIGN).is_dir():
        require(entry, ".trae/design")
    if agent_enabled(mode):
        version = agent_docs()
        for path in (entry, DOCS / "README.md", GUIDE):
            require(path, POLICY, MAP)
        require(GUIDE, REVIEW)
        require(POLICY, "agentic", "workflow", "hybrid")
        for path in (entry, CONSTRAINTS, GUIDE):
            require(path, f"generated-from: {POLICY} policy-version={version}")
        for path in active_markdown():
            if path != POLICY and fields_and_body(safe(path).read_text(encoding="utf-8-sig"))[0].get("policy-id") == "agent-deterministic-boundary":
                raise ValueError(f"{path} 存在重复 policy-id")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--ai", action="store_true")
    modes.add_argument("--candidates", action="store_true", help="only list due and review items as JSON")
    modes.add_argument("--builds", action="store_true", help="audit all local build records")
    modes.add_argument("--build", type=Path, help="verify one build record")
    parser.add_argument("--artifact", type=Path, help="compare file SHA-256 with --build")
    args = parser.parse_args()
    if args.artifact and not args.build:
        parser.error("--artifact 需要 --build")
    name = "ai:check" if args.ai else "docs:check"
    try:
        if args.candidates:
            candidates()
            sys.exit(0)
        if args.build:
            check_build(args.build, args.artifact)
        elif args.builds:
            for page in safe(BUILDS).rglob("*.md"):
                check_build(page)
        else:
            (check_ai if args.ai else check_docs)(profile())
    except (OSError, ValueError) as exc:
        sys.exit(f"{name}: {exc}")
    print(f"{name} passed")
