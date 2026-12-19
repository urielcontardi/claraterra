"""Captura telas REAIS em 1920x1080 da nova interface limpa do CAR-ZeroLoad."""

from __future__ import annotations

from pathlib import Path
from playwright.sync_api import sync_playwright

BASE = Path(__file__).resolve().parent
CAP_DIR = BASE / "assets" / "captures"
CAP_DIR.mkdir(parents=True, exist_ok=True)
URL = "http://127.0.0.1:8501/"


def main() -> None:
    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path="/usr/bin/google-chrome",
            headless=True,
            args=["--no-sandbox", "--disable-gpu"],
        )
        page = browser.new_page(viewport={"width": 1920, "height": 1080}, device_scale_factor=1)
        page.goto(URL, wait_until="networkidle", timeout=30000)
        page.wait_for_timeout(2500)

        # 1. Hero + Mapa DF inicial
        page.screenshot(path=str(CAP_DIR / "01_mapa_df.png"))
        print("Capturado 01_mapa_df.png")

        # 2. Clique no atalho 1-clique da Amazônia Legal + rola suavemente para o mapa/filtros
        page.click("#qa-amazonia")
        page.wait_for_timeout(2600)
        page.evaluate("window.scrollTo(0, 270)")
        page.wait_for_timeout(400)
        page.screenshot(path=str(CAP_DIR / "02_mapa_ap_filtrado.png"))
        print("Capturado 02_mapa_ap_filtrado.png")

        # 3. Abre Raio-X do primeiro imóvel (Código Anônimo + Sobreposição + Crédito Verde)
        page.locator("#results-tbody tr").first.click()
        page.wait_for_timeout(1200)
        page.evaluate("window.scrollTo(0, 560)")
        page.wait_for_timeout(400)
        page.screenshot(path=str(CAP_DIR / "03_detalhe_geoid.png"))
        print("Capturado 03_detalhe_geoid.png")

        # 4. Aba Verificador de Crédito Verde com 5 imóveis reais analisados
        page.evaluate("window.scrollTo(0, 260)")
        page.click("#qa-credito")
        page.wait_for_timeout(2200)
        page.evaluate("window.scrollTo(0, 260)")
        page.wait_for_timeout(400)
        page.screenshot(path=str(CAP_DIR / "04_esg_lote_clusters.png"))
        print("Capturado 04_esg_lote_clusters.png")

        # 5. Aba Fila e Gargalos do CAR (Painel do Gestor Público)
        page.click("#qa-fila")
        page.wait_for_timeout(2200)
        page.evaluate("window.scrollTo(0, 260)")
        page.wait_for_timeout(400)
        page.screenshot(path=str(CAP_DIR / "05_timeline_mgi.png"))
        print("Capturado 05_timeline_mgi.png")

        # 6. Aba Perguntar em Português
        page.click('.tab[data-tab="nlp"]')
        page.wait_for_timeout(600)
        page.locator(".nl-ex").first.click()
        page.wait_for_timeout(1500)
        page.evaluate("window.scrollTo(0, 260)")
        page.wait_for_timeout(400)
        page.screenshot(path=str(CAP_DIR / "06_nl_sql.png"))
        print("Capturado 06_nl_sql.png")

        # 7. Aba Comparativo de Velocidade e Guia
        page.click('.tab[data-tab="knowledge"]')
        page.wait_for_timeout(1500)
        page.evaluate("window.scrollTo(0, 260)")
        page.wait_for_timeout(400)
        page.screenshot(path=str(CAP_DIR / "07_benchmarks_hub.png"))
        print("Capturado 07_benchmarks_hub.png")

        browser.close()
    print("Todas as 7 novas capturas limpas em 1920x1080 concluídas!")


if __name__ == "__main__":
    main()
