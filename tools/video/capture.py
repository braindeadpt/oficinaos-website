"""Captura os frames da app OficinaOS para o vídeo demo.

Pré-requisitos (ver README.md): app a correr em BASE com dados demo semeados
(user demo / demo-mode-oficinaos-2026), `pip install playwright` + `playwright install chromium`.

Uso:  python tools/video/capture.py [base_url] [out_dir]
"""
import json
import os
import sys

from playwright.sync_api import sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:4001"
OUT = sys.argv[2] if len(sys.argv) > 2 else "."

HIDE_SCROLL = """
::-webkit-scrollbar { display: none !important; }
* { scrollbar-width: none !important; }
"""

# job com orçamento APROVADO no seed demo (demo-job-004 = REP-2026-000004-DEM)
QUOTE_JOB = "demo-job-004"


def login(ctx, base):
    req = ctx.request
    r = req.get(f"{base}/api/csrf-token", headers={"Origin": base})
    token = r.json()["token"]
    r = req.post(
        f"{base}/api/auth/sign-in/username",
        data=json.dumps(
            {
                "username": "demo",
                "password": "demo-mode-oficinaos-2026",
                "rememberMe": True,
            }
        ),
        headers={
            "X-CSRF-Token": token,
            "Content-Type": "application/json",
            "Origin": base,
            "Referer": f"{base}/login",
        },
    )
    if r.status != 200:
        raise SystemExit(f"login falhou: {r.status} — correste o seed demo?")


def assert_demo_seed(pg):
    """Canário antes de capturar: só uma instância semeada pelo seed demo tem
    jobs com id `demo-job-*` — uma instância real que aceitasse o login (ex.:
    operador criou o user à mão) não os teria, e frames com dados reais de
    clientes podiam acabar num vídeo público. Corre ANTES do primeiro
    screenshot: o dashboard é o frame mais rico em dados."""
    pg.goto(f"{BASE}/jobs/{QUOTE_JOB}", wait_until="domcontentloaded")
    try:
        pg.get_by_text("Orçamentos").first.wait_for(timeout=10000)
    except Exception as exc:
        raise SystemExit(
            "canário demo falhou: a reparação demo-job-004 não existe nesta "
            "instância — isto não é o seed demo e capturar aqui podia expor "
            "dados reais. Corre o seed (README passo 1) e volta a tentar."
        ) from exc


def clean_stale_frames():
    """Frames de uma corrida interrompida não podem misturar-se com os desta:
    sem limpeza, a montagem usava frames velhos sem avisar (só se regravam os
    três f*.png — os cards são assets versionados e não entram aqui)."""
    for name in ("f1-dashboard.png", "f2-checkin.png", "f3-quote.png"):
        try:
            os.remove(os.path.join(OUT, name))
        except FileNotFoundError:
            pass


def main():
    with sync_playwright() as p:
        b = p.chromium.launch()
        ctx = b.new_context(
            viewport={"width": 1920, "height": 864}, device_scale_factor=2
        )
        login(ctx, BASE)
        pg = ctx.new_page()
        pg.add_init_script("localStorage.setItem('i18nextLng','pt')")
        assert_demo_seed(pg)
        clean_stale_frames()

        # f1 — painel principal
        pg.goto(f"{BASE}/", wait_until="domcontentloaded")
        pg.wait_for_timeout(6000)
        pg.add_style_tag(content=HIDE_SCROLL)
        pg.wait_for_timeout(2500)  # count-up animations
        pg.screenshot(path=f"{OUT}/f1-dashboard.png")
        print("f1-dashboard")

        # f3 — detalhe de reparação com orçamento aprovado
        pg.goto(f"{BASE}/jobs/{QUOTE_JOB}", wait_until="domcontentloaded")
        pg.wait_for_timeout(5000)
        pg.add_style_tag(content=HIDE_SCROLL)
        # falha ruidosa de propósito: um frame errado no vídeo é pior que
        # a captura rebentar — o operador vê o problema na hora
        pg.get_by_text("Orçamentos").first.scroll_into_view_if_needed()
        pg.evaluate("window.scrollBy(0, -140)")
        pg.wait_for_timeout(1200)
        pg.screenshot(path=f"{OUT}/f3-quote.png")
        print("f3-quote")

        # f2 — modal de check-in preenchido (passo 1)
        pg.goto(f"{BASE}/jobs", wait_until="domcontentloaded")
        pg.wait_for_timeout(4000)
        pg.get_by_role("button", name="check-in").first.click()
        pg.wait_for_timeout(1500)
        pg.get_by_placeholder("Comece a digitar o nome").fill("Mariana Costa")
        pg.get_by_placeholder("+351").fill("912345678")
        brand = pg.get_by_placeholder("Pesquisar marcas")
        brand.click()
        brand.fill("Apple")
        pg.wait_for_timeout(1000)
        pg.get_by_text("Apple", exact=True).first.click()
        pg.wait_for_timeout(800)
        pg.add_style_tag(content=HIDE_SCROLL)
        pg.screenshot(path=f"{OUT}/f2-checkin.png")
        print("f2-checkin")

        b.close()
    print("captura completa — corre build.py para montar")


main()
