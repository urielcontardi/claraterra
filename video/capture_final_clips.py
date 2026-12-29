"""Grava os 4 clipes REAIS da interface Claraterra em 1920x1080 @ 30fps via Playwright do servidor local
http://127.0.0.1:8501/?v=claraterra para o Vídeo 2 (Protótipo Técnico ao Vivo).

Clipes gerados em video/assets/captures_final/ e copiados para video/remotion-app/public/captures_final/:
  1. clip_claraterra_mapa_7camadas.mp4    (~38s) — Mapa 27 UFs -> Satélite z14 -> Jaciara/MT (OpenASV-SINAFLOR asv_federal_publicada) & Altamira/PA (IBAMA + PRODES + CMN 5.267 >300 ha)
  2. clip_claraterra_dossie_bonus_cli.mp4 (~38s) — Aba Dossiê & Pré-Triagem (1-Clique) -> 4 cards + Modo Bônus Verde DF (5/5) + TRACES NT + CLI Zero-Data-Egress + Dossiê HTML/PDF aberto
  3. clip_claraterra_dpg_colombia_yaml.mp4 (~32s) — Aba DPG Global (Colômbia) -> Mapa real Amazonas -> Caquetá + Visualizador Rule-as-Code YAML (cmn_5193, cmn_5303, international_eudr_demo) + 9 indicadores UN DPGA
  4. clip_claraterra_nlp_gargalos_bench.mp4 (~28s) — Busca NLP Offline (Alfenas · 5.571 IBGE + SQL) + Gargalos 27 UFs (6,27M fila) + Velocidade & Guia (Benchmark ao vivo MG + cards)
"""

from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

import imageio_ffmpeg
from playwright.sync_api import Page, sync_playwright

BASE = Path(__file__).resolve().parent
CAP_DIR = BASE / "assets" / "captures_final"
PUB_CAP_DIR = BASE / "remotion-app" / "public" / "captures_final"
PREVIEW_DIR = BASE / "previews" / "clips_claraterra"
CAP_DIR.mkdir(parents=True, exist_ok=True)
PUB_CAP_DIR.mkdir(parents=True, exist_ok=True)
PREVIEW_DIR.mkdir(parents=True, exist_ok=True)

