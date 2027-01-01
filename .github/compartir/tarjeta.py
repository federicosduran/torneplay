# Dibuja las tarjetas que enseña WhatsApp al mandar un enlace de Torneplay: 1200x630, el estadio de la portada,
# el logo y el texto de verdad del torneo (nombre, fechas y lugar). Lo llama scripts/compartir.ts al publicar.
# Uso: python scripts/tarjeta.py <lista.json>   con [{"out": "...jpg", "title": "...", "lines": ["...", "..."]}]
import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

W, H = 1200, 630
FONTS = os.path.join(os.environ.get("WINDIR", "C:/Windows"), "Fonts")


def font(names, size):
    for name in names:
        # Una ruta completa (las letras de la web, ya pasadas a TTF) va delante de las del sistema.
        if os.path.isabs(name) and os.path.exists(name):
            return ImageFont.truetype(name, size)
        for folder in (FONTS, "/usr/share/fonts/truetype/dejavu"):
            path = os.path.join(folder, name)
            if os.path.exists(path):
                return ImageFont.truetype(path, size)
    return ImageFont.load_default(size)


BOLD = ["segoeuib.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf"]
SEMI = ["seguisb.ttf", "segoeui.ttf", "arial.ttf", "DejaVuSans.ttf"]


# Dónde están el estadio y el logo: public/ en el código; la raíz en el repositorio de la web publicada.
IMAGES = os.environ.get("TARJETA_IMAGENES", "public")


def background():
    photo = Image.open(os.path.join(IMAGES, "estadio-portada.webp")).convert("RGB")
    scale = H / photo.height
    photo = photo.resize((round(photo.width * scale), H), Image.LANCZOS)
    # El trofeo y el balón están a la derecha: se recorta por la izquierda.
    photo = photo.crop((photo.width - W, 0, photo.width, H))
    # Oscuro a la izquierda para que el texto se lea; el trofeo queda limpio.
    shade = Image.new("L", (W, H))
    draw = ImageDraw.Draw(shade)
    for x in range(W):
        t = min(1, max(0, (x - 180) / 620))
        draw.line([(x, 0), (x, H)], fill=round(235 * (1 - t) ** 1.4))
    dark = Image.new("RGB", (W, H), (12, 10, 34))
    photo.paste(dark, (0, 0), shade)
    logo = Image.open(os.path.join(IMAGES, "torneplay.webp")).convert("RGBA")
    logo = logo.resize((300, round(logo.height * 300 / logo.width)), Image.LANCZOS)
    photo.paste(logo, (64, 48), logo)
    return photo


def wrap(draw, text, face, width):
    lines, line = [], ""
    for word in text.split():
        test = f"{line} {word}".strip()
        if draw.textlength(test, font=face) <= width or not line:
            line = test
        else:
            lines.append(line)
            line = word
    lines.append(line)
    return lines


def card(base, title, lines, out):
    im = base.copy()
    draw = ImageDraw.Draw(im)
    width = 640
    # El nombre, lo más grande que quepa en tres líneas.
    for size in range(76, 34, -4):
        face = font(BOLD, size)
        rows = wrap(draw, title, face, width)
        if len(rows) <= 3 and all(draw.textlength(r, font=face) <= width for r in rows):
            break
    y = 190 if len(rows) < 3 else 170
    for row in rows:
        draw.text((64, y), row, font=face, fill=(255, 255, 255))
        y += round(size * 1.15)
    y += 18
    small = font(SEMI, 32)
    for text in lines:
        for row in wrap(draw, text, small, width)[:2]:
            draw.text((64, y), row, font=small, fill=(222, 222, 245))
            y += 44
    foot = font(SEMI, 26)
    draw.rounded_rectangle((64, H - 96, 64 + 6, H - 56), radius=3, fill=(168, 85, 247))
    draw.text((86, H - 94), "Resultados, horarios, clasificaciones y cruces", font=foot, fill=(255, 255, 255))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    im.save(out, "JPEG", quality=84, optimize=True, progressive=True)


if __name__ == "__main__":
    items = json.load(open(sys.argv[1], encoding="utf-8"))
    base = background()
    for item in items:
        card(base, item["title"], item["lines"], item["out"])
    print(f"{len(items)} tarjetas")
