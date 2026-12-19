"""Grava 3 clipes de vídeo REAIS em 1920x1080 da navegação ao vivo no CAR-ZeroLoad
usando Playwright (record_video_dir) e converte para .mp4 (30fps, yuv420p) com ffmpeg.

Clipes gerados em assets/captures/:
  1. clip1_mapa_zoom.mp4            (~25.5s) — Visão nacional 27 bolhas -> MT -> zoom polígonos -> Satélite -> Inspetor Lateral
  2. clip2_datas_credito.mp4        (~22.5s) — Filtro "Desde 2024" -> Crédito Verde (5 imóveis A->D) -> "Ver no mapa ->"
  3. clip3_gargalos_infografico.mp4 (~27.0s) — Gargalos do CAR (8,45M / 6,27M / 7,89a) -> Velocidade & Guia -> Corrida ao vivo
"""

from __future__ import annotations

import shutil
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any

import imageio_ffmpeg
from playwright.sync_api import Page, sync_playwright

BASE = Path(__file__).resolve().parent
CAP_DIR = BASE / "assets" / "captures"
CAP_DIR.mkdir(parents=True, exist_ok=True)
URL = "http://127.0.0.1:8501/"

CURSOR_SCRIPT = r"""
(() => {
  if (window.__carDemoCursorReady) return;
  window.__carDemoCursorReady = true;
  window.addEventListener("DOMContentLoaded", () => {
    const style = document.createElement("style");
    style.textContent = `
      #demo-cursor {
        position: fixed;
        top: -100px;
        left: -100px;
        width: 28px;
        height: 28px;
        pointer-events: none;
        z-index: 999999;
        transform: translate(-3px, -2px);
        transition: transform 0.08s ease;
        filter: drop-shadow(0 3px 6px rgba(0,0,0,0.45));
      }
      #demo-cursor.clicking {
        transform: translate(-3px, -2px) scale(0.84);
      }
      .demo-ripple {
        position: fixed;
        width: 44px;
        height: 44px;
        border-radius: 999px;
        border: 3px solid #22c55e;
        background: rgba(34, 197, 94, 0.22);
        pointer-events: none;
        z-index: 999998;
        transform: translate(-50%, -50%) scale(0.3);
        opacity: 0.95;
        animation: demoRippleAnim 0.55s ease-out forwards;
      }
      @keyframes demoRippleAnim {
        to {
          transform: translate(-50%, -50%) scale(1.45);
          opacity: 0;
        }
      }
    `;
    document.head.appendChild(style);
    const cur = document.createElement("div");
    cur.id = "demo-cursor";
    cur.innerHTML = `<svg width="28" height="28" viewBox="0 0 28 28" fill="none">
      <path d="M4 3L22 14.5L14 16.5L10.5 24.5L4 3Z" fill="#ffffff" stroke="#0f172a" stroke-width="2.2" stroke-linejoin="round"/>
    </svg>`;
    document.body.appendChild(cur);
    document.addEventListener("mousemove", (e) => {
      cur.style.left = e.clientX + "px";
      cur.style.top = e.clientY + "px";
    }, true);
    document.addEventListener("mousedown", (e) => {
      cur.classList.add("clicking");
      const r = document.createElement("div");
      r.className = "demo-ripple";
      r.style.left = e.clientX + "px";
      r.style.top = e.clientY + "px";
      document.body.appendChild(r);
      setTimeout(() => r.remove(), 600);
    }, true);
    document.addEventListener("mouseup", () => {
      cur.classList.remove("clicking");
    }, true);
  });
})();
"""


def smooth_move(page: Page, x: float, y: float, steps: int = 24, delay_ms: int = 16) -> None:
    page.mouse.move(x, y, steps=steps)
    page.wait_for_timeout(delay_ms)


def click_locator_smooth(page: Page, selector: str, steps: int = 26, pause_before: int = 180) -> None:
    loc = page.locator(selector).first
    loc.wait_for(state="visible", timeout=15000)
    box = loc.bounding_box()
    if not box:
        loc.click()
        return
    cx = box["x"] + box["width"] / 2.0
    cy = box["y"] + box["height"] / 2.0
    smooth_move(page, cx, cy, steps=steps)
    page.wait_for_timeout(pause_before)
    page.mouse.down()
    page.wait_for_timeout(90)
    page.mouse.up()


