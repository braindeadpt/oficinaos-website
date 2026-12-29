"""Gera as imagens de partilha simples (1200×630) para as páginas sem imagem própria.

Uso (na raiz do site), sempre que um título mude ou haja páginas novas:
    (atalho: bun run og — faz os passos 1 a 3)
    bun run build                    # 1. gera dist/ (de onde se lê o título de cada página)
    python tools/gen-og.py           # 2. escreve public/og/pages/<chave>-<hash>.jpg e manifest.json
    bun run build                    # 3. o Base.astro aponta cada página para a sua imagem
    python tools/gen-og.py --check   # (a CI corre isto: falha se algum título mudou sem regenerar)
    python tools/gen-og.py --published   # DEPOIS de publicar o site (bun run deploy já o faz)

Retenção: uma imagem que deixa de estar em uso fica «pendente» em manifest._retired (sem data).
A contagem dos 30 dias só começa quando se publica (--published marca a data) e só depois disso a
imagem é apagada numa geração seguinte. Se ninguém marcar a publicação, nada é apagado.

A chave de cada página é o caminho sem barras nas pontas, com "/" trocado por "-" ("" → "home").
O nome do ficheiro leva um hash do conteúdo (título, etiqueta, língua, versão do modelo): quando o
texto muda, o URL muda, e as plataformas (WhatsApp, Facebook, LinkedIn) não servem a imagem antiga
da cache. O Base.astro lê o URL de public/og/pages/manifest.json.
Páginas com imagem própria (ogImage no Base) e a 404 ficam de fora.
Python 3.9+. Gerar precisa de Pillow e fontTools (com brotli ou brotlicffi); o --check só precisa da biblioteca padrão.
"""

from __future__ import annotations  # anotações não avaliadas: carrega mesmo em Python antigo

import hashlib
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
OUT = ROOT / "public" / "og" / "pages"
W, H = 1200, 630

# Paleta «Azul Safira + Menta» (rebrand #47) — tokens de src/styles/glass-theme.css
INK = (15, 23, 42)  # --oos-color-text #0f172a
INK2 = (71, 85, 105)  # --oos-color-text-muted #475569
INK3 = (85, 100, 122)  # --oos-color-text-subtle #55647a
BG = (244, 248, 255)  # --oos-color-bg #f4f8ff
OK = (16, 185, 129)  # --oos-mint #10b981
OK_SOFT = (209, 250, 229)  # --oos-mint-soft #d1fae5
DOT = (221, 232, 253)  # --dot-color rgb(37 99 235 / 0.11) composto sobre o fundo
LINE = (219, 228, 242)  # hairline clara derivada de --oos-color-surface-2/3

# páginas com imagem própria (ogImage) — não gerar. "" = página inicial (de cada língua).
SKIP = {"", "livro-de-ponto", "atendimento-ia", "pro"}

EYEBROW = {
    "docs": {"pt": "Guia", "en": "Guide", "es": "Guía"},
    "precos": {"pt": "Preços", "en": "Pricing", "es": "Precios"},
    "pro": {"pt": "OficinaOS Pro", "en": "OficinaOS Pro", "es": "OficinaOS Pro"},
    "diag": {"pt": "OficinaOS Diag", "en": "OficinaOS Diag", "es": "OficinaOS Diag"},
    "coruja": {"pt": "Coruja", "en": "Coruja", "es": "Coruja"},
    "trade": {"pt": "OficinaOS Trade", "en": "OficinaOS Trade", "es": "OficinaOS Trade"},
    "download": {"pt": "Descarregar", "en": "Download", "es": "Descargar"},
    "updates": {"pt": "Novidades", "en": "What's new", "es": "Novedades"},
    "privacy": {"pt": "Privacidade", "en": "Privacy", "es": "Privacidad"},
    "terms": {"pt": "Termos", "en": "Terms", "es": "Términos"},
    "engineering": {"pt": "Engenharia", "en": "Engineering", "es": "Ingeniería"},
}
# páginas que mostram o produto na imagem de partilha (ecrã real, por língua)
SHOTS = {
    "coruja": "coruja/inicio.webp",
    "diag": "diag/diagnostico-{lang}.webp",
}
DEFAULT_EYEBROW = {
    "pt": "Programa para lojas de reparação",
    "en": "Software for repair shops",
    "es": "Programa para talleres de reparación",
}


TEMPLATE_VERSION = "2"  # subir quando o desenho das imagens mudar (força URLs novos)
RETAIN_DAYS = 30  # imagens antigas ficam este tempo DEPOIS DA PUBLICAÇÃO: previsões em cache não dão 404
RECOVER = "bun run og"  # escolhe o Python certo (tools/py.mjs) e faz build → gerar → build


