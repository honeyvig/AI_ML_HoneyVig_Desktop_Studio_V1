from __future__ import annotations

import os
import random
import re
import shutil
import subprocess
import textwrap
from pathlib import Path
from typing import List, Optional

from PIL import Image, ImageDraw, ImageFont, ImageOps

WIDE_SIZE = (1280, 720)
VERTICAL_SIZE = (720, 1280)
THEMES = [
    ((12, 22, 48), (18, 93, 120), (83, 205, 191)),
    ((32, 22, 58), (92, 51, 132), (232, 133, 177)),
    ((21, 35, 31), (36, 112, 77), (176, 206, 106)),
    ((37, 29, 21), (130, 74, 44), (229, 174, 104)),
    ((20, 30, 52), (55, 77, 137), (118, 176, 235)),
]


def find_ffmpeg() -> str:
    found = shutil.which("ffmpeg")
    if found:
        return found
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception as exc:
        raise RuntimeError("FFmpeg was not found. Install imageio-ffmpeg from requirements.txt or install FFmpeg and add it to PATH.") from exc


def _font(size: int, bold: bool = False):
    candidates = []
    if os.name == "nt":
        candidates += [r"C:\Windows\Fonts\segoeuib.ttf" if bold else r"C:\Windows\Fonts\segoeui.ttf", r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf"]
    candidates += ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]
    for candidate in candidates:
        if os.path.exists(candidate):
            try:
                return ImageFont.truetype(candidate, size=size)
            except Exception:
                pass
    return ImageFont.load_default()


def _gradient(size, theme):
    width, height = size
    start, end, accent = theme
    image = Image.new("RGB", size)
    pixels = image.load()
    for y in range(height):
        t = y / max(1, height - 1)
        color = tuple(int(start[i] * (1 - t) + end[i] * t) for i in range(3))
        for x in range(width):
            pixels[x, y] = color
    return image, accent


def _wrap_pixels(draw, text: str, font, max_width: int) -> List[str]:
    words = (text or "").split()
    lines, current = [], ""
    for word in words:
        candidate = f"{current} {word}".strip()
        if draw.textbbox((0, 0), candidate, font=font)[2] <= max_width:
            current = candidate
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def split_scenes(text: str, max_chars: int = 260, max_scenes: int = 12) -> List[str]:
    raw_paragraphs = [re.sub(r"\s+", " ", p).strip() for p in re.split(r"\n\s*\n", text or "") if p.strip()]
    if len(raw_paragraphs) <= 1:
        raw_paragraphs = re.split(r"(?<=[.!?])\s+", (text or "").strip())
    chunks: List[str] = []
    current = ""
    for para in raw_paragraphs:
        if len(para) > max_chars:
            sentences = re.split(r"(?<=[.!?])\s+", para)
        else:
            sentences = [para]
        for sentence in sentences:
            sentence = sentence.strip()
            if not sentence:
                continue
            if current and len(current) + len(sentence) + 1 > max_chars:
                chunks.append(current)
                current = sentence
            else:
                current = f"{current} {sentence}".strip()
    if current:
        chunks.append(current)
    if not chunks:
        return ["Add article text or type a narration script to create a video."]
    if len(chunks) > max_scenes:
        # Merge tail material into the final scene, preserving original order.
        chunks = chunks[:max_scenes - 1] + [" ".join(chunks[max_scenes - 1:])]
    return chunks


def _prepare_image(path: str, max_size: tuple[int, int]) -> Image.Image:
    img = Image.open(path).convert("RGBA")
    img.thumbnail(max_size, Image.Resampling.LANCZOS)
    return img


