"""Exercise installed resources in disposable projects, never the developer's docs."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
PYTHON = sys.executable
SCAFFOLD = ROOT / "docs-scaffold/scripts/scaffold.py"
CHANGES = ROOT / "docs-sync/scripts/changes.py"


class Project(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.write("Makefile", "docs-check:\n\tscripts/docs/check.sh\n")

    def write(self, name, content):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return path

    def command(self, *args, fail=False):
        result = subprocess.run(args, cwd=self.root, capture_output=True, text=True)
        self.assertEqual(result.returncode != 0, fail, (args, result.stdout, result.stderr))
        return result.stderr if fail else result.stdout

    def scaffold(self, mode="standard", *extra):
        self.command(PYTHON, SCAFFOLD, "--profile", mode, "--apply", *extra)

    def check(self, fail=False):
        return self.command("scripts/docs/check.sh", fail=fail)

    def ai(self, fail=False):
        return self.command("scripts/docs/ai-check.sh", fail=fail)

    def dev(self, name):
        return self.write("docs/80-dev/" + name, """---
status: active
owner: team
---
# 修复
## 问题与目标
## 当前实际情况
## 优化方案
""")

    def test_installed_lite_preview_modules_and_idempotence(self):
        dest = self.root / "installed"
        self.command(PYTHON, ROOT / "scripts/install-local.py", "--dest", dest, "docs-scaffold", "docs-sync")
        setup = (PYTHON, dest / "docs-scaffold/scripts/scaffold.py", "--profile", "lite", "--module", "订单模块", "--storage")
        self.command(*setup)
        self.assertFalse((self.root / "docs").exists())
        self.command(*setup, "--apply")
        self.check()
        self.ai()
        self.assertFalse((self.root / "docs/60-marketing").exists())
        self.assertFalse((self.root / "docs/00-context/智能体边界规范.md").exists())
        self.assertTrue((self.root / "docs/20-architecture/数据模型.md").is_file())
        self.assertTrue((self.root / "docs/20-architecture/modules/订单模块.md").is_file())
        self.assertIn("modules/订单模块.md", (self.root / "docs/20-architecture/架构概览.md").read_text())
        original = self.write("AGENTS.md", "user content\n")
        self.command(*setup, "--apply")
        self.assertEqual(original.read_text(), "user content\n")
        self.command(PYTHON, SCAFFOLD, "--profile", "standard", "--apply", fail=True)
        self.assertFalse((self.root / "docs/99-archive").exists())

    def test_standard_protected_paths_and_legacy_profile(self):
        sentinel = self.write("docs/60-marketing/README.md", "")
        sentinel.write_bytes(b"\xff")
        self.scaffold()
        self.assertEqual(sentinel.read_bytes(), b"\xff")
        (self.root / "docs/.docs-profile").unlink()
        self.check()
        self.ai()
        sentinel.unlink()
        self.assertIn("60-marketing", self.check(fail=True))

    def test_symlinks_are_not_followed(self):
        self.scaffold("lite")
        file = self.root / "docs/00-context/项目简介.md"
        file.rename(self.root / "copy.md")
        file.symlink_to(self.root / "copy.md")
        self.assertIn("符号链接", self.check(fail=True))

    def test_agent_unique_policy_and_missing_mapping(self):
        self.scaffold("agent")
        self.check()
        self.ai()
        policy = self.root / "docs/00-context/智能体边界规范.md"
        duplicate = self.write("docs/20-architecture/modules/复制.md", policy.read_text())
        self.assertIn("policy-id", self.ai(fail=True))
        duplicate.unlink()
        (self.root / "docs/20-architecture/智能体决策清单.md").unlink()
        self.assertIn("智能体决策清单", self.check(fail=True))

    def test_empty_behavior_is_not_enough(self):
        self.scaffold()
        path = "docs/30-engineering/AI编码指南.md"
        self.write(path, (self.root / path).read_text().split("## 行为准则")[0] + "## 行为准则\n")
        self.assertIn("行为准则", self.ai(fail=True))

    def test_markdown_examples(self):
        self.scaffold()
        path = self.root / "docs/30-engineering/命令清单.md"
        self.write(path, path.read_text() + "\n```bash\n# comment\n```\n~~~sh\n# example\n~~~\n")
        self.check()
        self.write(path, "# 命令\n```yaml\nstatus: current\nowner: Dev\nlast-reviewed: 2026-01-01\n```\n")
        self.assertIn("frontmatter", self.check(fail=True))

    def test_dates_names_and_reminder_consistency(self):
        self.scaffold()
        for name in ["2026-02-30-验证.md", "2026-02-20-abc.md", "2026-02-20-中文 主题.md"]:
            path = self.dev(name)
            self.assertIn(name, self.check(fail=True))
            path.unlink()
        path = self.dev("2024-02-29-接口API.md")
        for age in (6.9, 7.5):
            os.utime(path, (time.time() - age * 86400,) * 2)
            shell = self.check()
            self.assertEqual(shell, self.command(PYTHON, "scripts/docs/check_docs.py"))
            self.assertEqual(shell.count("docs:reminder:"), int(age > 7))

    def test_relative_links_and_examples(self):
        self.scaffold()
        self.write("docs/20-architecture/链接.md", "[命令](../30-engineering/命令清单.md#用法)\n"
                   "`[示例](./不存在.md)`\n[受保护](../99-archive/不存在.md)\n")
        self.check()
        self.write("docs/20-architecture/链接.md", "[失效](./旧文档.md)")
        self.assertIn("旧文档.md", self.check(fail=True))

    def test_planning_and_scaffold_preflight(self):
        blocker = self.write("docs/30-engineering", "not a directory")
        self.command(PYTHON, SCAFFOLD, "--apply", fail=True)
        self.assertFalse((self.root / "AGENTS.md").exists())
        blocker.unlink()
        self.scaffold()
        plan = self.write("docs/50-planning/2026-02-28-发布.md", """---