def font_from_woff2(name: str) -> Path:
    """Converte uma fonte .woff2 do site para .ttf (o Pillow não lê woff2)."""
    src = ROOT / "public" / "fonts" / f"{name}.woff2"
    dst = ROOT / "node_modules" / ".cache" / "og-fonts" / f"{name}.ttf"
    if not dst.exists():
        from fontTools.ttLib import TTFont

        dst.parent.mkdir(parents=True, exist_ok=True)
        f = TTFont(str(src))
        f.flavor = None
        f.save(str(dst))
    return dst


def load(name: str, size: int, weight: int):
    from PIL import ImageFont

    f = ImageFont.truetype(str(font_from_woff2(name)), size)
    try:
        f.set_variation_by_axes([weight])
    except Exception:
        pass
    return f


def wrap(draw, text: str, font, width: int) -> list[str]:
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=font) <= width:
            cur = t
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def page_text(path: Path) -> tuple[str, str]:
    raw = path.read_text(encoding="utf-8")
    lang = (re.search(r'<html[^>]*lang="([a-zA-Z-]+)"', raw) or [None, "pt"])[1][:2]
    m = re.search(r"<h1[^>]*>(.*?)</h1>", raw, re.S)
    if m:
        title = re.sub(r"<[^>]+>", " ", m.group(1))
    else:
        title = re.search(r"<title>(.*?)</title>", raw, re.S).group(1).split("|")[0]
    title = re.sub(r"\s+", " ", html.unescape(title)).strip()
    return lang if lang in ("pt", "en", "es") else "pt", title


def shot_path(key: str, lang: str):
    """Ecrã real da página de produto, ou None (só texto)."""
    name = SHOTS.get(key.removeprefix(f"{lang}-"))
    if not name:
        return None
    path = ROOT / "public" / "screenshots" / name.format(lang=lang)
    return path if path.is_file() else None


def paste_shot(img, path: Path) -> int:
    """Cola o ecrã à direita, com moldura e cantos redondos. Devolve a largura livre para o título."""
    from PIL import Image, ImageDraw

    shot = Image.open(path).convert("RGB")
    tall = shot.height > shot.width
    width = 330 if tall else 860
    shot = shot.resize((width, round(shot.height * width / shot.width)), Image.LANCZOS)
    x, y, b, r = (790, 56, 10, 40) if tall else (640, 96, 3, 16)
    w, h = shot.width + 2 * b, shot.height + 2 * b
    mask = Image.new("L", (w * 2, h * 2), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, w * 2 - 1, h * 2 - 1), r * 2, fill=255)
    inner = Image.new("L", (shot.width * 2, shot.height * 2), 0)
    ImageDraw.Draw(inner).rounded_rectangle((0, 0, shot.width * 2 - 1, shot.height * 2 - 1), (r - b) * 2, fill=255)
    frame = Image.new("RGB", (w, h), (16, 36, 62) if tall else LINE)
    frame.paste(shot, (b, b), inner.resize(shot.size, Image.LANCZOS))
    img.paste(frame, (x, y), mask.resize((w, h), Image.LANCZOS))
    return x - 62 - 40


def render(lang: str, eyebrow: str, title: str, shot: Path | None = None):
    from PIL import Image, ImageDraw

    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    # grelha de pontos, discreta, à direita
    for y in range(40, H, 28):
        for x in range(760, W, 28):
            d.ellipse((x - 1.2, y - 1.2, x + 1.2, y + 1.2), fill=DOT)
    # marca — símbolo squircle do rebrand (tools/brandlogo.py, geometria de Logo.astro)
    from brandlogo import draw_squircle

    logo = draw_squircle(42)
    img.paste(logo, (64, 58), logo)
    d.text((122, 79), "OficinaOS", font=load("inter-latin", 30, 650), fill=INK, anchor="lm")
    # etiqueta
    d.ellipse((64, 176, 78, 190), fill=OK)
    d.ellipse((58, 170, 84, 196), outline=OK_SOFT, width=4)
    d.text((98, 183), eyebrow, font=load("inter-latin", 28, 600), fill=INK2, anchor="lm")
    room = paste_shot(img, shot) if shot else 1000
    # título (encolhe até caber em 4 linhas)
    for size in (68, 62, 56, 50, 46, 42):
        f = load("manrope-latin", size, 800)
        lines = wrap(d, title, f, room)
        if len(lines) <= 4 and all(d.textlength(ln, font=f) <= room for ln in lines):
            break
    lines = lines[:4]
    y = 228
    for ln in lines:
        d.text((62, y), ln, font=f, fill=INK)
        y += int(size * 1.08)
    # rodapé
    d.line((64, 548, 62 + room if shot else 1136, 548), fill=LINE, width=2)
    d.text((64, 580), "oficinaos.app", font=load("inter-latin", 26, 600), fill=INK, anchor="lm")
    return img