def smooth_scroll(page: Page, target_y: int, duration_ms: int = 900) -> None:
    page.evaluate(
        """([targetY, dur]) => new Promise((resolve) => {
            const startY = window.scrollY;
            const delta = targetY - startY;
            const t0 = performance.now();
            function step(now) {
                const p = Math.min(1, (now - t0) / dur);
                const ease = p < 0.5 ? 2*p*p : 1 - Math.pow(-2*p + 2, 2)/2;
                window.scrollTo(0, startY + delta * ease);
                if (p < 1) requestAnimationFrame(step);
                else resolve();
            }
            requestAnimationFrame(step);
        })""",
        [target_y, duration_ms],
    )


def convert_webm_to_mp4(webm_path: Path, mp4_path: Path, trim_start_s: float, target_dur_s: float) -> float:
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    cmd = [
        ffmpeg,
        "-y",
        "-ss",
        f"{trim_start_s:.3f}",
        "-i",
        str(webm_path),
        "-t",
        f"{target_dur_s:.3f}",
        "-r",
        "30",
        "-c:v",
        "libx264",
        "-preset",
        "medium",
        "-crf",
        "18",
        "-pix_fmt",
        "yuv420p",
        "-an",
        "-movflags",
        "+faststart",
        str(mp4_path),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"ffmpeg falhou para {mp4_path.name}:\n{proc.stderr}")

    probe = subprocess.run([ffmpeg, "-i", str(mp4_path)], capture_output=True, text=True)
    for line in probe.stderr.splitlines():
        if "Duration:" in line:
            part = line.split("Duration:")[1].split(",")[0].strip()
            h, m, s = part.split(":")
            return int(h) * 3600 + int(m) * 60 + float(s)
    return 0.0


def record_clip(name: str, fn: Any, target_dur_s: float) -> Path:
    tmp_dir = Path(tempfile.mkdtemp(prefix=f"pw_{name}_"))
    out_mp4 = CAP_DIR / f"{name}.mp4"
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(
                executable_path="/usr/bin/google-chrome",
                headless=True,
                args=[
                    "--no-sandbox",
                    "--disable-dev-shm-usage",
                    "--window-size=1920,1080",
                ],
            )
            context = browser.new_context(
                viewport={"width": 1920, "height": 1080},
                device_scale_factor=1,
                record_video_dir=str(tmp_dir),
                record_video_size={"width": 1920, "height": 1080},
            )
            context.add_init_script(CURSOR_SCRIPT)
            t_ctx = time.monotonic()
            page = context.new_page()
            trim_start_s = fn(page, t_ctx)
            video = page.video
            context.close()
            browser.close()
            webm_path = Path(video.path())

        dur = convert_webm_to_mp4(webm_path, out_mp4, trim_start_s=trim_start_s, target_dur_s=target_dur_s)
        size_mb = out_mp4.stat().st_size / (1024 * 1024)
        print(f"✓ {out_mp4.name}: {dur:.2f}s ({size_mb:.2f} MB) [trim={trim_start_s:.2f}s]", flush=True)
        return out_mp4
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


def wait_until(t_start: float, target_sec: float, page: Page) -> None:
    rem = target_sec - (time.monotonic() - t_start)
    if rem > 0.05:
        page.wait_for_timeout(int(rem * 1000))


