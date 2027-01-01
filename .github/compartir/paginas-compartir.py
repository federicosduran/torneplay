# Las páginas para compartir cada torneo por WhatsApp (t/<torneo>/ con su tarjeta), al día con los torneos publicados.
# WhatsApp no ejecuta la web: solo lee la cabecera de la página. Por eso cada torneo tiene su página fija con el
# nombre, las fechas, el lugar y una imagen, que salta enseguida a la web (?t=<torneo>, con lo que traiga detrás).
#
# Lo lanza GitHub cada 10 minutos en el repositorio de la web publicada (.github/workflows/compartir.yml), así que un
# torneo nuevo tiene su página sin volver a publicar la web. Mientras tanto, 404.html lleva el enlace al torneo igual.
# Solo lee lo que ya ve el público (historico.json): no necesita ninguna llave.
#
# Uso: python paginas-compartir.py <carpeta de la web> <https://sitio> [historico.json o su dirección]
# Solo escribe lo que cambia, y si no consigue leer los torneos no borra nada.
import hashlib
import html
import json
import os
import re
import shutil
import sys
import tempfile
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import tarjeta  # noqa: E402

API = "https://guhagbecostcaqltqxai.supabase.co/functions/v1/api/historico.json"
DOING = "Resultados, horarios, clasificaciones y cruces."
# Solo nombres que valen tal cual como carpeta y en una dirección; los demás usan el salto de 404.html.
USABLE = re.compile(r"^[A-Za-z0-9_-]+$")


def esc(text):
    return html.escape(text, quote=True)


def load(source):
    if source.startswith("https://"):
        request = urllib.request.Request(source, headers={"user-agent": "Torneplay-paginas"})
        with urllib.request.urlopen(request, timeout=60) as response:
            return json.loads(response.read().decode("utf-8"))
    with open(source, encoding="utf-8") as f:
        return json.load(f)


def web_fonts(web, folder):
    """Las letras del cartel de la web (Source Sans 3), pasadas a TTF: así las tarjetas salen iguales en cualquier sitio."""
    try:
        from fontTools.ttLib import TTFont
    except ImportError:
        return
    for weight, names in (("700", tarjeta.BOLD), ("600", tarjeta.SEMI)):
        source = os.path.join(web, "cartel", "fuentes", f"cuadro-{weight}-normal.woff2")
        if not os.path.exists(source):
            continue
        target = os.path.join(folder, f"source-sans-{weight}.ttf")
        font = TTFont(source)
        font.flavor = None
        font.save(target)
        names.insert(0, target)


def page(site, t, image):
    url = f"{site}/t/{t['id']}/"
    target = f"/?t={t['id']}"
    where = " · ".join(x for x in (t.get("dates"), t.get("place")) if x)
    description = f"{where}{'. ' if where else ''}{DOING}"
    tags = "".join([
        '<meta property="og:type" content="website">',
        '<meta property="og:site_name" content="Torneplay">',
        '<meta property="og:locale" content="es_ES">',
        f'<meta property="og:title" content="{esc(t["name"])}">',
        f'<meta property="og:description" content="{esc(description)}">',
        f'<meta property="og:url" content="{esc(url)}">',
        f'<meta property="og:image" content="{esc(url + "tarjeta.jpg?v=" + image)}">',
        '<meta property="og:image:type" content="image/jpeg">',
        '<meta property="og:image:width" content="1200">',
        '<meta property="og:image:height" content="630">',
        f'<meta property="og:image:alt" content="{esc(t["name"])}">',
        '<meta name="twitter:card" content="summary_large_image">',
    ])
    return "\n".join([
        '<!DOCTYPE html><html lang="es"><head><meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width,initial-scale=1">',
        f"<title>{esc(t['name'])} | Torneplay</title>",
        f'<meta name="description" content="{esc(description)}">',
        '<meta name="robots" content="noindex">',
        tags,
        # Lo que venga detrás (la categoría y el equipo) se pasa a la web.
        f'<script>location.replace({json.dumps(target)}+(location.search?"&"+location.search.slice(1):"")+location.hash)</script>',
        f'<meta http-equiv="refresh" content="1;url={esc(target)}">',
        f'</head><body style="font-family:system-ui,sans-serif;padding:2rem"><p><a href="{esc(target)}">Ver {esc(t["name"])} en Torneplay</a></p></body></html>',
    ]) + "\n"


def write_if_changed(path, data):
    old = open(path, "rb").read() if os.path.exists(path) else None
    if old == data:
        return False
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)
    return True


def main():
    if len(sys.argv) < 3:
        sys.exit("Uso: paginas-compartir.py <carpeta de la web> <https://sitio> [historico.json o su dirección]")
    web, site = sys.argv[1], sys.argv[2].rstrip("/")
    tournaments = load(sys.argv[3] if len(sys.argv) > 3 else API).get("tournaments")
    if not isinstance(tournaments, list) or not tournaments:
        sys.exit("No hay torneos en historico.json: no se toca nada")
    usable = [t for t in tournaments if USABLE.match(str(t.get("id", ""))) and t.get("name")]
    # El estadio y el logo, los de la propia web.
    if os.path.exists(os.path.join(web, "estadio-portada.webp")):
        tarjeta.IMAGES = web
    folder = os.path.join(web, "t")
    changed = []
    with tempfile.TemporaryDirectory() as tmp:
        web_fonts(web, tmp)
        base = tarjeta.background()
        for t in usable:
            card = os.path.join(tmp, f"{t['id']}.jpg")
            tarjeta.card(base, t["name"], [x for x in (t.get("dates"), t.get("place")) if x], card)
            image = open(card, "rb").read()
            a = write_if_changed(os.path.join(folder, t["id"], "tarjeta.jpg"), image)
            version = hashlib.sha256(image).hexdigest()[:10]
            b = write_if_changed(os.path.join(folder, t["id"], "index.html"), page(site, t, version).encode("utf-8"))
            if a or b:
                changed.append(t["id"])
    # Los que ya no están publicados, fuera.
    keep = {t["id"] for t in usable}
    gone = [d for d in (os.listdir(folder) if os.path.isdir(folder) else []) if USABLE.match(d) and d not in keep]
    for d in gone:
        shutil.rmtree(os.path.join(folder, d))
    print(f"Torneos: {len(usable)}. Cambiados: {', '.join(changed) or 'ninguno'}. Quitados: {', '.join(gone) or 'ninguno'}")


if __name__ == "__main__":
    main()
