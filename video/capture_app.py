"""Captura telas REAIS em 1920x1080 do CAR-ZeroLoad rodando em http://127.0.0.1:8501
usando Playwright + Google Chrome instalado na máquina.
"""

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

        # 1. Mapa DF carregado (estado inicial real)
        page.screenshot(path=str(CAP_DIR / "01_mapa_df.png"))
        print("Capturado 01_mapa_df.png")

        # 2. Filtra Amapá (Amazônia Legal) <= 4 MF com sobreposição + abre detalhe do imóvel
        page.select_option("#f-uf", "AP")
        page.select_option("#f-status", "AT")
        page.fill("#f-max-mf", "4")
        page.select_option("#f-overlap", "true")
        page.click("#btn-search")
        page.wait_for_timeout(2500)
        page.screenshot(path=str(CAP_DIR / "02_mapa_ap_filtrado.png"))
        print("Capturado 02_mapa_ap_filtrado.png")

        # Abre o Raio-X do primeiro imóvel (Passaporte GeoID + ISO 19157 + ESG)
        page.locator("#results-tbody tr").first.click()
        page.wait_for_timeout(1200)
        page.screenshot(path=str(CAP_DIR / "03_detalhe_geoid.png"))
        print("Capturado 03_detalhe_geoid.png")

        # 3. Aba 4: Inteligência ESG, GeoID & Clusters (com lote de 5 imóveis reais verificado)
        page.click('.tab[data-tab="esg"]')
        page.wait_for_timeout(1800)
        page.click("#btn-esg-sample")
        page.wait_for_timeout(1000)
        page.click("#btn-esg-check")
        page.wait_for_timeout(1500)
        page.screenshot(path=str(CAP_DIR / "04_esg_lote_clusters.png"))
        print("Capturado 04_esg_lote_clusters.png")

        # 4. Aba 3: Dashboard Linha do Tempo & Gargalos (MGI/SFB)
        page.click('.tab[data-tab="timeline"]')
        page.wait_for_timeout(2200)
        page.screenshot(path=str(CAP_DIR / "05_timeline_mgi.png"))
        print("Capturado 05_timeline_mgi.png")

        # 5. Aba 2: Assistente em Linguagem Natural (NL-to-Spatial-SQL)
        page.click('.tab[data-tab="nlp"]')
        page.wait_for_timeout(600)
        page.locator(".nl-ex").first.click()
        page.wait_for_timeout(1500)
        page.screenshot(path=str(CAP_DIR / "06_nl_sql.png"))
        print("Capturado 06_nl_sql.png")

        # 6. Aba 5: Hub de Conhecimento & Benchmarks Reais
        page.click('.tab[data-tab="knowledge"]')
        page.wait_for_timeout(1500)
        page.screenshot(path=str(CAP_DIR / "07_benchmarks_hub.png"))
        print("Capturado 07_benchmarks_hub.png")

        browser.close()
    print("Todas as 7 capturas reais em 1920x1080 concluídas!")


if __name__ == "__main__":
    main()