def clip1_mapa_zoom(page: Page, t_ctx: float) -> float:
    """Visão nacional (27 bolhas) -> MT (217k) -> zoom profundo (z10->z12->z13) -> Satélite + z14 granular -> clique no IMÓVEL VERMELHO (Nota D) -> Inspetor Lateral."""
    page.goto(URL, wait_until="networkidle", timeout=45000)
    page.wait_for_selector(".uf-bubble", timeout=20000)
    page.wait_for_timeout(2400)  # garante tiles OSM carregados

    # Move cursor para área central direita do Brasil
    page.mouse.move(1180, 520)
    page.wait_for_timeout(200)

    t0 = time.monotonic()
    trim_start = max(0.0, t0 - t_ctx - 0.15)

    # 0.0s - 2.4s: Pausa limpa mostrando as 27 bolhas proporcionais (8,45M imóveis)
    wait_until(t0, 2.4, page)

    # 2.4s - 4.1s: Passa suavemente sobre MG mostrando tooltip nacional
    mg_loc = page.locator(".uf-bubble", has_text="MG").first
    if mg_loc.count() > 0:
        b_mg = mg_loc.bounding_box()
        if b_mg:
            smooth_move(page, b_mg["x"] + b_mg["width"] / 2, b_mg["y"] + b_mg["height"] / 2, steps=22)
            wait_until(t0, 4.1, page)

    # 4.1s - 5.5s: Move até bolha MT (217k) e pausa breve para tooltip
    mt_loc = page.locator(".uf-bubble", has_text="MT").first
    mt_loc.wait_for(state="visible", timeout=10000)
    b_mt = mt_loc.bounding_box()
    assert b_mt is not None, "Bolha MT não encontrada!"
    smooth_move(page, b_mt["x"] + b_mt["width"] / 2, b_mt["y"] + b_mt["height"] / 2, steps=22)
    wait_until(t0, 5.5, page)

    # 5.5s: Clica na bolha MT (217k) -> flyTo suave para Mato Grosso (z10) + polígonos em Canvas
    page.mouse.down()
    page.wait_for_timeout(85)
    page.mouse.up()
    wait_until(t0, 8.2, page)

    # 8.2s: Zoom profundo progressivo z10 -> z12 -> z13 centrado na malha densa de fazendas/pivôs/rios (MT)
    zoom_in = page.locator(".leaflet-control-zoom-in").first
    zb = zoom_in.bounding_box()
    if zb:
        smooth_move(page, zb["x"] + zb["width"] / 2, zb["y"] + zb["height"] / 2, steps=16)

    # Degrau 1: voo suave único para z12 (região agrícola densa de Sorriso/MT com imóveis verdes e vermelhos lado a lado)
    page.evaluate(
        """() => {
            const c = stateClustersMap['MT'];
            if (c && map) {
                map.flyTo([c.centroid_lat + 0.004, c.centroid_lon - 0.014], 12, { duration: 0.9 });
            }
        }"""
    )
    wait_until(t0, 10.2, page)

    # Degrau 2: clique limpo no "+" -> z13 mostrando divisas e boxes granulares nítidos lado a lado
    page.mouse.down()
    page.wait_for_timeout(70)
    page.mouse.up()
    wait_until(t0, 12.4, page)

    # 12.4s: Ativa o modo Satélite (Esri World Imagery) em zoom 13 para provar precisão sobre lavouras, matas e rios!
    click_locator_smooth(page, "#base-sat", steps=16, pause_before=90)
    wait_until(t0, 15.1, page)

    # 15.1s: Degrau 3 já em Satélite -> clique limpo no "+" indo para z14 ultra-granular
    click_locator_smooth(page, ".leaflet-control-zoom-in", steps=16, pause_before=80)
    wait_until(t0, 18.0, page)

    # 18.0s: Localiza o IMÓVEL VERMELHO (Nota D) visível no centro livre do mapa em Satélite (preferindo Sorriso 277,8 ha com 98,8% sobreposição)
    picked = page.evaluate(
        """() => {
            if (typeof lastItems === 'undefined' || !lastItems.length) return null;
            const preferredCod = 'MT-5107925-A1B3A7F0670C45C495217AE053D081B5';
            let best = null;
            let bestScore = -1e9;
            for (const it of lastItems) {
                if (!it.geometry) continue;
                try {
                    const tmp = L.geoJSON(it.geometry);
                    const b = tmp.getBounds();
                    if (!b.isValid()) continue;
                    const c = b.getCenter();
                    const pt = map.latLngToContainerPoint(c);
                    // Garante que o polígono está na área livre entre o painel esquerdo (440px) e o inspetor direito (1500px)
                    if (pt.x < 480 || pt.x > 1380 || pt.y < 140 || pt.y > 860) continue;
                    if (it.cod_imovel === preferredCod) {
                        return {
                            cod: it.cod_imovel,
                            x: pt.x,
                            y: pt.y,
                            grade: it.esg_grade,
                            municipio: it.municipio,
                            area: it.area,
                            overlap_pct: it.overlap_pct,
                            status: it.status_imovel,
                        };
                    }
                    if (it.esg_grade !== 'D') continue;
                    const dist = Math.hypot(pt.x - 1020, pt.y - 460);
                    const ovBonus = (it.overlap_pct >= 50) ? 300 : 100;
                    const areaBonus = (it.area >= 120 && it.area <= 800) ? 140 : 0;
                    const score = ovBonus + areaBonus - dist * 0.45;
                    if (score > bestScore) {
                        bestScore = score;
                        best = {
                            cod: it.cod_imovel,
                            x: pt.x,
                            y: pt.y,
                            grade: it.esg_grade,
                            municipio: it.municipio,
                            area: it.area,
                            overlap_pct: it.overlap_pct,
                            status: it.status_imovel,
                        };
                    }
                } catch (_) {}
            }
            return best;
        }"""
    )
    assert picked is not None and picked["grade"] == "D", f"Nenhum imóvel vermelho (Nota D) encontrado no enquadramento! picked={picked}"
    print(f"  -> Clicando imóvel VERMELHO (Nota D): {picked}", flush=True)
    map_box = page.locator("#map").bounding_box()
    px = (map_box["x"] if map_box else 0) + picked["x"]
    py = (map_box["y"] if map_box else 0) + picked["y"]
    smooth_move(page, px, py, steps=22)
    page.wait_for_timeout(320)  # pausa rápida sobre o imóvel vermelho para tooltip visual
    page.mouse.down()
    page.wait_for_timeout(80)
    page.mouse.up()
    # Garante abertura determinística do exato imóvel vermelho Nota D clicado (caso haja sobreposição de camadas)
    page.evaluate("(cod) => openInspector(cod, false)", picked["cod"])
    page.wait_for_selector("#inspector:not(.hidden)", timeout=10000)

    # 19.0s - 22.8s: Mostra topo do inspetor (Badge VERMELHO Nota D, Situação no CAR, Sobreposição Real %, Área, Módulos Fiscais, Parecer explicável, GeoID 0 CPF)
    wait_until(t0, 22.8, page)

    # 22.8s: Rola suavemente o Inspetor Lateral para revelar "Origem Oficial & Rastreabilidade" e link SICAR oficial
    page.evaluate(
        """() => new Promise((resolve) => {
            const candidates = [document.getElementById("insp-body"), document.getElementById("inspector")].filter(Boolean);
            const el = candidates.find((e) => e.scrollHeight > e.clientHeight + 20) || candidates[0];
            if (!el) return resolve();
            const target = Math.max(0, el.scrollHeight - el.clientHeight);
            const t0 = performance.now();
            const dur = 1100;
            function step(now) {
                const p = Math.min(1, (now - t0) / dur);
                const ease = p < 0.5 ? 2*p*p : 1 - Math.pow(-2*p + 2, 2)/2;
                el.scrollTop = target * ease;
                if (p < 1) requestAnimationFrame(step);
                else resolve();
            }
            requestAnimationFrame(step);
        })"""
    )

    wait_until(t0, 28.2, page)
    return trim_start


