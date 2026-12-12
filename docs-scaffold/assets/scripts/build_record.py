#!/usr/bin/env python3
"""Wrap one local build and record verified output, without publishing it."""
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

sys.dont_write_bytecode = True
from check_docs import BUILDS, LABEL, artifact_path, build_key, check_build, file_digest, render_build, safe


def label(value):
    if not re.fullmatch(LABEL, value):
        raise argparse.ArgumentTypeError("请使用简短的组件名或版本号，不能包含路径或空格")
    return value


def revision():
    try:
        result = subprocess.run(["git", "rev-parse", "--verify", "HEAD"], capture_output=True, text=True)
    except FileNotFoundError:
        return "unknown"
    value = result.stdout.strip()
    return value if re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", value) else "unknown"


def check_docker_options(options):
    for index, value in enumerate(options):
        flag, _, arg = value.partition("=")
        if flag in {"--iidfile", "--check", "--call", "--help", "--print"}:
            raise ValueError("Docker 构建由钩子管理 --iidfile，需要实际产出镜像")
        if flag == "--push" and arg.lower() not in {"false", "0"}:
            raise ValueError("请将 Docker 推送与本地打包分开")
        if flag == "--output" or value.startswith("-o"):
            output = value.removeprefix("--output" if flag == "--output" else "-o").removeprefix("=")
            if not output and index + 1 < len(options):
                output = options[index + 1]
            for entry in output.lower().replace('"', "").split(","):
                key, _, setting = entry.strip().replace(" ", "").partition("=")
                if (key == "type" and setting == "registry") or (
                        key == "push" and setting not in {"false", "0"}):
                    raise ValueError("请将 Docker 推送与本地打包分开")


def persist(directory, name, version, kind, digest, head, changed):
    now = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    destination = safe(directory / f"{build_key(kind, head, digest)}.md")
    body = render_build(name, version, kind, digest, head, now)
    if not changed and not destination.is_file():
        raise ValueError("本次命令未更新指定产物，拒绝为旧文件创建新凭据")
    directory.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=directory) as temp:
        temp.write(body)
        temp.flush()
        try:
            os.link(temp.name, destination)
        except FileExistsError:
            check_build(destination)
    print(f"docs:built: {destination}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--name", type=label, required=True, help="component, e.g. api")
    parser.add_argument("--version", type=label, required=True)
    parser.add_argument("--artifact", type=Path, help="relative output file of a non-Docker build")
    parser.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    cmd = args.command
    if len(cmd) < 2 or cmd[0] != "--":
        parser.error("请在 -- 后传入实际构建命令")
    cmd = cmd[1:]
    directory = safe(BUILDS / args.name / args.version)
    if not safe(Path("docs/README.md")).is_file():
        parser.error("请从已初始化文档的项目根目录运行")
    docker = Path(cmd[0]).name == "docker"
    if docker:
        if cmd[1:2] == ["build"]:
            insert = 2
        elif cmd[1:3] == ["buildx", "build"]:
            insert = 3
        else:
            parser.error("只接受 docker build 或 docker buildx build")
        if args.artifact:
            parser.error("Docker 构建不接受 --artifact")
        check_docker_options(cmd[insert:])
    elif args.artifact is None:
        parser.error("普通打包命令需要 --artifact 指定输出文件")
    else:
        before = None
        if artifact_path(args.artifact).exists():
            if not args.artifact.is_file():
                raise ValueError("请指定单个输出文件")
            if args.artifact.stat().st_size:
                before = file_digest(args.artifact)
    head = revision()
    with tempfile.TemporaryDirectory() as tmp:
        if docker:
            iid = Path(tmp) / "image.id"
            cmd[insert:insert] = ["--iidfile", str(iid)]
        result = subprocess.run(cmd)
        if result.returncode:
            return result.returncode if result.returncode > 0 else 128 - result.returncode
        try:
            if docker:
                if not iid.is_file() or iid.is_symlink():
                    raise ValueError("缺少 Docker 产物标识")
                digest = iid.read_text(encoding="ascii").strip()
                if not re.fullmatch(r"sha256:[0-9a-f]{64}", digest):
                    raise ValueError("Docker 产物标识无效")
                kind = "docker-iid"
            else:
                digest = file_digest(args.artifact)
                kind = "file-sha256"
            changed = docker or before != digest
            persist(directory, args.name, args.version, kind, digest, head, changed)
        except (ValueError, OSError) as exc:
            sys.exit(f"构建命令已成功，凭据写入失败，请勿盲目重试发布操作。{exc}")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError) as exc:
        sys.exit(f"docs:build: {exc}")
