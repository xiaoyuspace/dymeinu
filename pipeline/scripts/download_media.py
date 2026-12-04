"""Windows 原生多平台无水印视频提取与 BGM 音频抽取工具。

优先支持：
- 抖音（douyin.com / v.douyin.com / iesdouyin.com）：免登录 SSR 分享页无水印直链解析（原画 / 1080p / 720p）
- 快手（kuaishou.com / v.kuaishou.com）：免登录分享页解析
- 其他 1700+ 平台（B站、小红书、TikTok、YouTube、微博、X 等）：自动委派 `.venv` 内置 `yt-dlp`
- 可选 `--extract-bgm`：调用本地 FFmpeg 一键提取高音质 192k MP3 BGM
"""
from __future__ import annotations

import argparse
import html
import json
import re
import subprocess
import sys
from pathlib import Path

import requests

UA_IOS = (
    "Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) "
    "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.0 Mobile/15E148 Safari/604.1"
)


def sanitize_filename(name: str, fallback: str) -> str:
    cleaned = re.sub(r'[\\/:*?"<>|\r\n]+', "_", name).strip(" ._")
    return (cleaned[:80] or fallback)


def format_size(n: int | None) -> str:
    if not n:
        return "未知"
    val = float(n)
    for unit in ("B", "KB", "MB", "GB"):
        if val < 1024:
            return f"{val:.2f} {unit}"
        val /= 1024
    return f"{val:.2f} TB"


def extract_first_url(raw: str) -> str:
    m = re.search(r"https?://[^\s\"'<>]+", raw)
    if not m:
        raise ValueError(f"未在输入中找到有效链接: {raw}")
    return m.group(0).rstrip(".,，。!！)）")


def resolve_douyin(url: str) -> dict:
    session = requests.Session()
    session.headers.update({"User-Agent": UA_IOS})

    aweme_id = ""
    if "v.douyin.com" in url or "iesdouyin.com" in url:
        resp = session.get(url, allow_redirects=True, timeout=15)
        final_url = resp.url
        m = re.search(r"/(?:video|share/video)/(\d+)", final_url)
        if m:
            aweme_id = m.group(1)

    if not aweme_id:
        m = re.search(r"/(?:video|share/video)/(\d+)", url) or re.search(r"modal_id=(\d+)", url)
        if m:
            aweme_id = m.group(1)

    if not aweme_id:
        raise RuntimeError(f"无法从链接解析抖音视频 ID (aweme_id): {url}")

    share_url = f"https://www.iesdouyin.com/share/video/{aweme_id}/"
    page = session.get(share_url, timeout=15)
    page.raise_for_status()
    text = page.text

    title_m = re.search(r"<title[^>]*>([^<]+)</title>", text)
    raw_title = html.unescape(title_m.group(1)).strip() if title_m else f"douyin_{aweme_id}"
    # 尝试从 SSR JSON 提取更精准的作品文案作为标题
    desc_m = re.search(r'"desc"\s*:\s*"((?:[^"\\]|\\.)*)"', text)
    if desc_m:
        try:
            desc_val = json.loads(f'"{desc_m.group(1)}"').strip()
            if desc_val:
                raw_title = desc_val
        except Exception:
            pass

    pm = re.search(r'"play_addr"\s*:\s*\{([^}]+)\}', text)
    if not pm:
        raise RuntimeError("未能从抖音分享页提取 play_addr（可能页面结构变动或视频不可公开访问）")

    urls = [
        u.replace("\\u002F", "/").replace("\\/", "/")
        for u in re.findall(r'https?[^"]+', pm.group(1))
    ]
    if not urls:
        raise RuntimeError("play_addr 中未包含有效视频 URL")

    preferred = next((u for u in urls if "playwm" not in u and "watermark" not in u), urls[0])
    nowm_base = preferred.replace("playwm", "play")

    def with_ratio(base: str, ratio: str) -> str:
        if "ratio=" in base:
            return re.sub(r"ratio=[a-zA-Z0-9]+", f"ratio={ratio}", base)
        sep = "&" if "?" in base else "?"
        return f"{base}{sep}ratio={ratio}"

    formats = []
    for ratio, label, note in [
        ("default", "原画 master", "上传者原始画质（推荐）"),
        ("1080p", "1080p H.264", "通用兼容高清"),
        ("720p", "720p H.264", "轻量快速"),
    ]:
        target_u = with_ratio(nowm_base, ratio)
        size_bytes = None
        try:
            h = session.head(target_u, allow_redirects=True, timeout=8)
            cl = h.headers.get("Content-Length")
            if cl and cl.isdigit():
                size_bytes = int(cl)
        except Exception:
            pass
        formats.append(
            {
                "ratio": ratio,
                "label": label,
                "note": note,
                "url": target_u,
                "size_bytes": size_bytes,
                "size_human": format_size(size_bytes),
            }
        )

    return {
        "platform": "douyin",
        "aweme_id": aweme_id,
        "title": raw_title,
        "safe_title": sanitize_filename(raw_title, f"douyin_{aweme_id}"),
        "share_url": share_url,
        "fallback_wm_url": preferred,
        "formats": formats,
    }


