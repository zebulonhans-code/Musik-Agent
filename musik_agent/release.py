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


def cover_svg(bild: Path, zeile1: str, zeile2: str, band: str = "Die Ki-Putten", *,
              band_x: int = 956, band_y: int = 86, band_anchor: str = "end",
              band_fill: str = "#efe9dc", band_size: int = 54) -> str:
    """SVG-Vorlage: KI-Motiv + Titel unten (2 Zeilen) + Bandname frei ohne Umrandung (Standard oben rechts).
    Bandname immer „Die Ki-Putten“ (Tim, 8.12.): kein Klebestreifen, kein Rahmen.

    Rendern mit `node tools/render_svg.js cover.svg cover.png 3000` (Schrift: Inter Display Black).
    """
    import base64
    import html as _h

    mime = "image/png" if bild.suffix.lower() == ".png" else "image/jpeg"
    b64 = base64.b64encode(bild.read_bytes()).decode()
    z1, z2, bd = (_h.escape(x.upper()) for x in (zeile1, zeile2, band))
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="1000" viewBox="0 0 1000 1000">
<defs>
 <filter id="stamp"><feTurbulence type="fractalNoise" baseFrequency="0.8" numOctaves="2" seed="4" result="n"/>
  <feColorMatrix in="n" type="matrix" values="0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 -0.9 1.3" result="m"/>
  <feComposite in="SourceGraphic" in2="m" operator="in"/></filter>
 <filter id="rough"><feTurbulence type="fractalNoise" baseFrequency="0.05" numOctaves="2" seed="9" result="t"/><feDisplacementMap in="SourceGraphic" in2="t" scale="6"/></filter>
 <filter id="shadow" x="-10%" y="-30%" width="120%" height="160%"><feDropShadow dx="0" dy="2" stdDeviation="4" flood-color="#000" flood-opacity="0.55"/></filter>
 <linearGradient id="fade" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity="0.75"/></linearGradient>
</defs>
<image href="data:{mime};base64,{b64}" x="0" y="0" width="1000" height="1000" preserveAspectRatio="xMidYMid slice"/>
<rect x="0" y="760" width="1000" height="240" fill="url(#fade)"/>
<text x="{band_x}" y="{band_y}" text-anchor="{band_anchor}" font-family="Inter Display" font-weight="900" font-size="{band_size}" letter-spacing="2" fill="{band_fill}" filter="url(#shadow)">{bd}</text>
<g filter="url(#stamp)">
 <text x="44" y="880" font-family="Inter Display" font-weight="900" font-size="150" letter-spacing="-3" fill="#efe9dc" textLength="912" lengthAdjust="spacingAndGlyphs">{z1}</text>
 <text x="44" y="962" font-family="Inter Display" font-weight="900" font-size="88" fill="#d0112b" textLength="912" lengthAdjust="spacingAndGlyphs">{z2}</text>
</g>
</svg>"""
