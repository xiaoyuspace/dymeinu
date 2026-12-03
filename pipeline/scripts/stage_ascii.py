"""将含中文路径的参考图安全复制到纯 ASCII 临时目录，避免 Meta Muse 上传报 400 错误。"""
from __future__ import annotations

import argparse
import re
import shutil
import sys
import tempfile
from pathlib import Path


def default_ascii_stage_dir() -> Path:
    return Path(tempfile.gettempdir()) / "muse_stage"


def sanitize_ascii_name(name: str) -> str:
    """将文件名规范化为纯 ASCII 字符。"""
    cleaned = re.sub(r"[^A-Za-z0-9._-]", "_", name)
    return cleaned or "ref_image.jpg"


def stage_file(src: Path, stage_dir: Path, target_name: str | None = None) -> Path:
    if not src.exists():
        raise FileNotFoundError(f"源文件不存在: {src}")
    stage_dir.mkdir(parents=True, exist_ok=True)
    final_name = sanitize_ascii_name(target_name or src.name)
    dst = stage_dir / final_name
    shutil.copy2(src, dst)
    # 二次确认目标路径完全为 ASCII
    str(dst).encode("ascii")
    return dst


def main() -> int:
    parser = argparse.ArgumentParser(description="将参考图安全中转至纯 ASCII 路径")
    parser.add_argument("--src", required=True, help="原始参考图路径")
    parser.add_argument(
        "--stage-dir",
        default=str(default_ascii_stage_dir()),
        help="纯 ASCII 目标目录（默认系统临时目录/muse_stage）",
    )
    parser.add_argument("--name", default=None, help="可选的纯 ASCII 输出文件名")
    args = parser.parse_args()

    try:
        dst = stage_file(Path(args.src), Path(args.stage_dir), args.name)
    except Exception as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1

    print(dst.as_posix())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
