#!/usr/bin/env python3
"""自动化1：扫描 01_原始资料，提炼 02 干货卡片，并按 SHA-256 去重。"""
from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "01_原始资料"
CARD_DIR = ROOT / "02_高价值干货"
SCRIPT_DIR = ROOT / "_scripts"
PROCESSED_LOG = SCRIPT_DIR / "processed.log"
PENDING_FILE = SCRIPT_DIR / "pending_transcribe.md"
DAILY_LOG = SCRIPT_DIR / "daily_operation_log.md"
SAMPLE_SOURCE = RAW_DIR / "20261214_内部_个人知识库本地共享与Agent使用规范.md"
SAMPLE_TARGET = CARD_DIR / "20261214_个人知识库本地共享与Agent使用规范_内部.md"
TEXT_SUFFIXES = {".md", ".txt"}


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


def append_pending(source: str, reason: str) -> None:
    SCRIPT_DIR.mkdir(parents=True, exist_ok=True)
    if not PENDING_FILE.exists():
        PENDING_FILE.write_text("# 待人工转写 / 提取清单\n\n", encoding="utf-8")
    content = PENDING_FILE.read_text(encoding="utf-8")
    line = f"- `{source}`：{reason}"
    if line not in content:
        with PENDING_FILE.open("a", encoding="utf-8", newline="\n") as handle:
            handle.write(line + "\n")


def append_daily(summary: dict[str, int]) -> None:
    SCRIPT_DIR.mkdir(parents=True, exist_ok=True)
    if not DAILY_LOG.exists():
        DAILY_LOG.write_text("# 知识库每日运行日志\n\n", encoding="utf-8")
    stamp = datetime.now().isoformat(timespec="seconds")
    with DAILY_LOG.open("a", encoding="utf-8", newline="\n") as handle:
        handle.write(
            f"- {stamp} auto1：扫描={summary['scanned']}，新建={summary['created']}，"
            f"已存在={summary['existing']}，去重跳过={summary['skipped_processed']}，"
            f"待转写={summary['pending']}，错误={summary['errors']}\n"
        )


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace").strip()


def title_from(source: Path, text: str) -> str:
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("# "):
            return stripped[2:].strip()
    return source.stem


def build_card(source: Path, text: str, rel_source: str) -> str:
    title = title_from(source, text)
    today = datetime.now().date().isoformat()
    points = []
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith(("- ", "* ")) and len(points) < 8:
            points.append(stripped[2:].strip())
    if not points:
        points = ["待人工补充核心要点"]
    point_text = "\n".join(f"  {idx}. {item}" for idx, item in enumerate(points, 1))
    return (
        f"# {title}\n\n"
        f"- **文号/来源**：{source.stem}\n"
        f"- **原文路径**：`{rel_source}`\n"
        f"- **发布日期**：{today}\n"
        f"- **生效状态**：待确认\n"
        f"- **适用场景**：待人工归类\n"
        f"- **核心要点**：\n{point_text}\n"
        f"- **原文依据**：`{rel_source}`\n"
        f"- **易错点/备注**：自动提炼初稿，需人工核对来源、数字、日期与结论。\n"
        f"- **提炼日期**：{today}\n"
        f"- **复核状态**：待复核\n"
        f"- **标签**：#自动提炼\n\n"
        f"## 版本记录\n\n| 日期 | 版本 | 修改人 | 修改摘要 |\n"
        f"|---|---|---|---|\n| {today} | v1 | auto1_extract.py | 首次自动提炼 |\n"
    )


def run(sample_only: bool = False) -> dict[str, int]:
    summary = {"scanned": 0, "created": 0, "existing": 0, "skipped_processed": 0, "pending": 0, "errors": 0}
    processed = load_processed()
    if not RAW_DIR.exists() or not CARD_DIR.exists():
        raise FileNotFoundError("01_原始资料 或 02_高价值干货 目录不存在")
    CARD_DIR.mkdir(parents=True, exist_ok=True)
    sources = [SAMPLE_SOURCE] if sample_only else sorted(
        [p for p in RAW_DIR.iterdir() if p.is_file() and not p.name.startswith("_") and not p.name.startswith(".")]
    )
    for source in sources:
        summary["scanned"] += 1
        rel_source = source.relative_to(ROOT).as_posix()
        try:
            digest = sha256_file(source)
            if processed.get(rel_source) == digest:
                summary["skipped_processed"] += 1
                continue
            if source.suffix.lower() not in TEXT_SUFFIXES:
                summary["pending"] += 1
                append_pending(rel_source, "当前脚本仅直接提取 .md/.txt，需 OCR 或专用解析")
                append_processed(rel_source, digest, "", "pending_transcribe")
                continue
            text = read_text(source)
            if not text:
                summary["pending"] += 1
                append_pending(rel_source, "文本为空，需人工检查")
                append_processed(rel_source, digest, "", "pending_empty")
                continue
            if source.resolve() == SAMPLE_SOURCE.resolve():
                target = SAMPLE_TARGET
            else:
                date = datetime.now().strftime("%Y%m%d")
                target = CARD_DIR / f"{date}_{source.stem}.md"
            rel_target = target.relative_to(ROOT).as_posix()
            if target.exists():
                summary["existing"] += 1
                append_processed(rel_source, digest, rel_target, "existing")
            else:
                target.write_text(build_card(source, text, rel_source), encoding="utf-8", newline="\n")
                summary["created"] += 1
                append_processed(rel_source, digest, rel_target, "created")
        except Exception as exc:  # noqa: BLE001
            summary["errors"] += 1
            append_processed(rel_source, "ERROR", "", f"error:{type(exc).__name__}:{exc}")
    append_daily(summary)
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="自动提炼 01 原始资料到 02 干货卡片")
    parser.add_argument("--sample", action="store_true", help="只处理既定样例文件")
    args = parser.parse_args()
    result = run(sample_only=args.sample)
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()