def create_scene_image(title: str, scene_text: str, index: int, total: int, output_path: str,
                       image_path: str = "", include_image: bool = False, vertical: bool = False,
                       theme=None) -> str:
    size = VERTICAL_SIZE if vertical else WIDE_SIZE
    theme = theme or random.choice(THEMES)
    base, accent = _gradient(size, theme)
    draw = ImageDraw.Draw(base, "RGBA")
    w, h = size
    margin = int(w * 0.07)
    # Decorative shapes give each generated card a randomized but consistent design.
    draw.ellipse((w - int(w * .34), -int(h * .30), w + int(w * .08), int(h * .38)), fill=(*accent, 34))
    draw.rounded_rectangle((margin, int(h * .075), margin + 170, int(h * .09)), radius=7, fill=(*accent, 235))
    small = _font(max(20, int(w * .021)), True)
    title_font = _font(max(34, int(w * (.045 if not vertical else .058))), True)
    body_font = _font(max(25, int(w * (.027 if not vertical else .039))))
    brand_font = _font(max(16, int(w * .016)), True)

    if vertical:
        image_box = (margin, int(h * .54), w - margin, int(h * .79))
        text_x, text_width = margin, w - margin * 2
        body_y = int(h * .28)
        title_y = int(h * .13)
    elif include_image and image_path:
        image_box = (int(w * .65), int(h * .22), w - margin, int(h * .78))
        text_x, text_width = margin, int(w * .52)
        title_y = int(h * .17)
        body_y = int(h * .38)
    else:
        image_box = None
        text_x, text_width = margin, w - margin * 2
        title_y = int(h * .20)
        body_y = int(h * .42)

    draw.text((margin, int(h * .11)), "AI-ML-HONEYVIG  /  BLOG NOTES", font=small, fill=(242, 246, 255, 220))
    title_lines = _wrap_pixels(draw, title, title_font, text_width)
    for line_no, line in enumerate(title_lines[:3]):
        draw.text((text_x, title_y + line_no * int(title_font.size * 1.22)), line, font=title_font, fill=(255, 255, 255, 255))
    title_bottom = title_y + max(1, min(3, len(title_lines))) * int(title_font.size * 1.28)
    body_y = max(body_y, title_bottom + 30)
    body_lines = _wrap_pixels(draw, scene_text, body_font, text_width)
    line_h = int(body_font.size * 1.55)
    max_lines = max(5, int((h * .73 - body_y) / line_h))
    for line_no, line in enumerate(body_lines[:max_lines]):
        draw.text((text_x, body_y + line_no * line_h), line, font=body_font, fill=(237, 243, 250, 255))
    if len(body_lines) > max_lines:
        draw.text((text_x, body_y + max_lines * line_h), "…", font=body_font, fill=(237, 243, 250, 255))

    if image_box and image_path and os.path.isfile(image_path):
        x1, y1, x2, y2 = image_box
        box_w, box_h = x2 - x1, y2 - y1
        draw.rounded_rectangle((x1 - 10, y1 - 10, x2 + 10, y2 + 10), radius=24, fill=(255, 255, 255, 35), outline=(255, 255, 255, 90), width=2)
        portrait = _prepare_image(image_path, (box_w, box_h))
        px = x1 + (box_w - portrait.width) // 2
        py = y1 + (box_h - portrait.height) // 2
        base_rgba = base.convert("RGBA")
        base_rgba.alpha_composite(portrait, (px, py))
        base = base_rgba.convert("RGB")
        draw = ImageDraw.Draw(base)

    draw.text((margin, h - int(h * .08)), "HONEYVIG  •  AI / MACHINE LEARNING", font=brand_font, fill=(230, 237, 248))
    page = f"{index:02d} / {total:02d}"
    page_width = draw.textbbox((0, 0), page, font=brand_font)[2]
    draw.text((w - margin - page_width, h - int(h * .08)), page, font=brand_font, fill=(230, 237, 248))
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    base.save(output_path, quality=94)
    return output_path