def resolve_kuaishou(url: str) -> dict:
    """快手免登录 SSR 分享页解析（兼容短链与长链）。"""
    session = requests.Session()
    session.headers.update({"User-Agent": UA_IOS, "Accept-Language": "zh-CN,zh;q=0.9"})
    resp = session.get(url, allow_redirects=True, timeout=20)
    resp.raise_for_status()
    text = resp.text

    photo_m = (
        re.search(r"short-video/([a-zA-Z0-9_-]+)", text)
        or re.search(r"clientCacheKey=([a-zA-Z0-9_-]+)", text)
        or re.search(r"/(?:short-video|f|photo)/([a-zA-Z0-9_-]+)", resp.url)
    )
    photo_id = photo_m.group(1).split("_")[0] if photo_m else "kuaishou_video"

    title_m = re.search(r"<title[^>]*>([^<]+)</title>", text)
    raw_title = html.unescape(title_m.group(1)).strip() if title_m else photo_id

    raw_urls = re.findall(r'https?://[^\s"\']+?\.mp4(?:\?[^\s"\']+)?', text)
    seen: dict[str, str] = {}
    for u in raw_urls:
        clean_u = u.replace("\\u002F", "/").replace("\\/", "/")
        base = clean_u.split("?")[0]
        if base not in seen:
            seen[base] = clean_u

    if not seen:
        raise RuntimeError("未能从快手分享页提取 mp4 直链（可能链接过期或需更新解析规则）")

    hd = [u for b, u in seen.items() if "hd15" in b or "_hd" in b]
    sd = [u for b, u in seen.items() if "_b_" in b]
    other = [u for u in seen.values() if u not in hd and u not in sd]
    ordered = hd + sd + other

    formats = []
    for idx, u in enumerate(ordered):
        lbl = "HD 高清" if ("hd15" in u or "_hd" in u) else ("SD 标清" if "_b_" in u else f"流 {idx + 1}")
        formats.append({"ratio": f"ks_{idx}", "label": lbl, "url": u})

    return {
        "platform": "kuaishou",
        "photo_id": photo_id,
        "title": raw_title,
        "safe_title": sanitize_filename(raw_title, f"kuaishou_{photo_id}"),
        "formats": formats,
    }


def download_stream(url: str, out_file: Path) -> int:
    out_file.parent.mkdir(parents=True, exist_ok=True)
    with requests.get(url, headers={"User-Agent": UA_IOS}, stream=True, timeout=30) as r:
        r.raise_for_status()
        total = 0
        with out_file.open("wb") as f:
            for chunk in r.iter_content(chunk_size=1024 * 128):
                if chunk:
                    f.write(chunk)
                    total += len(chunk)
    return total


def extract_bgm_mp3(video_path: Path, bgm_out: Path) -> Path:
    bgm_out.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg",
        "-y",
        "-i",
        str(video_path),
        "-vn",
        "-c:a",
        "libmp3lame",
        "-b:a",
        "192k",
        "-ar",
        "48000",
        str(bgm_out),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if res.returncode != 0:
        raise RuntimeError(f"FFmpeg 抽取 BGM 失败: {res.stderr}")
    return bgm_out


