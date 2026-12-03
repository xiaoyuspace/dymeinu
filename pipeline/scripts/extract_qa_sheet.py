"""视觉质检抽帧工具：从成片按固定时间间隔生成 4x4 视觉联系表及尾帧图，供 qa-compliance 审查锁脸、泪痣与手指自然度。"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path


def run_cmd(cmd: list[str]) -> subprocess.CompletedProcess[str]:
    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if res.returncode != 0:
        raise RuntimeError(f"命令失败 ({res.returncode}): {' '.join(cmd)}\n{res.stderr}")
    return res


def probe_video(video: Path) -> dict:
    res = run_cmd(
        [
            "ffprobe",
            "-v",
            "error",
            "-print_format",
            "json",
            "-show_format",
            "-show_streams",
            str(video),
        ]
    )
    return json.loads(res.stdout)


def make_qa_sheet(video: Path, out_sheet: Path, cols: int = 4, rows: int = 4) -> dict:
    if not video.exists():
        raise FileNotFoundError(f"视频文件不存在: {video}")
    meta = probe_video(video)
    duration = max(float(meta["format"].get("duration", 1.0)), 0.5)
    total_frames = cols * rows
    fps_val = total_frames / duration

    out_sheet.parent.mkdir(parents=True, exist_ok=True)
    vf = f"fps={fps_val:.4f},scale=360:-1,tile={cols}x{rows}"
    run_cmd(
        [
            "ffmpeg",
            "-y",
            "-i",
            str(video),
            "-vf",
            vf,
            "-frames:v",
            "1",
            "-q:v",
            "2",
            str(out_sheet),
        ]
    )

    vstream = next((s for s in meta.get("streams", []) if s.get("codec_type") == "video"), {})
    return {
        "video": str(video),
        "qa_sheet": str(out_sheet),
        "duration_sec": round(duration, 2),
        "width": vstream.get("width"),
        "height": vstream.get("height"),
        "fps": vstream.get("r_frame_rate"),
    }


def extract_last_frame(video: Path, out_frame: Path) -> Path:
    """提取视频末尾清晰帧，用于 Meta Muse 第二段续接参考图。"""
    out_frame.parent.mkdir(parents=True, exist_ok=True)
    run_cmd(
        [
            "ffmpeg",
            "-y",
            "-sseof",
            "-0.2",
            "-i",
            str(video),
            "-frames:v",
            "1",
            "-q:v",
            "2",
            str(out_frame),
        ]
    )
    return out_frame


def main() -> int:
    parser = argparse.ArgumentParser(description="生成 4x4 质检联系表或抽取续接尾帧")
    parser.add_argument("--video", required=True, help="目标视频路径")
    parser.add_argument("--out-sheet", required=True, help="4x4 质检联系表输出路径")
    parser.add_argument("--out-last-frame", default=None, help="可选：同时提取续接尾帧")
    args = parser.parse_args()

    try:
        info = make_qa_sheet(Path(args.video), Path(args.out_sheet))
        if args.out_last_frame:
            last_p = extract_last_frame(Path(args.video), Path(args.out_last_frame))
            info["last_frame"] = str(last_p)
    except Exception as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1

    print(json.dumps(info, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