def pages():
    """(chave, língua, etiqueta, título) de cada página construída que leva imagem gerada."""
    for p in sorted(DIST.rglob("index.html")):
        rel = p.parent.relative_to(DIST).as_posix()
        if rel == ".":
            rel = ""
        parts = [x for x in rel.split("/") if x]
        if parts and parts[0] in ("en", "es"):
            section = parts[1] if len(parts) > 1 else ""
        else:
            section = parts[0] if parts else ""
        if section in SKIP or section.startswith("["):
            continue
        key = "-".join(parts) or "home"
        lang, title = page_text(p)
        yield key, lang, EYEBROW.get(section, DEFAULT_EYEBROW)[lang], title


def digest(lang: str, eyebrow: str, title: str, shot: Path | None = None) -> str:
    h = hashlib.sha256(f"{TEMPLATE_VERSION}|{lang}|{eyebrow}|{title}".encode())
    if shot:
        h.update(shot.read_bytes())  # ecrã novo → imagem nova
    return h.hexdigest()[:10]


def built_pages() -> list:
    """Lista as páginas construídas; termina com erro se não houver build (nunca apaga nada às cegas)."""
    if not DIST.exists():
        sys.exit(f"Sem dist/: corre primeiro `bun run build` (recuperação completa: {RECOVER}).")
    found = list(pages())
    if not found:
        sys.exit(f"dist/ não tem páginas elegíveis: corre `bun run build` (recuperação completa: {RECOVER}).")
    return found


def main() -> None:
    import datetime

    manifest_path = OUT / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else {}
    if "--published" in sys.argv:
        # marca a data de publicação nas imagens retiradas que ainda estavam pendentes
        retired = manifest.get("_retired", {})
        stamped = [k for k, v in retired.items() if not v]
        for k in stamped:
            retired[k] = datetime.date.today().isoformat()
        manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
        print(f"{len(stamped)} imagens antigas marcadas como publicadas (apagadas daqui a {RETAIN_DAYS} dias).")
        return
    found = built_pages()
    if "--check" in sys.argv:
        bad = []
        for k, lang, eb, t in found:
            h = digest(lang, eb, t, shot_path(k, lang))
            entry = manifest.get(k, {})
            if entry.get("hash") != h or entry.get("file") != f"{k}-{h}.jpg" or not (OUT / f"{k}-{h}.jpg").is_file():
                bad.append(k)
        if bad:
            print(f"Imagens de partilha desatualizadas ou em falta: {', '.join(bad)}. Corre: {RECOVER}")
            sys.exit(1)
        # Todas as páginas (incluindo as que têm imagem própria, ogImage): o og:image tem de existir em dist/.
        missing = []
        for p in sorted(DIST.rglob("index.html")):
            m = re.search(r'<meta property="og:image" content="https?://[^/]+/([^"]+)"', p.read_text(encoding="utf-8"))
            if m and not (DIST / m.group(1)).is_file():
                missing.append(f"{p.parent.relative_to(DIST).as_posix() or '/'} -> {m.group(1)}")
        if missing:
            print("og:image aponta para ficheiros que não existem: " + "; ".join(missing))
            sys.exit(1)
        print("Imagens de partilha em dia.")
        return
    OUT.mkdir(parents=True, exist_ok=True)
    today = datetime.date.today()
    retired = dict(manifest.get("_retired", {}))
    new = {}
    for key, lang, eyebrow, title in found:
        shot = shot_path(key, lang)
        h = digest(lang, eyebrow, title, shot)
        name = f"{key}-{h}.jpg"
        if not (OUT / name).exists():
            render(lang, eyebrow, title, shot).save(OUT / name, quality=86, optimize=True, progressive=True)
        new[key] = {"file": name, "hash": h, "title": title}
        retired.pop(name, None)
    live = {v["file"] for v in new.values()}
    for f in OUT.glob("*.jpg"):
        if f.name in live:
            continue
        # nova retirada fica pendente (None) até se marcar a publicação; só depois conta o prazo
        since = retired.setdefault(f.name, None)
        if since and (today - datetime.date.fromisoformat(since)).days > RETAIN_DAYS:
            f.unlink()
            retired.pop(f.name)
    retired = {k: v for k, v in retired.items() if (OUT / k).exists()}
    if retired:
        new["_retired"] = retired
    manifest_path.write_text(json.dumps(new, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    pending = sum(1 for v in retired.values() if not v)
    print(f"{len(live)} imagens em {OUT.relative_to(ROOT)} ({len(retired)} antigas retidas, {pending} à espera da publicação)")


if __name__ == "__main__":
    main()
