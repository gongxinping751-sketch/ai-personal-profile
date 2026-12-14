#!/usr/bin/env python3
"""自动化2：仅从 02 已复核干货归纳 03 模板，并按 SHA-256 去重。"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CARD_DIR = ROOT / "02_高价值干货"
TEMPLATE_DIR = ROOT / "03_模板库"
SCRIPT_DIR = ROOT / "_scripts"
PROCESSED_LOG = SCRIPT_DIR / "auto2_processed.log"
DAILY_LOG = SCRIPT_DIR / "daily_operation_log.md"
REVIEW_MARKER = "**复核状态**：已复核"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_processed() -> dict[str, str]:
    if not PROCESSED_LOG.exists():
        return {}
    result: dict[str, str] = {}
    for line in PROCESSED_LOG.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        parts = line.split("\t")
        if len(parts) >= 2:
            result[parts[1]] = parts[0]
    return result


def append_processed(source: str, digest: str, target: str, status: str) -> None:
    SCRIPT_DIR.mkdir(parents=True, exist_ok=True)
    with PROCESSED_LOG.open("a", encoding="utf-8", newline="\n") as handle:
        handle.write(f"{digest}\t{source}\t{datetime.now().isoformat(timespec='seconds')}\t{target}\t{status}\n")


def append_daily(summary: dict[str, int]) -> None:
    SCRIPT_DIR.mkdir(parents=True, exist_ok=True)
    if not DAILY_LOG.exists():
        DAILY_LOG.write_text("# 知识库每日运行日志\n\n", encoding="utf-8")
    stamp = datetime.now().isoformat(timespec="seconds")
    with DAILY_LOG.open("a", encoding="utf-8", newline="\n") as handle:
        handle.write(
            f"- {stamp} auto2：扫描={summary['scanned']}，已复核={summary['reviewed']}，"
            f"新建={summary['created']}，更新={summary['updated']}，"
            f"去重跳过={summary['skipped_processed']}，错误={summary['errors']}\n"
        )


def safe_name(text: str) -> str:
    cleaned = re.sub(r"[\\/:*?\"<>|#]+", "_", text).strip(" _")
    return cleaned[:60] or "未命名"


def extract_points(text: str) -> list[str]:
    points: list[str] = []
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith(("- ", "* ")) and len(points) < 12:
            points.append(stripped[2:].strip())
    return points or ["待人工补充可复用步骤"]


def title_of(text: str, fallback: str) -> str:
    for line in text.splitlines():
        if line.strip().startswith("# "):
            return line.strip()[2:].strip()
    return fallback


def build_template(source: Path, text: str, rel_source: str) -> tuple[str, str]:
    title = title_of(text, source.stem)
    topic = safe_name(title)
    target = TEMPLATE_DIR / f"模板_自动归纳_{topic}.md"
    today = datetime.now().date().isoformat()
    points = "\n".join(f"{idx}. {item}" for idx, item in enumerate(extract_points(text), 1))
    content = (
        f"# 模板 · {title}\n\n"
        f"> 来源：`{rel_source}`\n"
        f"> 生成日期：{today}｜ 版本：v1 ｜ 状态：待实战验证\n\n"
        f"## 可复用步骤\n\n{points}\n\n"
        f"## 使用边界\n\n- 本模板由已复核干货自动归纳，仍需人工检查适用场景。\n"
        f"- 不得把待复核干货直接用于对外话术。\n\n"
        f"## 版本记录\n\n| 日期 | 版本 | 修改人 | 修改摘要 |\n"
        f"|---|---|---|---|\n| {today} | v1 | auto2_synthesize.py | 首次自动归纳 |\n"
    )
    return target, content


def run() -> dict[str, int]:
    summary = {"scanned": 0, "reviewed": 0, "created": 0, "updated": 0, "skipped_processed": 0, "errors": 0}
    if not CARD_DIR.exists() or not TEMPLATE_DIR.exists():
        raise FileNotFoundError("02_高价值干货 或 03_模板库 目录不存在")
    TEMPLATE_DIR.mkdir(parents=True, exist_ok=True)
    processed = load_processed()
    for source in sorted(CARD_DIR.glob("*.md")):
        if source.name.startswith("_"):
            continue
        summary["scanned"] += 1
        rel_source = source.relative_to(ROOT).as_posix()
        try:
            text = source.read_text(encoding="utf-8", errors="replace")
            if REVIEW_MARKER not in text:
                continue
            summary["reviewed"] += 1
            digest = sha256_file(source)
            if processed.get(rel_source) == digest:
                summary["skipped_processed"] += 1
                continue
            target, content = build_template(source, text, rel_source)
            rel_target = target.relative_to(ROOT).as_posix()
            if target.exists():
                today = datetime.now().date().isoformat()
                with target.open("a", encoding="utf-8", newline="\n") as handle:
                    handle.write(
                        f"\n## 自动归纳补充（{today}）\n\n"
                        f"- 新增来源：`{rel_source}`\n"
                        f"- 补充要点：\n"
                    )
                    for item in extract_points(text):
                        handle.write(f"  - {item}\n")
                summary["updated"] += 1
                status = "updated"
            else:
                target.write_text(content, encoding="utf-8", newline="\n")
                summary["created"] += 1
                status = "created"
            append_processed(rel_source, digest, rel_target, status)
        except Exception as exc:  # noqa: BLE001
            summary["errors"] += 1
            append_processed(rel_source, "ERROR", "", f"error:{type(exc).__name__}:{exc}")
    append_daily(summary)
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="从 02 已复核干货归纳 03 模板")
    parser.parse_args()
    print(json.dumps(run(), ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()