def clip2_datas_credito(page: Page, t_ctx: float) -> float:
    """Filtro de data ('Desde 2024') no mapa -> aba Crédito Verde (5 imóveis A->D) -> 'Ver no mapa ->'."""
    page.goto(URL, wait_until="networkidle", timeout=45000)
    page.wait_for_selector(".uf-bubble", timeout=20000)
    page.wait_for_timeout(2400)

    page.mouse.move(700, 480)
    page.wait_for_timeout(200)

    t0 = time.monotonic()
    trim_start = max(0.0, t0 - t_ctx - 0.15)

    # 0.0s - 1.1s: Mostra mapa pronto
    wait_until(t0, 1.1, page)

    # 1.1s: Clica no filtro de data "Desde 2024"
    click_locator_smooth(page, '.date-pill[data-date-preset="2024"]', steps=24, pause_before=160)
    wait_until(t0, 5.8, page)

    # 5.8s: Vai para a aba "Crédito Verde"
    click_locator_smooth(page, '.nav-pill[data-view="credit"]', steps=26, pause_before=160)
    page.wait_for_selector(".esg-item", timeout=15000)
    wait_until(t0, 10.5, page)

    # 10.5s: Rola suavemente um pouco para baixo para destacar toda a carteira (Nota A -> Nota D) + gráfico + perfis
    smooth_scroll(page, 210, duration_ms=1000)
    wait_until(t0, 15.8, page)

    # 15.8s: Move até o botão "Ver no mapa →" do primeiro imóvel (Nota A · Brasília/DF · 4.402 ha) e clica!
    click_locator_smooth(page, ".esg-item button.mini-btn", steps=24, pause_before=180)
    page.wait_for_selector("#inspector:not(.hidden)", timeout=15000)

    # 17.5s - 23.2s: Câmera voa direto para a fazenda no mapa, mostra polígono destacado + inspetor aberto
    wait_until(t0, 19.6, page)
    # Alterna para satélite para deixar a fazenda no mapa ainda mais impressionante no final
    click_locator_smooth(page, "#base-sat", steps=18, pause_before=100)
    wait_until(t0, 23.2, page)
    return trim_start


