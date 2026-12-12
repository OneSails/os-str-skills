"""Exercise the new scaffold, local build wrappers, and confirmed archive in isolation."""
import hashlib
import json
import os
import re
from datetime import date, timedelta
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
PYTHON = sys.executable
CHECK = "scripts/docs/check_docs.py"
BUILD = "scripts/docs/build_record.py"
ARCHIVE = "scripts/docs/archive_record.py"


class Lifecycle(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        (self.root / "Makefile").touch()
        self.scaffold("--view", "分层设计", "--view", "接口设计", "--view", "部署架构",
                      "--module", "支付模块", "--flow", "支付回调", "--concept", "事务设计",
                      "--practice", "重试验证", "--task", "支付整改", "--storage")
        self.source = Path(f"docs/80-dev/{date.today()}-支付整改.md")
        self.dest = Path("docs/99-archive") / date.today().strftime("%Y/%m") / self.source.name
        self.note = self.read(self.source).replace(
            "列正向、边界和异常场景的预期、实际结果与证据。", "并发测试 test_callback 通过，重复通知只入账一次。")

    def command(self, *args, expected=0, env=None):
        r = subprocess.run(args, cwd=self.root, env=env, capture_output=True, text=True)
        self.assertEqual(r.returncode, expected, (args, r.stdout, r.stderr))
        return r.stdout if not expected else r.stderr

    def read(self, path):
        return (self.root / path).read_text(encoding="utf-8")

    def write(self, path, text):
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
        return target

    def scaffold(self, *args):
        self.command(PYTHON, ROOT / "docs-scaffold/scripts/scaffold.py", "--apply", *args)

    def test_topics_and_navigation(self):
        overview = self.read("docs/20-architecture/架构概览.md")
        for link in ("分层设计", "接口设计", "部署架构", "数据模型", "modules/支付模块",
                     "flows/支付回调", "cross-cutting/事务设计"):
            self.assertIn(f"](./{link}.md)", overview)
        self.assertIn("## 修改指引", self.read("docs/20-architecture/modules/支付模块.md"))
        self.assertIn("sequenceDiagram", self.read("docs/20-architecture/flows/支付回调.md"))
        self.assertIn("反例", self.read("docs/30-engineering/practices/重试验证.md"))
        self.assertIn("## 里程碑与依赖", self.read("docs/50-planning/路线图.md"))
        self.assertNotIn("里程碑与依赖", self.read("docs/50-planning/变更记录.md"))
        self.assertIn("已发布版本", self.read("docs/50-planning/变更记录.md"))
        self.assertEqual(len(list((self.root / "docs/50-planning").glob("*.md"))), 3)
        self.assertNotIn("{主题}", self.note)
        self.command(PYTHON, CHECK)
        self.command(PYTHON, CHECK, "--ai")

    def candidates(self):
        return json.loads(self.command(PYTHON, CHECK, "--candidates"))

    def mark(self, status, days=None):
        value = f"status: {status}"
        if days is not None:
            value += f"\ncompleted-at: {date.today() - timedelta(days=days)}"
        return self.write(self.source, self.note.replace("status: active", value))

    def test_candidate_dates_and_legacy(self):
        for status in ("active", "blocked", "done", "completed", "cancelled"):
            path = self.mark(status)
            os.utime(path, (0, 0))
            result = self.candidates()
            self.assertFalse(result["candidates"])
            self.assertTrue(result["review"])
        self.mark("completed", 6)
        self.assertFalse(self.candidates()["candidates"])
        self.mark("completed", 7)
        self.assertEqual(self.candidates()["candidates"][0]["source"], str(self.source))
        self.mark("cancelled", 8)
        self.assertTrue(self.candidates()["candidates"])
        self.mark("active", 8)
        self.assertFalse(self.candidates()["candidates"])
        self.mark("completed", -1)
        self.assertIn("completed-at", self.command(PYTHON, CHECK, "--candidates", expected=1))
        self.mark("active")
        legacy = "docs/50-planning/2024-03-01-旧计划.md"
        self.write(legacy, "---\nowner: team\nstatus: completed\ncompleted-at: 2024-03-02\n"
                   "last-reviewed: 2024-03-02\n---\n# 旧计划\n## 目标与范围\n## 里程碑与依赖\n## 状态与验收\n")
        self.assertEqual([x["source"] for x in self.candidates()["candidates"]], [legacy])

    def approval(self):
        self.mark("completed", 7)
        item = self.candidates()["candidates"][0]
        return [PYTHON, ARCHIVE, "--source", self.source, "--sha256", item["sha256"], "--destination", self.dest,
                "--evidence", "test_callback 通过"]

    def test_confirmed_move_and_reference(self):
        cmd = self.approval()
        self.command(*cmd, "--only", expected=2)
        self.assertFalse((self.root / self.dest).exists())
        before = self.read(self.source).split("\n---\n", 1)[1]
        target = "docs/20-architecture/modules/支付模块.md"
        self.write(target, f"---\nstatus: current\nowner: dev\nlast-reviewed: {date.today()}\n---\n"
                           "# 支付模块\n## 回调幂等\n同一流水只入账一次，见 test_callback。\n")
        self.command(*cmd, "--confirmed", "--target", target, "回调幂等",
                     hashlib.sha256(self.read(target).encode()).hexdigest())
        self.assertFalse((self.root / self.source).exists())
        archived = self.read(self.dest)
        self.assertEqual(archived.split("\n---\n", 1)[1], before)
        self.assertIn("status: historical", archived)
        self.assertIn("modules/支付模块.md", archived)
        self.assertFalse(self.candidates()["candidates"])
        self.command(PYTHON, CHECK)

    def test_block_changed_source_references_and_collision(self):
        cmd = self.approval() + ["--confirmed", "--only"]
        self.write(self.source, self.read(self.source) + "\n新事实")
        self.assertIn("已变", self.command(*cmd, expected=1))
        self.mark("completed", 7)
        original = self.read("README.md")
        self.write("README.md", f"[仍在使用]({quote(str(self.source))})")
        self.assertIn("活跃引用", self.command(*cmd, expected=1))
        self.write("README.md", original)
        self.write(self.dest, "旧档案")
        self.assertIn("同名", self.command(*cmd, expected=1))
        self.assertEqual(self.read(self.dest), "旧档案")
        self.assertTrue((self.root / self.source).exists())

    def records(self):
        return sorted((self.root / "docs/40-operations/builds").rglob("*.md"))

    def build(self, program, version="v1", expected=0):
        return self.command(PYTHON, BUILD, "--name", "pay", "--version", version, "--artifact", "pay.zip",
                            "--", PYTHON, "-c", program, expected=expected)

    def test_package_provenance_and_noop(self):
        self.command("git", "init", "-q")
        self.command("git", "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                     "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null",
                     "commit", "--allow-empty", "-qm", "base")
        head = self.command("git", "rev-parse", "HEAD").strip()
        old = self.read("docs/50-planning/变更记录.md")
        self.build("open('pay.zip','wb').write(b'one') # do-not-log")
        record, = self.records()
        body = self.read(record)
        self.assertIn(head, body)
        self.assertIn(hashlib.sha256(b"one").hexdigest(), body)
        self.assertNotIn("do-not-log", body)
        self.build("pass")
        self.assertEqual(self.read(record), body)
        self.assertIn("旧文件", self.build("pass", "v2", 1))
        self.build("open('pay.zip','wb').write(b'two')")
        self.assertEqual(len(self.records()), 2)
        self.assertEqual(self.read("docs/50-planning/变更记录.md"), old)
        self.command(PYTHON, CHECK)

    def test_failure_and_missing_artifacts(self):
        self.build("raise SystemExit(23)", expected=23)
        self.build("pass", expected=1)
        self.build("print('skip')", "../bad", 2)
        self.command(PYTHON, BUILD, "--name", "pay", "--version", "v1", "--artifact", "docs/99-archive/out",
                     "--", PYTHON, "-c", "raise SystemExit(9)", expected=1)
        self.assertFalse(self.records())

    def test_docker_build_and_buildx_without_daemon(self):
        fake = self.write("bin/docker", """#!/usr/bin/env python3
import sys
from pathlib import Path
assert sys.argv.count('--iidfile') == 1
if '--fail' in sys.argv:
    sys.exit(17)
if '--missing' not in sys.argv:
    Path(sys.argv[sys.argv.index('--iidfile')+1]).write_text('sha256:' + '1'*64)
""")
        fake.chmod(0o755)
        env = dict(os.environ, PATH=str(fake.parent) + os.pathsep + os.environ["PATH"])
        cmd = [PYTHON, BUILD, "--name", "api", "--version", "v1", "--", "docker"]
        self.command(*cmd, "build", "--fail", ".", expected=17, env=env)
        self.command(*cmd, "build", "--missing", ".", expected=1, env=env)
        self.assertFalse(self.records())
        self.command(*cmd, "build", "--build-arg", "SECRET=do-not-log", ".", env=env)
        self.command(*cmd, "buildx", "build", ".", env=env)
        record, = self.records()
        self.assertNotIn("do-not-log", self.read(record))
        self.assertIn("docker-iid", self.read(record))
        self.command(PYTHON, CHECK, "--builds")
        self.command(PYTHON, CHECK)

    def test_partial_candidate_failure(self):
        self.mark("completed", 8)
        self.write("docs/80-dev/2020-01-01-待核实.md", self.note.replace("active", "unknown"))
        self.write("docs/80-dev/2020-01-01-错误.md", self.note.replace("active", "completed\ncompleted-at: bad"))
        self.write("docs/80-dev/2020-01-01-还未到期.md",
                   self.note.replace("active", f"completed\ncompleted-at: {date.today()}"))
        result = subprocess.run([PYTHON, CHECK, "--candidates"], cwd=self.root, text=True, capture_output=True)
        self.assertEqual(result.returncode, 1)
        report = json.loads(result.stdout)
        for key in ("candidates", "errors", "review", "pending"):
            self.assertEqual(len(report[key]), 1)
        self.assertEqual(report["candidates"][0]["source"], str(self.source))
        self.assertIn("错误", report["errors"][0]["source"])

    def test_archive_quality_and_fingerprints(self):
        target = "docs/20-architecture/modules/支付模块.md"
        for draft in (target, "docs/README.md", "docs/00-context/硬约束.md", "docs/20-architecture/架构概览.md"):
            self.assertIn("status: draft", self.read(draft))
            self.assertNotIn("last-reviewed:", self.read(draft))
        cmd = [*self.approval(), "--confirmed", "--target", target, "代码入口"]
        def digest():
            return hashlib.sha256(self.read(target).encode()).hexdigest()
        self.assertIn("已核实", self.command(*cmd, digest(), expected=1))
        for title in ("其他章节", "代码入口"):
            self.write(target, f"---\nstatus: current\nowner: dev\nlast-reviewed: {date.today()}\n---\n"
                               f"# 支付\n## {title}\n")
            self.command(*cmd, digest(), expected=1)
        self.write(target, self.read(target) + "src/pay.py 的 notify 函数接收回调。\n")
        approved = digest()
        self.write(target, self.read(target) + "又一次修改\n")
        self.assertIn("目标已变", self.command(*cmd, approved, expected=1))
        self.assertTrue((self.root / self.source).exists())
        self.assertFalse((self.root / self.dest).exists())
        self.write(target, self.read(target).replace(str(date.today()), "2099-12-31"))
        self.assertIn("last-reviewed", self.command(PYTHON, CHECK, expected=1))

    def test_unfilled_template_not_archivable(self):
        self.note = self.read(self.source)
        cmd = self.approval()
        self.assertIn("模板", self.command(*cmd, "--confirmed", "--only", expected=1))
        self.assertTrue((self.root / self.source).exists())

    def test_references_and_archive_only(self):
        cmd = [*self.approval(), "--confirmed", "--only"]
        self.write("CONTRIBUTING.md", f"[工作]({quote(str(self.source))}#验收)")
        self.assertIn("CONTRIBUTING", self.command(*cmd, expected=1))
        self.write("CONTRIBUTING.md", f"```text\n[示例]({self.source})\n```\n`{self.source.name}`")
        self.write("docs/custom/指南.md", f"[任务][ref]\n\n[ref]: ../80-dev/{self.source.name}")
        self.assertIn("指南", self.command(*cmd, expected=1))
        self.write("docs/custom/指南.md", f"[同名](./{self.source.name})")
        self.write("docs/custom/" + self.source.name, "同名文档")
        self.command(*cmd)
        self.command(PYTHON, CHECK)
        self.assertIn("superseded-by: []", self.read(self.dest))
        self.write("CONTRIBUTING.md", f"[已失效]({self.source})")
        self.assertIn("CONTRIBUTING", self.command(PYTHON, CHECK, expected=1))

    def test_build_tampering_and_artifact(self):
        self.build("open('pay.zip','wb').write(b'one')")
        self.build("from pathlib import Path; Path('pay.zip').touch()", "v2", 1)
        self.build("open('pay.zip','wb').write(b'one')", "v2", 1)
        record, = self.records()
        page = record.relative_to(self.root)
        self.command(PYTHON, CHECK, "--build", page, "--artifact", "pay.zip")
        self.write("pay.zip", "two")
        self.command(PYTHON, CHECK, "--build", page, "--artifact", "pay.zip", expected=1)
        original = record.read_text()
        for field in ("built-at", "git-head", "digest"):
            value = "sha256:" + "0" * 64 if field == "digest" else "bad"
            record.write_text(re.sub("^" + field + ": .*", field + ": " + value, original, flags=re.M))
            self.command(PYTHON, CHECK, "--builds", expected=1)
        record.write_text(original + "\nmodified\n")
        self.command(PYTHON, CHECK, "--builds", expected=1)
        record.write_text(original)
        self.command(PYTHON, CHECK, "--builds")
        record.rename(record.with_name("other.md"))
        self.command(PYTHON, CHECK, "--builds", expected=1)

    def test_push_blocked_before_docker(self):
        fake = self.write("bin/docker", "#!/bin/sh\ntouch invoked\n")
        fake.chmod(0o755)
        for extra in (["--push"], ["--output=type=registry"], ["-o", "type=image,push=true"],
                      ["-otype=registry"], ["--push=true"]):
            self.command(PYTHON, BUILD, "--name", "pay", "--version", "v1", "--", fake,
                         "buildx", "build", *extra, ".", expected=1)
        self.assertFalse((self.root / "invoked").exists())

    def test_daily_checks_skip_historical_build_tree(self):
        for i in range(100):
            self.write(f"docs/40-operations/builds/pay/v{i}/bad.md", f"[旧链接]({self.source})").write_bytes(b"\xff")
        self.command(PYTHON, CHECK)
        self.command(PYTHON, CHECK, "--ai")
        self.command(*self.approval(), "--confirmed", "--only")
        self.command(PYTHON, CHECK, "--builds", expected=1)

    def test_fix_sync_archive_and_package(self):
        # A small, real replay regression. Keep the same knowledge at the one-week review.
        self.command("git", "init", "-q")
        self.write("pay.py", "def total(events):\n    return len(events)\n")
        self.write("test_replay.py", "from pay import total\nassert total(['a', 'a', 'b']) == 2\n")
        self.command("git", "add", "pay.py", "test_replay.py")
        self.command("git", "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                     "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null", "commit", "-qm", "base")
        self.command(PYTHON, "-B", "test_replay.py", expected=1)
        self.write("pay.py", "def total(events):\n    return len(set(events))\n")
        self.command(PYTHON, "-B", "test_replay.py")
        self.command("git", "add", "pay.py")
        for skill in ("docs-check", "docs-sync"):
            diff = self.command(PYTHON, ROOT / skill / "scripts/changes.py", "--staged")
            self.assertEqual(json.loads(diff)["staged"], ["pay.py"])
        module = "docs/20-architecture/modules/支付模块.md"
        reviewed = date.today() - timedelta(days=7)
        fact = self.write(module, f"---\nstatus: current\nowner: dev\nlast-reviewed: {reviewed}\n---\n"
                          "# 支付模块\n## 回调去重\n同一批次按事件编号去重。不同批次独立计数。\n"
                          "## 修改指引\n修改 `pay.py` 的 `total`。执行 `python3 test_replay.py`，应返回 0。\n")
        snapshot = fact.read_bytes()
        source = Path(f"docs/80-dev/{reviewed}-回调修复.md")
        self.write(source, f"---\nowner: dev\nstatus: completed\ncompleted-at: {reviewed}\n---\n"
                           "# 回调修复\n## 问题与目标\n消除重复计数。\n## 当前实际情况\n同批次 a,a,b 计为 3。\n"
                           "## 优化方案\n按事件编号去重。test_replay.py 已通过。已同步支付模块回调去重章节，无遗留。\n")
        self.command(PYTHON, CHECK)
        self.command(PYTHON, CHECK, "--ai")
        item, = self.candidates()["candidates"]
        sha = hashlib.sha256(snapshot).hexdigest()
        dest = self.dest.with_name(source.name)
        self.command(PYTHON, ARCHIVE, "--source", source, "--sha256", item["sha256"], "--confirmed",
                     "--destination", dest, "--evidence", "test_replay.py 通过",
                     "--target", module, "回调去重", sha, "--target", module, "修改指引", sha)
        self.assertEqual(fact.read_bytes(), snapshot)
        self.assertIn(sha, self.read(dest))
        self.assertEqual(self.candidates()["candidates"], [])
        self.command(PYTHON, BUILD, "--name", "pay", "--version", "v1", "--artifact", "pay.zip",
                     "--", PYTHON, "-m", "zipfile", "-c", "pay.zip", "pay.py")
        record, = self.records()
        self.command(PYTHON, CHECK, "--build", record.relative_to(self.root), "--artifact", "pay.zip")
        self.command(PYTHON, CHECK)