def probe_video_ffprobe(video_path: Path) -> dict:
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-print_format",
        "json",
        "-show_format",
        "-show_streams",
        str(video_path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if res.returncode != 0:
        return {}
    meta = json.loads(res.stdout)
    vs = next((s for s in meta.get("streams", []) if s.get("codec_type") == "video"), {})
    return {
        "width": vs.get("width"),
        "height": vs.get("height"),
        "vcodec": vs.get("codec_name"),
        "fps": vs.get("r_frame_rate"),
        "duration_sec": round(float(meta.get("format", {}).get("duration", 0.0)), 2),
        "size_human": format_size(int(meta.get("format", {}).get("size", 0))),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="多平台无水印视频下载与真实 BGM 抽取工具")
    parser.add_argument("input_text", help="包含视频链接的分享文本或纯 URL")
    parser.add_argument("--probe", action="store_true", help="仅探测可用画质档位，不下载")
    parser.add_argument("--ratio", default="default", choices=["default", "1080p", "720p"], help="抖音画质档位")
    parser.add_argument("--out-dir", default="output/downloads", help="视频保存目录")
    parser.add_argument("--name", default=None, help="自定义输出文件名（不含扩展名，建议纯 ASCII）")
    parser.add_argument("--extract-bgm", default=None, help="可选：同时提取 MP3 BGM 到指定路径")
    args = parser.parse_args()

    url = extract_first_url(args.input_text)
    if "douyin.com" in url or "iesdouyin.com" in url:
        info = resolve_douyin(url)
        if args.probe:
            print(json.dumps(info, ensure_ascii=False, indent=2))
            return 0

        chosen = next((f for f in info["formats"] if f["ratio"] == args.ratio), info["formats"][0])
        base_name = sanitize_filename(args.name, info["safe_title"]) if args.name else info["safe_title"]
        out_file = Path(args.out_dir) / f"{base_name}.mp4"
        size = download_stream(chosen["url"], out_file)
        if size < 100_000:
            size = download_stream(info["fallback_wm_url"], out_file)

        result = {
            "platform": "douyin",
            "aweme_id": info["aweme_id"],
            "title": info["title"],
            "ratio": chosen["ratio"],
            "video_file": str(out_file),
            "media_info": probe_video_ffprobe(out_file),
        }
        if args.extract_bgm:
            bgm_p = extract_bgm_mp3(out_file, Path(args.extract_bgm))
            result["bgm_file"] = str(bgm_p)

        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    if any(d in url for d in ("kuaishou.com", "gifshow.com", "chenzhongtech.com")):
        info = resolve_kuaishou(url)
        if args.probe:
            print(json.dumps(info, ensure_ascii=False, indent=2))
            return 0
        chosen = info["formats"][0]
        base_name = sanitize_filename(args.name, info["safe_title"]) if args.name else info["safe_title"]
        out_file = Path(args.out_dir) / f"{base_name}.mp4"
        download_stream(chosen["url"], out_file)
        result = {
            "platform": "kuaishou",
            "photo_id": info["photo_id"],
            "title": info["title"],
            "video_file": str(out_file),
            "media_info": probe_video_ffprobe(out_file),
        }
        if args.extract_bgm:
            bgm_p = extract_bgm_mp3(out_file, Path(args.extract_bgm))
            result["bgm_file"] = str(bgm_p)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    # 其他平台委派 yt-dlp
    ytdlp = Path(sys.executable).parent / "yt-dlp.exe"
    ytdlp_bin = str(ytdlp) if ytdlp.exists() else "yt-dlp"
    if args.probe:
        res = subprocess.run([ytdlp_bin, "-F", url], capture_output=True, text=True, encoding="utf-8", errors="replace")
        print(res.stdout or res.stderr)
        return res.returncode

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    tmpl = str(out_dir / (f"{args.name}.%(ext)s" if args.name else "%(title)s.%(ext)s"))
    cmd = [ytdlp_bin, "-f", "bv*[vcodec^=avc1]+ba/b[ext=mp4]/b", "--merge-output-format", "mp4", "-o", tmpl, url]
    res = subprocess.run(cmd)
    return res.returncode


if __name__ == "__main__":
    raise SystemExit(main())
