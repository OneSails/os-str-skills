#!/usr/bin/env python3
"""Validate the skill collection without third-party dependencies."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "skills.manifest.json"
NAME_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,62}$")
REFERENCE_RE = re.compile(r"references/[\w./-]+", re.UNICODE)
AGENT_POLICY_ID = "agent-deterministic-boundary"
AGENT_POLICY_PATH = ROOT / "docs-scaffold" / "references" / "智能体与确定性代码边界规范.md"


def parse_frontmatter(path: Path) -> tuple[dict[str, str], str]:
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        raise ValueError("missing YAML frontmatter")
    end = text.find("\n---\n", 4)
    if end == -1:
        raise ValueError("unterminated YAML frontmatter")

    raw = text[4:end]
    data: dict[str, str] = {}
    current_key: str | None = None
    current_value: list[str] = []

    def flush() -> None:
        nonlocal current_key, current_value
        if current_key is not None:
            data[current_key] = "\n".join(current_value).strip()
        current_key = None
        current_value = []

    for line in raw.splitlines():
        if not line.strip():
            continue
        if line.startswith((" ", "\t")):
            if current_key is None:
                raise ValueError(f"frontmatter continuation without key: {line!r}")
            current_value.append(line.strip())
            continue
        flush()
        if ":" not in line:
            raise ValueError(f"frontmatter line is not key/value: {line!r}")
        key, value = line.split(":", 1)
        current_key = key.strip()
        current_value = [value.strip()]
    flush()
    return data, text[end + 5 :]


def load_manifest() -> dict:
    if not MANIFEST.exists():
        raise ValueError("skills.manifest.json is missing")
    return json.loads(MANIFEST.read_text(encoding="utf-8"))


def validate_openai_yaml(skill_dir: Path, name: str) -> list[str]:
    errors: list[str] = []
    path = skill_dir / "agents" / "openai.yaml"
    if not path.exists():
        return [f"{skill_dir.name}: missing agents/openai.yaml"]
    text = path.read_text(encoding="utf-8")
    required = [
        "interface:",
        "display_name:",
        "short_description:",
        "default_prompt:",
    ]
    for marker in required:
        if marker not in text:
            errors.append(f"{skill_dir.name}: agents/openai.yaml missing {marker}")
    if f"${name}" not in text:
        errors.append(f"{skill_dir.name}: default_prompt must mention ${name}")
    return errors


def validate_skill(skill_dir: Path, manifest_entry: dict | None) -> list[str]:
    errors: list[str] = []
    skill_md = skill_dir / "SKILL.md"
    if not skill_md.exists():
        return [f"{skill_dir.name}: missing SKILL.md"]

    try:
        frontmatter, body = parse_frontmatter(skill_md)
    except ValueError as exc:
        return [f"{skill_dir.name}: {exc}"]

    name = frontmatter.get("name", "")
    description = frontmatter.get("description", "")
    extra_keys = sorted(set(frontmatter) - {"name", "description"})

    if not name:
        errors.append(f"{skill_dir.name}: frontmatter missing name")
    elif not NAME_RE.match(name):
        errors.append(f"{skill_dir.name}: invalid skill name {name!r}")
    elif name != skill_dir.name:
        errors.append(f"{skill_dir.name}: frontmatter name {name!r} must match directory name")

    if not description:
        errors.append(f"{skill_dir.name}: frontmatter missing description")
    if extra_keys:
        errors.append(f"{skill_dir.name}: unsupported frontmatter keys: {', '.join(extra_keys)}")
    if not body.strip():
        errors.append(f"{skill_dir.name}: SKILL.md body is empty")

    if (skill_dir / "README.md").exists():
        errors.append(f"{skill_dir.name}: do not put README.md inside a skill directory")

    for reference in sorted(set(REFERENCE_RE.findall(body))):
        reference_path = skill_dir / reference
        if not reference_path.exists():
            errors.append(f"{skill_dir.name}: referenced file is missing: {reference}")

    if manifest_entry is None:
        errors.append(f"{skill_dir.name}: missing from skills.manifest.json")
    else:
        if manifest_entry.get("name") != name:
            errors.append(f"{skill_dir.name}: manifest name must be {name!r}")
        if manifest_entry.get("path") != skill_dir.name:
            errors.append(f"{skill_dir.name}: manifest path must be {skill_dir.name!r}")
        if not manifest_entry.get("description"):
            errors.append(f"{skill_dir.name}: manifest description is empty")
        apps = manifest_entry.get("apps", {})
        if not apps.get("codex"):
            errors.append(f"{skill_dir.name}: manifest apps.codex must be true")

    if name:
        errors.extend(validate_openai_yaml(skill_dir, name))
    return errors


def find_skill_dirs() -> list[Path]:
    return sorted(path for path in ROOT.iterdir() if path.is_dir() and (path / "SKILL.md").exists())


def markdown_sources():
    """Find duplicate policy templates without descending into protected project docs."""
    for directory, dirs, files in os.walk(ROOT):
        base = Path(directory)
        dirs[:] = [name for name in dirs if name != ".git"]
        if base.name == "docs":
            dirs[:] = [name for name in dirs if name not in {"60-marketing", "70-research", "99-archive"}]
        for name in files:
            path = base / name
            if name.endswith(".md") and not path.is_symlink():
                yield path


def validate_agent_boundary_integration() -> list[str]:
    """Ensure the agent boundary has one template source and all lifecycle skills use it."""
    errors: list[str] = []
    if not AGENT_POLICY_PATH.exists():
        return [f"missing canonical agent boundary template: {AGENT_POLICY_PATH.relative_to(ROOT)}"]

    try:
        frontmatter, policy_body = parse_frontmatter(AGENT_POLICY_PATH)
    except ValueError as exc:
        return [f"{AGENT_POLICY_PATH.relative_to(ROOT)}: {exc}"]

    expected_frontmatter = {
        "policy-id": AGENT_POLICY_ID,
        "normative": "true",
    }
    for key, expected in expected_frontmatter.items():
        if frontmatter.get(key) != expected:
            errors.append(
                f"{AGENT_POLICY_PATH.relative_to(ROOT)}: {key} must be {expected!r}"
            )
    if not frontmatter.get("policy-version"):
        errors.append(f"{AGENT_POLICY_PATH.relative_to(ROOT)}: missing policy-version")

    for heading in [
        "## 3. 总原则",
        "## 4. 运行模式",
        "## 11. 授权和例外",
        "## 12. 新增确定性逻辑的六问门禁",
        "## 15. 多 Agent 系统的附加边界",
        "## 17. 评测和测试",
        "## 20. 用于生成指导文档的 Skill 要求",
    ]:
        if heading not in policy_body:
            errors.append(f"{AGENT_POLICY_PATH.relative_to(ROOT)}: missing heading {heading}")

    policy_sources: list[Path] = []
    marker = f"policy-id: {AGENT_POLICY_ID}"
    for path in markdown_sources():
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except UnicodeDecodeError:
            continue
        if marker in lines:
            policy_sources.append(path)
    if policy_sources != [AGENT_POLICY_PATH]:
        rendered = ", ".join(str(path.relative_to(ROOT)) for path in policy_sources) or "none"
        errors.append(
            f"{AGENT_POLICY_ID} must have exactly one editable template source; found: {rendered}"
        )

    required_markers = {
        ROOT / "docs-scaffold" / "SKILL.md": [
            "references/智能体与确定性代码边界规范.md",
            "docs/00-context/智能体边界规范.md",
            "docs/20-architecture/智能体决策清单.md",
            "docs/30-engineering/AI变更评审清单.md",
        ],
        ROOT / "docs-scaffold" / "references" / "模板.md": [
            "docs/00-context/智能体边界规范.md",
            "docs/20-architecture/智能体决策清单.md",
            "AI变更评审清单.md",
            "新增确定性逻辑六问门禁",
        ],
        ROOT / "docs-check" / "SKILL.md": ["智能体系统边界", AGENT_POLICY_ID],
        ROOT / "docs-check" / "references" / "检查清单.md": [
            "## K. 智能体系统边界",
            "docs/20-architecture/智能体决策清单.md",
        ],
        ROOT / "docs-maintain" / "SKILL.md": [
            "智能体规范单源收敛",
            "docs/20-architecture/智能体决策清单.md",
        ],
        ROOT / "audit-code-quality" / "references" / "审计规则.md": [
            "### 1.7 智能体系统边界",
            "第二套业务 fallback",
        ],
        ROOT / "docs-new-adr" / "SKILL.md": ["decision-ids", "policy-impact"],
    }
    for path, markers in required_markers.items():
        if not path.exists():
            errors.append(f"agent boundary integration file is missing: {path.relative_to(ROOT)}")
            continue
        text = path.read_text(encoding="utf-8")
        for required_marker in markers:
            if required_marker not in text:
                errors.append(
                    f"{path.relative_to(ROOT)}: missing agent boundary integration marker {required_marker!r}"
                )
    return errors


def validate_convergence_workflow_integration() -> list[str]:
    """Check independently installable copies and lifecycle entry points."""
    errors: list[str] = []
    source = ROOT / "docs-scaffold/references/文档编写规范.md"
    if not source.is_file():
        return ["missing shared writing guide"]
    for skill in ("docs-sync", "docs-maintain", "docs-check"):
        copy = ROOT / skill / "references" / source.name
        if not copy.is_file() or copy.read_bytes() != source.read_bytes():
            errors.append(f"{skill}: shared guide out of date, run python3 scripts/sync-doc-rules.py")
    git_source = ROOT / "docs-sync/scripts/changes.py"
    git_copy = ROOT / "docs-check/scripts/changes.py"
    if not git_copy.is_file() or not git_source.is_file() or git_copy.read_bytes() != git_source.read_bytes():
        errors.append("docs-check: changes.py out of date, run python3 scripts/sync-doc-rules.py")
    required_markers = {
        ROOT / "docs-scaffold" / "SKILL.md": ["build_record.py", "completed-at"],
        ROOT / "docs-check" / "SKILL.md": ["--candidates", "completed-at"],
        ROOT / "docs-maintain" / "SKILL.md": ["收敛确认清单", "archive_record.py", "--confirmed"],
        ROOT / "docs-sync" / "SKILL.md": ["completed-at", "references/文档编写规范.md"],
        ROOT / "audit-code-quality" / "SKILL.md": [
            "显式排除 `docs/60-marketing/`、`docs/70-research/`、`docs/99-archive/`",
        ],
    }
    for path, markers in required_markers.items():
        if not path.exists():
            errors.append(f"convergence integration file is missing: {path.relative_to(ROOT)}")
            continue
        text = path.read_text(encoding="utf-8")
        for marker in markers:
            if marker not in text:
                errors.append(
                    f"{path.relative_to(ROOT)}: missing convergence workflow marker {marker!r}"
                )
    return errors


BEHAVIOR_LAWS = ["先想后写", "简单优先", "外科手术式修改", "目标驱动验证"]


def validate_behavior_guidelines_integration() -> list[str]:
    """Keep the AI coding behavior laws consistent across skills and check gates."""
    errors: list[str] = []
    required_markers = {
        ROOT / "docs-scaffold" / "SKILL.md": [
            "## Behavior",
            "行为准则",
            *BEHAVIOR_LAWS,
        ],
        ROOT / "docs-scaffold" / "references" / "模板.md": [
            "## Behavior（AI 编码行为准则）",
            "## 行为准则（写码四律）",
            *BEHAVIOR_LAWS,
        ],
        ROOT / "docs-scaffold" / "references" / "目录结构.md": [
            "## Behavior",
            "## 行为准则",
        ],
        ROOT / "docs-check" / "SKILL.md": [
            "## Behavior",
            "## 行为准则",
            *BEHAVIOR_LAWS,
        ],
        ROOT / "docs-check" / "references" / "检查清单.md": [
            "## Behavior",
            "## 行为准则",
            *BEHAVIOR_LAWS,
        ],
        ROOT / "audit-code-quality" / "references" / "审计规则.md": [
            "外科手术式偏离",
            "简单优先",
        ],
    }
    for path, markers in required_markers.items():
        if not path.exists():
            errors.append(f"behavior guidelines integration file is missing: {path.relative_to(ROOT)}")
            continue
        text = path.read_text(encoding="utf-8")
        for marker in markers:
            if marker not in text:
                errors.append(
                    f"{path.relative_to(ROOT)}: missing behavior guidelines marker {marker!r}"
                )
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate skills in this repository.")
    parser.add_argument("--list", action="store_true", help="List manifest skills without full validation")
    args = parser.parse_args()

    try:
        manifest = load_manifest()
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    manifest_skills = manifest.get("skills", [])
    manifest_by_path = {entry.get("path"): entry for entry in manifest_skills}

    if args.list:
        for entry in manifest_skills:
            print(f"{entry.get('name')}	{entry.get('path')}")
        return 0

    errors: list[str] = []
    skill_dirs = find_skill_dirs()
    if not skill_dirs:
        errors.append("no skill directories found")

    for skill_dir in skill_dirs:
        errors.extend(validate_skill(skill_dir, manifest_by_path.get(skill_dir.name)))

    actual_paths = {path.name for path in skill_dirs}
    for entry in manifest_skills:
        path = entry.get("path")
        if path not in actual_paths:
            errors.append(f"manifest path does not contain a skill: {path}")

    errors.extend(validate_agent_boundary_integration())
    errors.extend(validate_convergence_workflow_integration())
    errors.extend(validate_behavior_guidelines_integration())

    for asset in (
        "docs-sync/scripts/changes.py", "docs-scaffold/scripts/scaffold.py",
        "docs-scaffold/assets/scripts/check_docs.py", "docs-scaffold/assets/scripts/new_adr.py",
        "docs-scaffold/assets/scripts/build_record.py", "docs-scaffold/assets/scripts/archive_record.py",
        "docs-scaffold/assets/scripts/check.sh", "docs-scaffold/assets/scripts/ai-check.sh",
        "docs-scaffold/assets/scripts/new-adr.sh",
    ):
        if not (ROOT / asset).is_file():
            errors.append(f"Missing skill resource {asset}")
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1

    print(f"Validated {len(skill_dirs)} skills.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
