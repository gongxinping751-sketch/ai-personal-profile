#!/usr/bin/env python3
"""将本地 Vault 镜像到 GitHub 仓库 knowledge-vault/ 子目录，不覆盖仓库根目录文件。"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# 默认走 ssh.github.com:443；当 443 端口不可达时，可通过环境变量 KB_MIRROR_REPO 覆盖为标准 22 通道。
REPO = os.environ.get(
    "KB_MIRROR_REPO",
    "ssh://git@ssh.github.com:443/gongxinping751-sketch/ai-personal-profile.git",
)
BRANCH = "main"
SUBDIR = "knowledge-vault"
EXCLUDE_DIRS = {".git", ".workbuddy", "__pycache__", ".obsidian", ".trash"}


def run(args: list[str], cwd: Path | None = None, env: dict[str, str] | None = None) -> str:
    proc = subprocess.run(args, cwd=cwd, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if proc.returncode != 0:
        raise RuntimeError(f"命令失败: {' '.join(args)}\n{proc.stderr.strip()}")
    return proc.stdout.strip()


def copy_vault(source: Path, target: Path) -> int:
    if target.exists():
        shutil.rmtree(target)
    target.mkdir(parents=True, exist_ok=True)
    count = 0
    for item in source.iterdir():
        if item.name in EXCLUDE_DIRS:
            continue
        dest = target / item.name
        if item.is_dir():
            shutil.copytree(item, dest, ignore=shutil.ignore_patterns(*EXCLUDE_DIRS))
            count += sum(1 for p in dest.rglob("*") if p.is_file())
        else:
            shutil.copy2(item, dest)
            count += 1
    return count


def main() -> None:
    parser = argparse.ArgumentParser(description="同步本地知识库到 GitHub knowledge-vault 子目录")
    parser.add_argument("--dry-run", action="store_true", help="只克隆并生成差异，不提交、不推送")
    parser.add_argument("--ssh-key", default=str(Path.home() / ".ssh" / "github_knowledge_vault"), help="SSH 私钥路径")
    args = parser.parse_args()

    env = os.environ.copy()
    env["GIT_SSH_COMMAND"] = f"ssh -i \"{args.ssh_key}\" -o IdentitiesOnly=yes -o StrictHostKeyChecking=accept-new"
    temp = Path(tempfile.mkdtemp(prefix="xinsong_knowledge_sync_"))
    repo_dir = temp / "repo"
    try:
        run(["git", "clone", "--branch", BRANCH, "--single-branch", REPO, str(repo_dir)], env=env)
        run(["git", "config", "user.name", "gongxinping751-sketch"], cwd=repo_dir)
        run(["git", "config", "user.email", "gongxinping751-sketch@users.noreply.github.com"], cwd=repo_dir)
        lfs = shutil.which("git-lfs")
        if lfs:
            run(["git", "lfs", "install"], cwd=repo_dir, env=env)
        root_files_before = sorted(p.name for p in repo_dir.iterdir() if p.name != ".git")
        target = repo_dir / SUBDIR
        copied = copy_vault(ROOT, target)
        run(["git", "add", "--", SUBDIR], cwd=repo_dir)
        status = run(["git", "status", "--porcelain", "--", SUBDIR], cwd=repo_dir)
        result = {"temp_dir": str(temp), "copied_files": copied, "changed": bool(status), "pushed": False}
        if not status:
            result["commit"] = None
            result["message"] = "no_changes"
        elif args.dry_run:
            result["message"] = "dry_run"
        else:
            run(["git", "commit", "-m", "Sync knowledge vault mirror"], cwd=repo_dir)
            commit = run(["git", "rev-parse", "HEAD"], cwd=repo_dir)
            run(["git", "push", "origin", BRANCH], cwd=repo_dir, env=env)
            root_files_after = sorted(p.name for p in repo_dir.iterdir() if p.name != ".git" and p.name != SUBDIR)
            root_files_before_without_subdir = [x for x in root_files_before if x != SUBDIR]
            if root_files_after != root_files_before_without_subdir:
                raise RuntimeError("检测到仓库根目录文件发生变化，已停止")
            result.update({"pushed": True, "commit": commit, "message": "pushed"})
        print(json.dumps(result, ensure_ascii=False))
    finally:
        if not args.dry_run:
            shutil.rmtree(temp, ignore_errors=True)


if __name__ == "__main__":
    main()
