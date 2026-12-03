"""合成 122 BPM 暗黑甜酷 Phonk / 巴西 Funk 风格电子卡点预览 BGM（免版权本地试听用，正式发布可直接在平台套用热门正版原声）。"""
from __future__ import annotations

import argparse
import wave
from pathlib import Path

import numpy as np


def generate_dark_phonk_bgm(out_path: Path, duration_sec: float = 20.0, bpm: float = 122.0, sr: int = 48000) -> Path:
    n = int(duration_sec * sr)
    t = np.arange(n, dtype=np.float64) / sr
    beat_sec = 60.0 / bpm
    step_sec = beat_sec / 4.0  # 16分音符
    total_steps = int(duration_sec / step_sec) + 1

    mix = np.zeros(n, dtype=np.float64)

    # 1. 重低音 Kick + 808 Sub Bass（典型暗黑 Phonk/Funk 强律动）
    kick_pattern = {0, 3, 6, 8, 10, 14}  # 每16步（1小节）强巴西Funk切分卡点
    bass_notes_hz = [
        49.00, 49.00, 49.00, 51.91,  # G1 -> G#1 (暗黑半音张力)
        49.00, 49.00, 43.65, 46.25,  # G1 -> F1 -> F#1
    ]
    # 经典暗黑 Phonk Cowbell 旋律（G小调暗黑魅惑音阶）
    cowbell_scale = {
        0: 392.00,   # G4
        2: 466.16,   # Bb4
        3: 523.25,   # C5
        6: 466.16,   # Bb4
        8: 392.00,   # G4
        10: 415.30,  # Ab4 (Phonk/魅惑张力半音)
        12: 392.00,  # G4
        14: 349.23,  # F4
    }

    rng = np.random.default_rng(2026)

    for step in range(total_steps):
        start = int(step * step_sec * sr)
        if start >= n:
            break
        bar_step = step % 16
        bar_idx = (step // 16) % len(bass_notes_hz)

        # Kick
        if bar_step in kick_pattern:
            k_len = min(int(0.18 * sr), n - start)
            kt = np.arange(k_len) / sr
            freq = 145.0 * np.exp(-kt * 28.0) + 46.0
            phase = 2.0 * np.pi * np.cumsum(freq) / sr
            env = np.exp(-kt * 16.0)
            kick = np.tanh(2.4 * np.sin(phase) * env) * 0.65
            mix[start : start + k_len] += kick

        # 808 持续压迫感 Sub Bass（每半小节触发）
        if bar_step in {0, 8}:
            b_len = min(int(beat_sec * 1.9 * sr), n - start)
            bt = np.arange(b_len) / sr
            f0 = bass_notes_hz[bar_idx]
            env = np.minimum(bt / 0.012, 1.0) * np.exp(-bt * 1.6)
            sub = np.tanh(1.8 * (np.sin(2 * np.pi * f0 * bt) + 0.35 * np.sin(2 * np.pi * 2 * f0 * bt))) * env * 0.42
            mix[start : start + b_len] += sub

        # 脆爽 Clap / Snare（第 4、12 步）
        if bar_step in {4, 12}:
            c_len = min(int(0.13 * sr), n - start)
            ct = np.arange(c_len) / sr
            noise = rng.standard_normal(c_len)
            env = np.exp(-ct * 26.0)
            clap = np.tanh(noise * env * 1.5) * 0.28
            mix[start : start + c_len] += clap

        # Hi-hat 16分细密推进感
        h_len = min(int(0.035 * sr), n - start)
        ht = np.arange(h_len) / sr
        accent = 0.12 if bar_step % 2 == 0 else 0.06
        hat_noise = rng.standard_normal(h_len)
        hat = (hat_noise - np.roll(hat_noise, 1)) * np.exp(-ht * 95.0) * accent
        mix[start : start + h_len] += hat

        # 暗黑 Phonk Cowbell 钩子旋律（第 2 秒起切入高燃 Drop）
        if step >= 8 and bar_step in cowbell_scale:
            cb_len = min(int(0.20 * sr), n - start)
            cbt = np.arange(cb_len) / sr
            f_cb = cowbell_scale[bar_step]
            tone = (
                np.sign(np.sin(2 * np.pi * f_cb * cbt)) * 0.55
                + np.sign(np.sin(2 * np.pi * (f_cb * 1.503) * cbt)) * 0.35
            )
            env = np.exp(-cbt * 14.0)
            mix[start : start + cb_len] += np.tanh(tone * 1.3) * env * 0.22

    # 暗夜迷幻 Pad 铺底（增加魅魔空间氛围）
    pad_env = np.minimum(t / 1.5, 1.0) * np.minimum((duration_sec - t) / 1.2, 1.0)
    pad = (
        0.07 * np.sin(2 * np.pi * 196.0 * t)
        + 0.05 * np.sin(2 * np.pi * 233.08 * t)
        + 0.04 * np.sin(2 * np.pi * 293.66 * t)
    ) * pad_env
    mix += pad

    # 限幅与立体声微宽化
    peak = np.max(np.abs(mix)) + 1e-9
    mix = np.tanh((mix / peak) * 1.25) * 0.90
    right = np.roll(mix, int(0.006 * sr)) * 0.96 + mix * 0.04
    stereo = np.stack([mix, right], axis=1)
    pcm16 = np.clip(stereo * 32767.0, -32768, 32767).astype(np.int16)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out_path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm16.tobytes())
    return out_path


def main() -> int:
    parser = argparse.ArgumentParser(description="生成 122 BPM 暗黑 Phonk 预览卡点 BGM")
    parser.add_argument("--out", default="assets/bgm/preview_dark_phonk_122bpm.wav")
    parser.add_argument("--duration", type=float, default=20.0)
    args = parser.parse_args()
    p = generate_dark_phonk_bgm(Path(args.out), duration_sec=args.duration)
    print(p.as_posix())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
