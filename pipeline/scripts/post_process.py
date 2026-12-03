"""本地 FFmpeg 后期精修脚本：分段裁剪拼接、9:16 1080x1920 规范化、BGM 卡点混音与响度归一化、最佳封面抽帧。"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path


def run_cmd(cmd: list[str]) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if result.returncode != 0:
        raise RuntimeError(f"命令执行失败 ({result.returncode}): {' '.join(cmd)}\n{result.stderr}")
    return result


def probe_video(path: Path) -> dict:
    proc = run_cmd(
        [
            "ffprobe",
            "-v",
            "error",
            "-print_format",
            "json",
            "-show_format",
            "-show_streams",
            str(path),
        ]
    )
    return json.loads(proc.stdout)


def normalize_clip(src: Path, dst: Path, trim_start: float = 0.0, trim_end: float = 0.0) -> None:
    """将单段原始素材统一为 1080x1920 30fps yuv420p，并可选去除头尾过渡瑕疵帧。"""
    meta = probe_video(src)
    duration = float(meta["format"].get("duration", 0.0))
    cmd = ["ffmpeg", "-y"]
    if trim_start > 0:
        cmd += ["-ss", f"{trim_start:.2f}"]
    cmd += ["-i", str(src)]
    if trim_end > 0 and duration > (trim_start + trim_end + 0.5):
        keep = duration - trim_start - trim_end
        cmd += ["-t", f"{keep:.2f}"]
    vf = (
        "scale=1080:1920:force_original_aspect_ratio=increase,"
        "crop=1080:1920,setsar=1,fps=30,format=yuv420p"
    )
    has_audio = any(s.get("codec_type") == "audio" for s in meta.get("streams", []))
    if not has_audio:
        cmd += ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-shortest"]
    cmd += [
        "-vf",
        vf,
        "-c:v",
        "libx264",
        "-preset",
        "medium",
        "-crf",
        "18",
        "-c:a",
        "aac",
        "-ar",
        "48000",
        "-ac",
        "2",
        "-b:a",
        "192k",
        str(dst),
    ]
    run_cmd(cmd)


def process_pipeline(
    clips: list[Path],
    out_video: Path,
    out_cover: Path,
    bgm: Path | None = None,
    trim_start: float = 0.0,
    trim_end: float = 0.0,
    cover_sec: float = 2.0,
) -> dict:
    out_video.parent.mkdir(parents=True, exist_ok=True)
    out_cover.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="ffmpeg_post_") as tmp:
        tmp_dir = Path(tmp)
        norm_paths: list[Path] = []
        for idx, clip in enumerate(clips, start=1):
            norm = tmp_dir / f"norm_{idx:02d}.mp4"
            normalize_clip(clip, norm, trim_start=trim_start, trim_end=trim_end)
            norm_paths.append(norm)

        concat_video = tmp_dir / "concat.mp4"
        if len(norm_paths) == 1:
            concat_video = norm_paths[0]
        else:
            list_file = tmp_dir / "concat.txt"
            list_file.write_text(
                "\n".join(f"file '{p.as_posix()}'" for p in norm_paths),
                encoding="utf-8",
            )
            run_cmd(
                [
                    "ffmpeg",
                    "-y",
                    "-f",
                    "concat",
                    "-safe",
                    "0",
                    "-i",
                    str(list_file),
                    "-c",
                    "copy",
                    str(concat_video),
                ]
            )

        # 若提供热门 BGM，则替换/混入音轨并执行 -14 LUFS 响度归一化（带 48kHz 重采样防 NaN）
        if bgm and bgm.exists():
            run_cmd(
                [
                    "ffmpeg",
                    "-y",
                    "-i",
                    str(concat_video),
                    "-stream_loop",
                    "-1",
                    "-i",
                    str(bgm),
                    "-map",
                    "0:v:0",
                    "-map",
                    "1:a:0",
                    "-af",
                    "loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000",
                    "-c:v",
                    "copy",
                    "-c:a",
                    "aac",
                    "-ar",
                    "48000",
                    "-ac",
                    "2",
                    "-b:a",
                    "192k",
                    "-shortest",
                    "-movflags",
                    "+faststart",
                    str(out_video),
                ]
            )
        else:
            # 无外挂 BGM 时直接保留规范化音轨，避免纯静音轨触发 loudnorm NaN 报错
            run_cmd(
                [
                    "ffmpeg",
                    "-y",
                    "-i",
                    str(concat_video),
                    "-c:v",
                    "copy",
                    "-c:a",
                    "copy",
                    "-movflags",
                    "+faststart",
                    str(out_video),
                ]
            )

        # 抽取竖屏高颜值封面帧
        run_cmd(
            [
                "ffmpeg",
                "-y",
                "-ss",
                f"{cover_sec:.2f}",
                "-i",
                str(out_video),
                "-frames:v",
                "1",
                "-q:v",
                "2",
                str(out_cover),
            ]
        )

    final_meta = probe_video(out_video)
    return {
        "out_video": str(out_video),
        "out_cover": str(out_cover),
        "duration_sec": float(final_meta["format"].get("duration", 0.0)),
        "size_bytes": int(final_meta["format"].get("size", 0)),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="AI 跳舞短视频后期精修（拼接/规范化/配乐/封面）")
    parser.add_argument("--clips", nargs="+", required=True, help="按顺序排列的原始片段路径")
    parser.add_argument("--out-video", required=True, help="输出成片 MP4 路径")
    parser.add_argument("--out-cover", required=True, help="输出竖屏封面 JPG 路径")
    parser.add_argument("--bgm", default=None, help="可选的热门卡点 BGM 音频路径")
    parser.add_argument("--trim-start", type=float, default=0.0, help="每段片头裁剪秒数")
    parser.add_argument("--trim-end", type=float, default=0.0, help="每段片尾裁剪秒数")
    parser.add_argument("--cover-sec", type=float, default=2.0, help="抽封面时间戳（秒）")
    args = parser.parse_args()

    try:
        summary = process_pipeline(
            clips=[Path(c) for c in args.clips],
            out_video=Path(args.out_video),
            out_cover=Path(args.out_cover),
            bgm=Path(args.bgm) if args.bgm else None,
            trim_start=args.trim_start,
            trim_end=args.trim_end,
            cover_sec=args.cover_sec,
        )
    except Exception as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1

    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