def _srt_time(seconds: float) -> str:
    ms = max(0, int(seconds * 1000))
    hours, ms = divmod(ms, 3_600_000)
    minutes, ms = divmod(ms, 60_000)
    secs, ms = divmod(ms, 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{ms:03d}"


def create_srt(scene_texts: List[str], duration: float, output_path: str) -> str:
    per_scene = duration / max(1, len(scene_texts))
    lines = []
    for i, scene in enumerate(scene_texts):
        start, end = i * per_scene, (i + 1) * per_scene
        lines += [str(i + 1), f"{_srt_time(start)} --> {_srt_time(end)}", scene, ""]
    Path(output_path).write_text("\n".join(lines), encoding="utf-8-sig")
    return output_path


def build_video(title: str, text: str, output_path: str, image_path: str = "", include_image: bool = False,
                audio_path: str = "", vertical: bool = False, max_scenes: int = 10) -> tuple[str, str, str]:
    """Build an MP4 from randomized visual cards, optional PNG/JPG and optional narration audio."""
    ffmpeg = find_ffmpeg()
    output = Path(output_path).resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    work = output.parent / (output.stem + "_assets")
    work.mkdir(parents=True, exist_ok=True)
    scenes = split_scenes(text, max_scenes=max_scenes)
    theme = random.choice(THEMES)
    image_paths = []
    for i, chunk in enumerate(scenes, start=1):
        frame = work / f"scene_{i:03d}.png"
        create_scene_image(title, chunk, i, len(scenes), str(frame), image_path, include_image, vertical, theme)
        image_paths.append(frame)

    if audio_path and os.path.isfile(audio_path):
        try:
            import wave
            with wave.open(audio_path, "rb") as wav:
                audio_duration = wav.getnframes() / float(wav.getframerate())
        except Exception:
            # For compressed user-supplied audio, estimate from the text. The WAV
            # path produced by the built-in TTS uses an exact duration above.
            audio_duration = max(12.0, len(text.split()) / 2.0 + 3.0)
        total_duration = max(6.0, audio_duration + 0.7)
    else:
        total_duration = max(5.0 * len(scenes), 10.0)
    per_scene = total_duration / max(1, len(scenes))

    # Render each card as a real video segment with a slow zoom, then concatenate.
    # This gives the slideshow subtle movement instead of displaying a static still.
    width, height = VERTICAL_SIZE if vertical else WIDE_SIZE
    clip_paths = []
    for i, frame in enumerate(image_paths, start=1):
        clip = work / f"clip_{i:03d}.mp4"
        zoom_filter = (
            f"zoompan=z='min(zoom+0.00035,1.07)':"
            f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
            f"d=1:s={width}x{height}:fps=30,format=yuv420p"
        )
        clip_cmd = [
            ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
            "-loop", "1", "-i", str(frame), "-t", f"{per_scene:.3f}",
            "-vf", zoom_filter, "-r", "30", "-an",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
            "-pix_fmt", "yuv420p", str(clip),
        ]
        rendered = subprocess.run(clip_cmd, capture_output=True, text=True, timeout=900)
        if rendered.returncode != 0:
            raise RuntimeError(f"FFmpeg could not render scene {i}: " + (rendered.stderr[-1500:] or rendered.stdout[-1500:]))
        clip_paths.append(clip)

    concat_file = work / "clips.txt"
    with concat_file.open("w", encoding="utf-8") as f:
        for clip in clip_paths:
            safe = str(clip).replace("\\", "/").replace("'", "'\\''")
            f.write(f"file '{safe}'\n")
    silent_video = work / "joined_video.mp4"
    concat_cmd = [ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(concat_file), "-c", "copy", str(silent_video)]
    joined = subprocess.run(concat_cmd, capture_output=True, text=True, timeout=900)
    if joined.returncode != 0:
        raise RuntimeError("FFmpeg could not concatenate scene clips: " + (joined.stderr[-1800:] or joined.stdout[-1800:]))

    srt_path = output.with_suffix(".srt")
    create_srt(scenes, total_duration, str(srt_path))
    final_cmd = [ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-i", str(silent_video)]
    if audio_path and os.path.isfile(audio_path):
        final_cmd += ["-i", audio_path]
        subtitle_input = "2:0"
    else:
        subtitle_input = "1:0"
    final_cmd += ["-i", str(srt_path), "-map", "0:v:0"]
    if audio_path and os.path.isfile(audio_path):
        final_cmd += ["-map", "1:a:0", "-af", "apad"]
    final_cmd += ["-map", subtitle_input, "-t", f"{total_duration:.3f}", "-c:v", "copy"]
    if audio_path and os.path.isfile(audio_path):
        final_cmd += ["-c:a", "aac", "-b:a", "160k"]
    final_cmd += ["-c:s", "mov_text", "-metadata", f"title={title[:180]}", str(output)]
    result = subprocess.run(final_cmd, capture_output=True, text=True, timeout=1800)
    if result.returncode != 0:
        raise RuntimeError("FFmpeg final MP4 mux failed: " + (result.stderr[-2000:] or result.stdout[-2000:]))
    if not output.exists() or output.stat().st_size < 1000:
        raise RuntimeError("FFmpeg returned without creating a usable MP4.")
    return str(output), str(srt_path), str(work)