status: active
owner: team
last-reviewed: 2026-03-01
---
# 发布
## 目标与范围
## 里程碑与依赖
## 状态与验收
""")
        os.utime(plan, (time.time() - 8 * 86400,) * 2)
        self.assertEqual(self.check().count("docs:reminder:"), 1)
        self.write(plan, plan.read_text().replace("## 状态与验收", ""))
        self.assertIn("状态与验收", self.check(fail=True))

    def test_prototype_links(self):
        page = self.write(".trae/design/首页/index.html", "demo")
        self.scaffold("lite")
        self.check()
        self.ai()
        index = self.root / "docs/90-ui-ux/原型索引.md"
        self.write(index, index.read_text().replace("## 原型登记", "## 原型登记\n> `[示例](../../.trae/design/demo)`"))
        self.check()
        page.unlink()
        self.assertIn("链接失效", self.check(fail=True))
        self.write(index, index.read_text().replace("| 验证中 |", "| 已废弃 |"))
        page.parent.rmdir()
        self.check()

    def test_adr_generation_and_supersession(self):
        self.scaffold()
        generate = "scripts/docs/new-adr.sh"
        directory = self.root / "docs/20-architecture/decisions"
        self.command(generate, "数据库选型")
        old = directory / "0001-数据库选型.md"
        self.assertIn("# ADR-0001：数据库选型", old.read_text())
        accepted = old.read_text().replace("status: proposed", "status: accepted")
        self.write(old, accepted)
        self.command(generate, "读写 A/B & C")
        new = directory / "0002-读写-A-B-&-C.md"
        self.assertIn("# ADR-0002：读写 A/B & C", new.read_text())
        self.assertEqual(old.read_text(), accepted)
        self.check()
        self.write(old, accepted.replace("status: accepted", "status: superseded").replace('superseded-by: ""', 'superseded-by: "ADR-0002"'))
        self.assertIn("取代链", self.check(fail=True))
        self.write(new, new.read_text().replace("status: proposed", "status: accepted"))
        self.check()
        self.command(generate, "---", fail=True)
        self.write("docs/templates/ADR模板.md", "invalid")
        self.command(generate, "失败", fail=True)
        self.assertEqual(len(list(directory.iterdir())), 2)

    def test_git_scopes(self):
        def git(*args):
            return self.command("git", "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                                "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null", *args).strip()

        def changes(*args):
            return json.loads(self.command(PYTHON, CHANGES, *args))

        git("init", "-q")
        self.write("启动 文件", "start")
        git("add", ".")
        git("commit", "-qm", "initial")
        base = git("rev-parse", "HEAD")
        self.write("提交.md", "committed")
        self.write("docs/99-archive/old", "skip")
        git("add", ".")
        git("commit", "-qm", "changes")
        self.write("启动 文件", "dev")
        self.write("docs/60-marketing/info", "skip")
        git("add", ".")
        self.write("启动 文件", "watch")
        self.write("docs/99-archive/old", "changed")
        self.write("docs/70-research/draft", "skip")
        self.write("未跟踪", "new")
        self.assertEqual(changes(), {"staged": ["启动 文件"], "unstaged": ["启动 文件"], "untracked": ["未跟踪"]})
        self.assertEqual(changes("--staged"), {"staged": ["启动 文件"]})
        self.assertEqual(changes("--base", base)["committed"], ["提交.md"])
        self.assertEqual(changes("--commit", "HEAD")["committed"], ["提交.md"])
        self.assertEqual(changes("--commit", base)["committed"], ["Makefile", "启动 文件"])
        self.command(PYTHON, CHANGES, "--base", "unknown-ref", fail=True)

    def test_merge_shallow_and_rename(self):
        def git(*args):
            return self.command("git", "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                                "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null", *args)
        git("init", "-q", "-b", "main")
        self.write("old.py", "old")
        self.write("delete.py", "obsolete")
        git("add", ".")
        git("commit", "-qm", "base")
        git("checkout", "-qb", "topic")
        git("mv", "old.py", "new.py")
        (self.root / "delete.py").unlink()
        git("commit", "-qam", "rename and delete")
        git("checkout", "-q", "main")
        git("merge", "--no-ff", "-qm", "merge", "topic")
        git("clone", "--depth=1", "--no-local", "-q", self.root, "shallow")
        for script in (CHANGES, ROOT / "docs-check/scripts/changes.py"):
            diff = json.loads(self.command(PYTHON, script, "--commit", "HEAD"))
            self.assertEqual(diff["committed"], ["delete.py", "new.py", "old.py"])
            shallow = subprocess.run([PYTHON, script, "--commit", "HEAD"], cwd=self.root / "shallow",
                                     text=True, capture_output=True)
            self.assertNotEqual(shallow.returncode, 0)
            self.assertFalse(shallow.stdout)
            self.assertIn("第一父提交", shallow.stderr)

    def test_custom_bundle_and_upgrade_preflight(self):
        checker = self.write("scripts/docs/check_docs.py", "# custom checker\n")
        self.scaffold()
        scripts = checker.parent
        self.assertEqual(list(scripts.iterdir()), [checker])
        self.assertIn("版本差异", self.command(PYTHON, SCAFFOLD, "--upgrade-scripts", "--apply", fail=True))
        self.assertEqual(checker.read_text(), "# custom checker\n")
        checker.write_bytes((ROOT / "docs-scaffold/assets/scripts/check_docs.py").read_bytes())
        self.command(PYTHON, SCAFFOLD, "--upgrade-scripts")
        self.assertEqual(list(scripts.iterdir()), [checker])
        self.command(PYTHON, SCAFFOLD, "--upgrade-scripts", "--apply")
        for name in ("check_docs", "archive_record", "new_adr", "build_record"):
            self.command(PYTHON, "-B", scripts / (name + ".py"), "--help")
        self.check()
        self.ai()
