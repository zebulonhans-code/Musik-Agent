"""Release-Paket: Cover in DistroKid-Größe, Instagram-Reel, Caption und Metadaten."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

COVER_SIZE = 3000  # DistroKid: quadratisch, mind. 3000×3000 px
REEL_W, REEL_H = 1080, 1920
FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "C:/Windows/Fonts/arialbd.ttf",
]


def _font(size: int) -> ImageFont.ImageFont:
    for path in FONT_CANDIDATES:
        if Path(path).is_file():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default(size)


def make_cover(src: Path, dest: Path, titel: str, kuenstler: str | None = None) -> Path:
    """Quadratisch zuschneiden, auf 3000×3000 skalieren, Titel (und Künstler) aufdrucken."""
    img = ImageOps.fit(Image.open(src).convert("RGB"), (COVER_SIZE, COVER_SIZE), Image.LANCZOS)
    draw = ImageDraw.Draw(img)
    pad = COVER_SIZE // 20
    font = _font(COVER_SIZE // 13)
    text = titel.upper()
    # Schrift verkleinern, bis der Titel in eine Zeile passt
    while draw.textlength(text, font=font) > COVER_SIZE - 2 * pad and font.size > 60:
        font = _font(int(font.size * 0.9))
    box_h = int(font.size * 1.6)
    draw.rectangle([0, COVER_SIZE - box_h - pad, COVER_SIZE, COVER_SIZE - pad], fill=(0, 0, 0))
    draw.text((pad, COVER_SIZE - pad - box_h // 2), text, font=font, fill=(255, 255, 255), anchor="lm")
    if kuenstler:
        small = _font(COVER_SIZE // 28)
        draw.text((pad, pad), kuenstler.upper(), font=small, fill=(255, 255, 255),
                  stroke_width=6, stroke_fill=(0, 0, 0))
    dest.parent.mkdir(parents=True, exist_ok=True)
    img.save(dest, "JPEG", quality=95)
    return dest


def make_reel_frame(cover: Path, dest: Path) -> Path:
    """9:16-Bild fürs Reel: Cover mittig auf unscharfem Cover-Hintergrund."""
    base = ImageOps.fit(Image.open(cover).convert("RGB"), (REEL_W, REEL_H), Image.LANCZOS)
    base = base.filter(ImageFilter.GaussianBlur(40)).point(lambda v: int(v * 0.55))
    front = Image.open(cover).convert("RGB").resize((REEL_W - 80, REEL_W - 80), Image.LANCZOS)
    base.paste(front, (40, (REEL_H - front.height) // 2))
    base.save(dest, "JPEG", quality=92)
    return dest


def make_reel(cover: Path, audio: Path, dest: Path, start_s: float = 30.0, dauer_s: float = 30.0) -> Path:
    """Instagram-Reel (MP4, 1080×1920) aus Cover und einem Ausschnitt des Songs."""
    if not shutil.which("ffmpeg"):
        raise RuntimeError("ffmpeg fehlt (z.B. `brew install ffmpeg` / `apt install ffmpeg`).")
    frame = make_reel_frame(cover, dest.with_suffix(".frame.jpg"))
    fade_out = max(dauer_s - 2, 0)
    subprocess.run(
        [
            "ffmpeg", "-y", "-loglevel", "error",
            "-loop", "1", "-framerate", "30", "-i", str(frame),
            "-ss", str(start_s), "-t", str(dauer_s), "-i", str(audio),
            "-map", "0:v", "-map", "1:a",
            "-af", f"afade=t=in:d=1,afade=t=out:st={fade_out}:d=2",
            "-c:v", "libx264", "-tune", "stillimage", "-pix_fmt", "yuv420p", "-r", "30",
            "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart",
            str(dest),
        ],
        check=True,
    )
    frame.unlink(missing_ok=True)
    return dest


def write_release_files(folder: Path, *, caption: str, distrokid: dict) -> None:
    (folder / "instagram_caption.txt").write_text(caption.strip() + "\n", encoding="utf-8")
    (folder / "distrokid.json").write_text(
        json.dumps(distrokid, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