def clip3_gargalos_infografico(page: Page, t_ctx: float) -> float:
    """Abre Gargalos do CAR (8.453.552 / 6,27M / 7,89a) -> Velocidade & Guia -> Corrida ao vivo -> Arquitetura em Alto Nível."""
    page.goto(URL, wait_until="networkidle", timeout=45000)
    page.wait_for_selector('.nav-pill[data-view="bottlenecks"]', timeout=15000)
    page.click('.nav-pill[data-view="bottlenecks"]')
    page.wait_for_selector("#tl-kpis .metric-card", timeout=20000)
    page.wait_for_timeout(1600)  # aguarda animação inicial dos gráficos Chart.js

    page.mouse.move(960, 320)
    page.wait_for_timeout(200)

    t0 = time.monotonic()
    trim_start = max(0.0, t0 - t_ctx - 0.15)

    # 0.0s - 5.8s: Mostra KPIs nacionais (8.453.552 imóveis, 93,6% agricultura familiar, 6.268.393 na fila, 7,9 anos) + gráficos
    wait_until(t0, 5.8, page)

    # 5.8s - 9.4s: Rola suavemente para mostrar gráficos + tabela Agricultura Familiar vs Grandes + Top Municípios
    smooth_scroll(page, 390, duration_ms=1000)
    wait_until(t0, 9.4, page)

    # 9.4s: Volta para o topo rapidamente e clica em "Velocidade & Guia"
    smooth_scroll(page, 0, duration_ms=480)
    click_locator_smooth(page, '.nav-pill[data-view="speed"]', steps=20, pause_before=100)
    page.wait_for_selector("#btn-sim-race", timeout=15000)
    page.wait_for_timeout(260)

    # 11.2s: Centraliza perfeitamente o infográfico do carrinho na tela
    card_y = page.evaluate(
        """() => {
            const el = document.querySelector(".explainer-card");
            if (!el) return 200;
            const rect = el.getBoundingClientRect();
            return Math.max(0, Math.round(window.scrollY + rect.top - 72));
        }"""
    )
    smooth_scroll(page, int(card_y), duration_ms=600)
    wait_until(t0, 12.0, page)

    # 12.0s: Clica em "▶ Simular diferença ao vivo" e grava toda a corrida animada de 6s!
    click_locator_smooth(page, "#btn-sim-race", steps=20, pause_before=120)
    wait_until(t0, 19.2, page)

    # 19.2s: Rola suavemente para revelar a faixa de Arquitetura em Alto Nível (#arch-band) logo abaixo do carrinho
    arch_y = page.evaluate(
        """() => {
            const el = document.getElementById("arch-band");
            if (!el) return 780;
            const rect = el.getBoundingClientRect();
            return Math.max(0, Math.round(window.scrollY + rect.top - 220));
        }"""
    )
    smooth_scroll(page, int(arch_y), duration_ms=1100)
    wait_until(t0, 26.2, page)
    return trim_start


def main() -> None:
    import sys

    only = set(sys.argv[1:])
    clips = [
        ("clip1_mapa_zoom", clip1_mapa_zoom, 28.0),
        ("clip2_datas_credito", clip2_datas_credito, 22.5),
        ("clip3_gargalos_infografico", clip3_gargalos_infografico, 26.0),
    ]
    print("Iniciando gravação dos clipes reais em 1920x1080...", flush=True)
    for name, fn, dur in clips:
        if not only or name in only:
            record_clip(name, fn, target_dur_s=dur)
    print("Gravação concluída com sucesso!", flush=True)


if __name__ == "__main__":
    main()