URL = "http://127.0.0.1:8501/?v=claraterra"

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
        width: 46px;
        height: 46px;
        border-radius: 999px;
        border: 3px solid #16a34a;
        background: rgba(22, 163, 74, 0.24);
        pointer-events: none;
        z-index: 999998;
        transform: translate(-50%, -50%) scale(0.3);
        opacity: 0.95;
        animation: demoRippleAnim 0.58s ease-out forwards;
      }
      @keyframes demoRippleAnim {
        to {
          transform: translate(-50%, -50%) scale(1.5);
          opacity: 0;
        }
      }
    `;
    document.head.appendChild(style);
    const cur = document.createElement("div");
    cur.id = "demo-cursor";
    cur.innerHTML = `<svg width="28" height="28" viewBox="0 0 28 28" fill="none">
      <path d="M4 3L22 14.5L14 16.5L10.5 24.5L4 3Z" fill="#ffffff" stroke="#0d1b16" stroke-width="2.2" stroke-linejoin="round"/>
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
      setTimeout(() => r.remove(), 620);
    }, true);
    document.addEventListener("mouseup", () => {
      cur.classList.remove("clicking");
    }, true);
  });
})();
"""


def wait_tiles_loaded(page: Page, settle_ms: int = 550, timeout_ms: int = 9000) -> None:
    """Espera 100% das tiles Leaflet carregarem (zero quadrado cinza)."""
    t0 = time.monotonic()
    while (time.monotonic() - t0) * 1000 < timeout_ms:
        ok = page.evaluate(
            """() => {
                const imgs = Array.from(document.querySelectorAll('img.leaflet-tile'));
                if (imgs.length === 0) return false;
                return imgs.every(img => img.complete && img.naturalWidth > 0);
            }"""
        )
        if ok:
            break
        page.wait_for_timeout(160)
    page.wait_for_timeout(settle_ms)


def smooth_move(page: Page, x: float, y: float, steps: int = 22, delay_ms: int = 14) -> None:
    page.mouse.move(x, y, steps=steps)
    page.wait_for_timeout(delay_ms)


def click_locator_smooth(page: Page, selector: str, steps: int = 22, pause_before: int = 140) -> None:
    loc = page.locator(selector).first
    loc.wait_for(state="visible", timeout=15000)
    loc.scroll_into_view_if_needed()
    box = loc.bounding_box()
    if not box:
        loc.click()
        return
    cx = box["x"] + box["width"] / 2.0
    cy = box["y"] + box["height"] / 2.0
    smooth_move(page, cx, cy, steps=steps)
    page.wait_for_timeout(pause_before)
    page.mouse.down()
    page.wait_for_timeout(85)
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


def smooth_scroll_inspector(page: Page, target_selector: str | None = None, offset_px: int = 16, duration_ms: int = 1000) -> None:
    """Rola suavemente o container rolável real do Inspetor (#insp-body ou #inspector)."""
    page.evaluate(
        """([targetSel, offsetPx, dur]) => new Promise((resolve) => {
            const candidates = [document.getElementById('insp-body'), document.getElementById('inspector')].filter(Boolean);
            const el = candidates.find((e) => e.scrollHeight > e.clientHeight + 20) || candidates[0];
            if (!el) return resolve();
            const maxTop = Math.max(0, el.scrollHeight - el.clientHeight);
            const startTop = el.scrollTop;
            let dest = maxTop;
            if (targetSel === '__TOP__') {
                dest = 0;
            } else if (targetSel) {
                const targetEl = el.querySelector(targetSel);
                if (targetEl) {
                    const elRect = el.getBoundingClientRect();
                    const tRect = targetEl.getBoundingClientRect();
                    dest = Math.min(maxTop, Math.max(0, startTop + (tRect.top - elRect.top) - offsetPx));
                }
            }
            const delta = dest - startTop;
            const t0 = performance.now();
            function step(now) {
                const p = Math.min(1, (now - t0) / dur);
                const ease = p < 0.5 ? 2*p*p : 1 - Math.pow(-2*p + 2, 2)/2;
                el.scrollTop = startTop + delta * ease;
                if (p < 1) requestAnimationFrame(step);
                else resolve();
            }
            requestAnimationFrame(step);
        })""",
        [target_selector, offset_px, duration_ms],
    )


def wait_until(t_start: float, target_sec: float, page: Page) -> None:
    rem = target_sec - (time.monotonic() - t_start)
    if rem > 0.04:
        page.wait_for_timeout(int(rem * 1000))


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


def extract_keyframes(mp4_path: Path, timestamps_s: list[float]) -> list[Path]:
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    out_paths: list[Path] = []
    for idx, ts in enumerate(timestamps_s, start=1):
        out_png = PREVIEW_DIR / f"{mp4_path.stem}_frame{idx}_{int(ts)}s.png"
        subprocess.run(
            [
                ffmpeg,
                "-y",
                "-ss",
                f"{ts:.2f}",
                "-i",
                str(mp4_path),
                "-frames:v",
                "1",
                str(out_png),
            ],
            capture_output=True,
            check=True,
        )
        out_paths.append(out_png)
    return out_paths


def record_clip(name: str, fn: Any, target_dur_s: float, preview_times: list[float]) -> Path:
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
                accept_downloads=True,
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
        shutil.copy2(out_mp4, PUB_CAP_DIR / out_mp4.name)
        frames = extract_keyframes(out_mp4, preview_times)
        size_mb = out_mp4.stat().st_size / (1024 * 1024)
        print(
            f"✓ {out_mp4.name}: {dur:.2f}s ({size_mb:.2f} MB) [trim={trim_start_s:.2f}s] -> previews: {[f.name for f in frames]}",
            flush=True,
        )
        return out_mp4
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


# ==============================================================================
# CLIP 1: Mapa 27 UFs -> Satélite z14 -> Inspetor 7 Camadas + OpenASV-SINAFLOR
#         Jaciara/MT (asv_federal_publicada) & Altamira/PA (IBAMA + PRODES + CMN 5.267)
# ==============================================================================
def clip_c1v2_mapa_7camadas(page: Page, t_ctx: float) -> float:
    COD_JACIARA = "MT-5104807-5F213999E3384BFFAC2B3DE7D65367CD"
    COD_ALTAMIRA = "PA-1500602-AD21F6F3E99E4C1797347C6D1EA55DFE"

    page.goto(URL, wait_until="networkidle", timeout=45000)
    page.wait_for_selector(".uf-bubble", timeout=20000)
    wait_tiles_loaded(page, settle_ms=800)

    page.mouse.move(1140, 480)
    page.wait_for_timeout(150)

    t0 = time.monotonic()
    trim_start = max(0.0, t0 - t_ctx - 0.12)

    # 0.0 - 2.6s: Visão nacional limpa (27 bolhas, 8,45M imóveis)
    wait_until(t0, 2.6, page)

    # 2.6 - 4.4s: Hover em MG e move para MT
    mg_loc = page.locator(".uf-bubble", has_text="MG").first
    if mg_loc.count() > 0:
        b_mg = mg_loc.bounding_box()
        if b_mg:
            smooth_move(page, b_mg["x"] + b_mg["width"] / 2, b_mg["y"] + b_mg["height"] / 2, steps=18)
            wait_until(t0, 3.8, page)

    mt_loc = page.locator(".uf-bubble", has_text="MT").first
    if mt_loc.count() > 0:
        b_mt = mt_loc.bounding_box()
        if b_mt:
            smooth_move(page, b_mt["x"] + b_mt["width"] / 2, b_mt["y"] + b_mt["height"] / 2, steps=18)
            page.wait_for_timeout(140)
            page.mouse.down()
            page.wait_for_timeout(80)
            page.mouse.up()
            page.wait_for_timeout(700)

    # 4.4 - 6.8s: Ativa modo Satélite (Esri World Imagery)
    click_locator_smooth(page, "#base-sat", steps=18, pause_before=100)
    page.wait_for_timeout(800)
    wait_tiles_loaded(page, settle_ms=350)
    wait_until(t0, 6.8, page)

    # 6.8 - 22.8s: Abre Jaciara/MT (PRODES 50,27 ha + OpenASV-SINAFLOR 65,32 ha = asv_federal_publicada)
    page.evaluate("(cod) => openInspector(cod, true)", COD_JACIARA)
    page.wait_for_selector("#inspector:not(.hidden)", timeout=15000)
    page.wait_for_selector(".insp-c1v2-block", timeout=15000)
    page.wait_for_timeout(900)
    wait_tiles_loaded(page, settle_ms=450)
    # Move cursor gentilmente sobre o inspetor
    smooth_move(page, 1660, 460, steps=18)
    wait_until(t0, 11.2, page)

    # Rola para Semáforo Normativo (5 Normas)
    smooth_scroll_inspector(page, target_selector=".insp-c1v2-block", offset_px=12, duration_ms=900)
    wait_until(t0, 15.6, page)

    # Rola para tabela das 7 Camadas Federais + Reconciliação Neutra OpenASV-SINAFLOR
    smooth_scroll_inspector(page, target_selector=".v2-layer-list", offset_px=48, duration_ms=1050)
    smooth_move(page, 1690, 690, steps=18)
    wait_until(t0, 22.8, page)

    # 22.8 - 38.0s: Abre Altamira/PA (717,3 ha · Embargo IBAMA + PRODES pós-2020 + Gatilho CMN 5.267 >300 ha)
    page.evaluate("(cod) => openInspector(cod, true)", COD_ALTAMIRA)
    page.wait_for_timeout(1000)
    wait_tiles_loaded(page, settle_ms=450)
    smooth_scroll_inspector(page, target_selector="__TOP__", duration_ms=300)
    smooth_move(page, 1650, 410, steps=16)
    wait_until(t0, 26.6, page)

    # Rola para Semáforo Normativo (5 Normas) de Altamira/PA
    smooth_scroll_inspector(page, target_selector=".insp-c1v2-block", offset_px=12, duration_ms=900)
    wait_until(t0, 31.2, page)

    # Rola para tabela das 7 Camadas Federais (IBAMA 392,2 ha + CNFP-B + PRODES)
    smooth_scroll_inspector(page, target_selector=".v2-layer-list", offset_px=44, duration_ms=1050)
    smooth_move(page, 1690, 560, steps=16)
    wait_until(t0, 38.0, page)
    return trim_start


# ==============================================================================
# CLIP 2: Aba Dossiê & Pré-Triagem (1-Clique) -> 4 cards + Modo Bônus Verde DF
#         + TRACES NT + CLI Zero-Data-Egress + Dossiê HTML/PDF aberto
# ==============================================================================
def clip_c1v2_dossie_bonus_cli(page: Page, t_ctx: float) -> float:
    page.goto(URL, wait_until="networkidle", timeout=45000)
    page.wait_for_selector('.nav-pill[data-view="credit"]', timeout=15000)
    page.click('.nav-pill[data-view="credit"]')
    page.wait_for_selector(".dossier-card", timeout=20000)
    page.wait_for_timeout(1200)  # Chart.js + layout 100% prontos

    page.mouse.move(960, 220)
    page.wait_for_timeout(150)

    t0 = time.monotonic()
    trim_start = max(0.0, t0 - t_ctx - 0.12)

    # 0.0 - 2.2s: Mostra topo da aba Dossiê & Pré-Triagem + botão 1-Clique
    wait_until(t0, 2.2, page)

    # 2.2 - 5.2s: Clica em "Gerar Dossiê 1-Clique (4 casos reais)"
    click_locator_smooth(page, "#btn-run-diverse-demo", steps=20, pause_before=150)
    page.wait_for_selector("#dossier-export-bar:not(.hidden)", timeout=15000)
    page.wait_for_timeout(700)
    wait_until(t0, 5.6, page)

    # 5.6 - 13.8s: Rola suavemente destacando trilha SHA-256 + Card 1 (Brasília/DF Modo Bônus Verde 5/5 Verdes) + Card CLI Zero-Data-Egress ao lado!
    smooth_scroll(page, 370, duration_ms=1050)
    smooth_move(page, 560, 520, steps=18)
    wait_until(t0, 12.2, page)

    # 12.2 - 15.8s: Rola um pouco mais para mostrar Card 2 (Jaciara/MT OpenASV) e os 4 cards da carteira
    smooth_scroll(page, 760, duration_ms=950)
    wait_until(t0, 15.8, page)

    # 15.8 - 22.8s: Volta para o topo dos botões (SHA-256 + TRACES NT + CLI Zero-Data-Egress)
    smooth_scroll(page, 260, duration_ms=850)
    page.wait_for_timeout(180)
    click_locator_smooth(page, "#btn-dl-dossier-traces", steps=18, pause_before=120)
    wait_until(t0, 19.2, page)

    # Destaca e clica no botão do bloco CLI Zero-Data-Egress (0 bytes enviados / 0 CPFs)
    click_locator_smooth(page, "#btn-copy-cli", steps=20, pause_before=140)
    wait_until(t0, 22.8, page)

    # 22.8 - 38.0s: Abre o Dossiê HTML/PDF oficial de Brasília/DF (Modo Bônus Verde 5/5 Verdes)
    dossier_url = "http://127.0.0.1:8501/api/v1/dossier/DF-5300108-0F88030695E54BA9BBB63E722493CB10/html?reference_date=2027-06-10"
    page.goto(dossier_url, wait_until="networkidle", timeout=20000)
    page.wait_for_timeout(500)
    smooth_move(page, 960, 320, steps=14)
    wait_until(t0, 27.2, page)

    # Rola suavemente pelo Dossiê HTML/PDF mostrando semáforo 5/5 Verdes, 7 camadas limpas, aviso MTE e SHA-256
    smooth_scroll(page, 560, duration_ms=1300)
    wait_until(t0, 32.5, page)
    smooth_scroll(page, 1180, duration_ms=1300)
    wait_until(t0, 38.0, page)
    return trim_start


# ==============================================================================
# CLIP 3: Aba DPG Global (Colômbia) -> Mapa real Amazonas -> Caquetá
#         + Rule-as-Code YAML (cmn_5193, cmn_5303, international_eudr_demo) + 9 Indicadores UN DPGA
# ==============================================================================
def clip_c1v2_dpg_colombia_yaml(page: Page, t_ctx: float) -> float:
    page.goto(URL, wait_until="networkidle", timeout=45000)
    page.wait_for_selector('.nav-pill[data-view="dpg"]', timeout=15000)
    page.click('.nav-pill[data-view="dpg"]')
    page.wait_for_selector("#dpg-compare-grid .dpg-country-card", timeout=20000)
    page.wait_for_selector(".rule-tab-btn", timeout=20000)
    page.wait_for_timeout(1600)
    wait_tiles_loaded(page, settle_ms=700)

    page.mouse.move(960, 260)
    page.wait_for_timeout(150)

    t0 = time.monotonic()
    trim_start = max(0.0, t0 - t_ctx - 0.12)

    # 0.0 - 4.0s: Topo da aba DPG Global (Brasil vs. Colômbia · 0 linhas alteradas · 9.260 UAFs · 4,15 s)
    wait_until(t0, 4.0, page)

    # 4.0 - 8.5s: Rola para centralizar o Mapa Ao Vivo da Colômbia (Amazonas / Leticia)
    smooth_scroll(page, 460, duration_ms=950)
    smooth_move(page, 940, 620, steps=18)
    wait_until(t0, 8.2, page)

    # 8.2 - 14.2s: Filtra departamento de Amazonas -> Caquetá ao vivo via DuckDB Spatial!
    sel_box = page.locator("#dpg-depto-select").bounding_box()
    if sel_box:
        smooth_move(page, sel_box["x"] + sel_box["width"] / 2, sel_box["y"] + sel_box["height"] / 2, steps=16)
    page.wait_for_timeout(140)
    page.select_option("#dpg-depto-select", value="Caquetá")
    page.wait_for_timeout(1300)
    wait_tiles_loaded(page, settle_ms=500)
    smooth_move(page, 960, 640, steps=18)
    wait_until(t0, 14.4, page)

    # 14.4 - 24.8s: Rola para o visualizador Rule-as-Code YAML + Matriz 9 Indicadores UN DPGA
    smooth_scroll(page, 1140, duration_ms=1050)
    page.wait_for_timeout(300)

    # Clica nas abas cmn_5193_2024.yaml, cmn_5303_2026.yaml e international_eudr_demo.yaml
    for fname, target_t in [
        ("cmn_5193_2024.yaml", 18.2),
        ("cmn_5303_2026.yaml", 21.4),
        ("international_eudr_demo.yaml", 25.0),
    ]:
        btn = page.locator(".rule-tab-btn", has_text=fname).first
        if btn.count() > 0:
            b = btn.bounding_box()
            if b:
                smooth_move(page, b["x"] + b["width"] / 2, b["y"] + b["height"] / 2, steps=16)
                page.wait_for_timeout(110)
                page.mouse.down()
                page.wait_for_timeout(75)
                page.mouse.up()
        wait_until(t0, target_t, page)

    # 25.0 - 32.0s: Rola suavemente pela matriz dos 9 Indicadores UN DPGA até o rodapé
    smooth_move(page, 1420, 600, steps=16)
    smooth_scroll(page, 1580, duration_ms=1200)
    wait_until(t0, 32.0, page)
    return trim_start


# ==============================================================================
# CLIP 4: Busca NLP Offline (Alfenas · 5.571 IBGE + SQL) + Gargalos 27 UFs
#         + Velocidade & Guia (Benchmark ao vivo MG + cards)
# ==============================================================================
def clip_c1v2_nlp_gargalos_bench(page: Page, t_ctx: float) -> float:
    page.goto(URL, wait_until="networkidle", timeout=45000)
    page.wait_for_selector(".uf-bubble", timeout=20000)
    wait_tiles_loaded(page, settle_ms=700)

    page.mouse.move(780, 420)
    page.wait_for_timeout(150)

    t0 = time.monotonic()
    trim_start = max(0.0, t0 - t_ctx - 0.12)

    # 0.0 - 4.4s: Digita busca NLP offline em português (5.571 municípios IBGE)
    click_locator_smooth(page, "#nl-input", steps=16, pause_before=100)
    page.keyboard.type("imóveis ativos em Alfenas até 4 módulos fiscais", delay=32)
    click_locator_smooth(page, ".btn-ask", steps=14, pause_before=80)
    page.wait_for_selector("#nl-banner:not(.hidden)", timeout=15000)
    page.wait_for_timeout(900)
    wait_tiles_loaded(page, settle_ms=350)
    wait_until(t0, 6.2, page)

    # 6.2 - 10.2s: Expande SQL auditável offline (IBGE 3101607) + destaque nos botões GeoParquet / OGC
    click_locator_smooth(page, "#nl-sql-wrap summary", steps=16, pause_before=90)
    wait_until(t0, 10.2, page)

    # 10.2 - 17.8s: Entra em "Gargalos do CAR" (27 UFs · 6,27M na fila)
    click_locator_smooth(page, '.nav-pill[data-view="bottlenecks"]', steps=18, pause_before=100)
    page.wait_for_selector("#tl-kpis .metric-card", timeout=20000)
    page.wait_for_timeout(1200)
    wait_until(t0, 14.2, page)
    smooth_scroll(page, 400, duration_ms=950)
    wait_until(t0, 17.8, page)

    # 17.8 - 28.0s: Entra em "Velocidade & Guia", dispara Benchmark ao Vivo MG + revela cards
    smooth_scroll(page, 0, duration_ms=420)
    click_locator_smooth(page, '.nav-pill[data-view="speed"]', steps=18, pause_before=100)
    page.wait_for_selector("#bench-cards .bench-card", timeout=15000)
    page.wait_for_timeout(350)
    click_locator_smooth(page, "#btn-live-bench", steps=18, pause_before=120)
    page.wait_for_selector("#live-bench-result:not(.hidden)", timeout=15000)
    page.wait_for_timeout(800)
    wait_until(t0, 23.2, page)
    smooth_scroll(page, 380, duration_ms=1100)
    wait_until(t0, 28.0, page)
    return trim_start


def main() -> None:
    only = set(sys.argv[1:])
    clips = [
        ("clip_claraterra_mapa_7camadas", clip_c1v2_mapa_7camadas, 38.0, [2.0, 14.5, 20.5, 30.0, 36.0]),
        ("clip_claraterra_dossie_bonus_cli", clip_c1v2_dossie_bonus_cli, 38.0, [8.5, 18.0, 25.5, 35.0]),
        ("clip_claraterra_dpg_colombia_yaml", clip_c1v2_dpg_colombia_yaml, 32.0, [2.5, 13.0, 23.5, 30.0]),
        ("clip_claraterra_nlp_gargalos_bench", clip_c1v2_nlp_gargalos_bench, 28.0, [8.5, 15.0, 22.0, 26.5]),
    ]
    print("Iniciando gravação dos 4 clipes Claraterra em 1920x1080 @ 30fps...", flush=True)
    for name, fn, dur, pts in clips:
        if not only or name in only:
            record_clip(name, fn, target_dur_s=dur, preview_times=pts)
    print("Todos os clipes Claraterra gravados com sucesso!", flush=True)


if __name__ == "__main__":
    main()
