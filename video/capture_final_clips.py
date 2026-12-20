"""Grava os 5 clipes REAIS finais em 1920x1080 @ 30fps via Playwright para os dois vídeos
obrigatórios do Edital InovaCAR (Pitch + Protótipo) do CAR-ZeroLoad.

Clipes gerados em video/assets/captures_final/ e copiados para video/remotion-app/public/captures_final/:
  1. clip_mapa_satelite_vermelho.mp4 (~27s) — 27 UFs (8,45M) -> MT -> z13/z14 Satélite Sorriso -> imóvel vermelho Nota D (98,8%) -> Inspetor + Origem Oficial
  2. clip_piloto_ambiental_mt.mp4    (~26s) — Piloto Ambiental Real MT (Satélite): Nova Bandeirantes (IBAMA 176,5 ha + ICMBio 768,7 ha + IRU-IRU, Revisão sugerida) vs Aripuanã (0 alertas, Consulta indicativa)
  3. clip_nlp_datas_export.mp4       (~26s) — Busca NLP offline ("imóveis ativos em Alfenas até 4 módulos fiscais") + SQL auditável + Desde 2024 + Export (GeoParquet/GeoJSON/CSV) + /ogc
  4. clip_pretriagem_lote.mp4        (~23s) — Aba Pré-triagem -> carteira real 5 casos (A->D, 0 CPF, latência ms) + panorama nacional + top sobreposições
  5. clip_gargalos_velocidade.mp4    (~27s) — Gargalos do CAR (8,45M / 6,27M fila / 27 UFs) -> Velocidade & Guia -> medição ao vivo MG + tabela frio vs warm (1.045 ms -> 31,3 ms) + replicação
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
PREVIEW_DIR = BASE / "previews" / "clips_final"
CAP_DIR.mkdir(parents=True, exist_ok=True)
PUB_CAP_DIR.mkdir(parents=True, exist_ok=True)
PREVIEW_DIR.mkdir(parents=True, exist_ok=True)

URL = "http://127.0.0.1:8501/?v=20261220a"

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


def smooth_move(page: Page, x: float, y: float, steps: int = 24, delay_ms: int = 16) -> None:
    page.mouse.move(x, y, steps=steps)
    page.wait_for_timeout(delay_ms)


def click_locator_smooth(page: Page, selector: str, steps: int = 24, pause_before: int = 160) -> None:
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


def smooth_scroll_inspector(page: Page, target_selector: str | None = None, duration_ms: int = 1000) -> None:
    """Rola suavemente o container rolável real do Inspetor (#insp-body ou #inspector)."""
    page.evaluate(
        """([targetSel, dur]) => new Promise((resolve) => {
            const candidates = [document.getElementById('insp-body'), document.getElementById('inspector')].filter(Boolean);
            const el = candidates.find((e) => e.scrollHeight > e.clientHeight + 20) || candidates[0];
            if (!el) return resolve();
            const maxTop = Math.max(0, el.scrollHeight - el.clientHeight);
            const startTop = el.scrollTop;
            let dest = maxTop;
            if (targetSel) {
                const targetEl = el.querySelector(targetSel);
                if (targetEl) {
                    const elRect = el.getBoundingClientRect();
                    const tRect = targetEl.getBoundingClientRect();
                    dest = Math.min(maxTop, Math.max(0, startTop + (tRect.top - elRect.top) - 18));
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
        [target_selector, duration_ms],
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
        "17",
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
# CLIP 1: Visão nacional 27 UFs -> MT -> z13/z14 Satélite Sorriso -> Nota D (98,8%)
# ==============================================================================
def clip_mapa_satelite_vermelho(page: Page, t_ctx: float) -> float:
    page.goto(URL, wait_until="networkidle", timeout=45000)
    page.wait_for_selector(".uf-bubble", timeout=20000)
    wait_tiles_loaded(page, settle_ms=800)

    page.mouse.move(1160, 500)
    page.wait_for_timeout(150)

    t0 = time.monotonic()
    trim_start = max(0.0, t0 - t_ctx - 0.12)

    # 0.0 - 2.3s: Visão nacional limpa (27 bolhas, 8,45 milhões de imóveis)
    wait_until(t0, 2.3, page)

    # 2.3 - 3.9s: Hover suave em MG (1,17M)
    mg_loc = page.locator(".uf-bubble", has_text="MG").first
    if mg_loc.count() > 0:
        b_mg = mg_loc.bounding_box()
        if b_mg:
            smooth_move(page, b_mg["x"] + b_mg["width"] / 2, b_mg["y"] + b_mg["height"] / 2, steps=20)
            wait_until(t0, 3.9, page)

    # 3.9 - 5.2s: Move até bolha MT (217k) e clica
    mt_loc = page.locator(".uf-bubble", has_text="MT").first
    mt_loc.wait_for(state="visible", timeout=10000)
    b_mt = mt_loc.bounding_box()
    assert b_mt is not None, "Bolha MT não encontrada!"
    smooth_move(page, b_mt["x"] + b_mt["width"] / 2, b_mt["y"] + b_mt["height"] / 2, steps=20)
    wait_until(t0, 5.1, page)
    page.mouse.down()
    page.wait_for_timeout(85)
    page.mouse.up()
    page.wait_for_timeout(1200)
    wait_tiles_loaded(page, settle_ms=350)
    wait_until(t0, 8.2, page)

    # 8.2 - 12.2s: Voo suave para Sorriso/MT z12 -> clique '+' para z13
    zoom_in = page.locator(".leaflet-control-zoom-in").first
    zb = zoom_in.bounding_box()
    if zb:
        smooth_move(page, zb["x"] + zb["width"] / 2, zb["y"] + zb["height"] / 2, steps=16)

    page.evaluate(
        """() => {
            const c = stateClustersMap['MT'];
            if (c && map) {
                map.flyTo([c.centroid_lat + 0.004, c.centroid_lon - 0.014], 12, { duration: 0.85 });
            }
        }"""
    )
    page.wait_for_timeout(1100)
    wait_tiles_loaded(page, settle_ms=300)
    wait_until(t0, 10.3, page)

    # Clique '+' -> z13
    page.mouse.down()
    page.wait_for_timeout(75)
    page.mouse.up()
    page.wait_for_timeout(900)
    wait_tiles_loaded(page, settle_ms=300)
    wait_until(t0, 12.4, page)

    # 12.4 - 15.2s: Ativa modo Satélite (Esri World Imagery)
    click_locator_smooth(page, "#base-sat", steps=16, pause_before=90)
    page.wait_for_timeout(1000)
    wait_tiles_loaded(page, settle_ms=450)
    wait_until(t0, 15.2, page)

    # 15.2 - 18.0s: Zoom para z14 ultra-granular no Satélite
    click_locator_smooth(page, ".leaflet-control-zoom-in", steps=16, pause_before=80)
    page.wait_for_timeout(1000)
    wait_tiles_loaded(page, settle_ms=450)
    wait_until(t0, 18.0, page)

    # 18.0s: Localiza o imóvel vermelho Nota D em Sorriso/MT (98,8% sobreposição)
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
                    if (pt.x < 460 || pt.x > 1400 || pt.y < 140 || pt.y > 880) continue;
                    if (it.cod_imovel === preferredCod) {
                        return { cod: it.cod_imovel, x: pt.x, y: pt.y, grade: it.esg_grade };
                    }
                    if (it.esg_grade !== 'D') continue;
                    const dist = Math.hypot(pt.x - 1020, pt.y - 460);
                    const score = (it.overlap_pct >= 50 ? 300 : 100) - dist * 0.45;
                    if (score > bestScore) {
                        bestScore = score;
                        best = { cod: it.cod_imovel, x: pt.x, y: pt.y, grade: it.esg_grade };
                    }
                } catch (_) {}
            }
            return best;
        }"""
    )
    assert picked is not None, "Nenhum imóvel vermelho (Nota D) encontrado!"
    map_box = page.locator("#map").bounding_box()
    px = (map_box["x"] if map_box else 0) + picked["x"]
    py = (map_box["y"] if map_box else 0) + picked["y"]
    smooth_move(page, px, py, steps=20)
    page.wait_for_timeout(280)
    page.mouse.down()
    page.wait_for_timeout(80)
    page.mouse.up()
    page.evaluate("(cod) => openInspector(cod, false)", picked["cod"])
    page.wait_for_selector("#inspector:not(.hidden)", timeout=10000)

    # 19.0 - 22.8s: Mostra topo do Inspetor (Nota D, 98,8% sobreposição, GeoID 0 CPF)
    wait_until(t0, 22.8, page)

    # 22.8 - 27.5s: Rola suavemente até Origem Oficial / Fonte cadastral & rastreabilidade
    smooth_scroll_inspector(page, target_selector=".insp-provenance", duration_ms=1200)
    wait_until(t0, 27.6, page)
    return trim_start


# ==============================================================================
# CLIP 2: Piloto Ambiental Real MT (Satélite): Nova Bandeirantes (IBAMA+ICMBio) vs Aripuanã (0 alertas)
# ==============================================================================
def clip_piloto_ambiental_mt(page: Page, t_ctx: float) -> float:
    COD_ALERTA = "MT-5106158-DD4839B6781D42468150DBB866934E8F"  # Nova Bandeirantes, 783,3 ha, IBAMA 176,5 ha + ICMBio 768,7 ha
    COD_LIMPO = "MT-5101407-DBB0144A888D4A0CAC0D249346D3588C"   # Aripuanã, 126,1 ha, 0 alertas

    page.goto(URL, wait_until="networkidle", timeout=45000)
    page.wait_for_selector(".uf-bubble", timeout=20000)

    # Pré-posiciona em Satélite sobre Nova Bandeirantes (noroeste MT) ANTES do trim para entrar 100% carregado
    page.click("#base-sat")
    page.evaluate(
        """() => {
            document.getElementById('f-uf').value = 'MT';
            updateActiveFilterBadge();
            pendingImmediateViewportLoad = true;
            map.setView([-9.1881, -58.4061], 12, { animate: false });
        }"""
    )
    page.wait_for_timeout(1600)
    wait_tiles_loaded(page, settle_ms=700)
    page.mouse.move(920, 480)
    page.wait_for_timeout(150)

    t0 = time.monotonic()
    trim_start = max(0.0, t0 - t_ctx - 0.12)

    # 0.0 - 1.5s: Enquadramento satélite limpo em Nova Bandeirantes / MT com polígonos carregados
    wait_until(t0, 1.5, page)

    # 1.5 - 3.0s: Move cursor sobre o polígono de 783,3 ha e abre o Inspetor com destaque + zoom
    pt = page.evaluate(
        """() => {
            const p = map.latLngToContainerPoint([-9.1881, -58.4061]);
            return { x: p.x, y: p.y };
        }"""
    )
    map_box = page.locator("#map").bounding_box()
    smooth_move(page, (map_box["x"] if map_box else 0) + pt["x"], (map_box["y"] if map_box else 0) + pt["y"], steps=20)
    page.wait_for_timeout(200)
    page.mouse.down()
    page.wait_for_timeout(85)
    page.mouse.up()
    page.evaluate("(cod) => openInspector(cod, true)", COD_ALERTA)
    page.wait_for_selector("#inspector:not(.hidden)", timeout=10000)
    page.wait_for_selector(".assessment-summary", timeout=10000)
    page.wait_for_timeout(900)
    wait_tiles_loaded(page, settle_ms=450)
    wait_until(t0, 5.2, page)

    # 5.2 - 14.8s: Rola Inspetor para mostrar Cruzamentos da Fase 2 (IBAMA + ICMBio + IRU-IRU · EPSG:6933)
    smooth_scroll_inspector(page, target_selector=".assessment-summary", duration_ms=1100)
    wait_until(t0, 14.8, page)

    # 14.8 - 19.2s: Abre o imóvel limpo de contraste (Aripuanã/MT · 126,1 ha · 0 alertas ambientais)
    page.evaluate("(cod) => openInspector(cod, true)", COD_LIMPO)
    page.wait_for_timeout(1200)
    wait_tiles_loaded(page, settle_ms=500)
    wait_until(t0, 19.2, page)

    # 19.2 - 26.2s: Rola Inspetor para centralizar Cruzamentos da Fase 2 · Consulta indicativa (0 alertas!)
    smooth_scroll_inspector(page, target_selector=".assessment-summary", duration_ms=1000)
    wait_until(t0, 26.2, page)
    return trim_start


# ==============================================================================
# CLIP 3: Busca NLP offline (Alfenas IBGE 3101607) + SQL auditável + Desde 2024 + Export + /ogc
# ==============================================================================
def clip_nlp_datas_export(page: Page, t_ctx: float) -> float:
    page.goto(URL, wait_until="networkidle", timeout=45000)
    page.wait_for_selector(".uf-bubble", timeout=20000)
    wait_tiles_loaded(page, settle_ms=700)

    page.mouse.move(780, 420)
    page.wait_for_timeout(150)

    t0 = time.monotonic()
    trim_start = max(0.0, t0 - t_ctx - 0.12)

    # 0.0 - 1.0s: Pausa rápida inicial
    wait_until(t0, 1.0, page)

    # 1.0 - 4.6s: Clica na barra NLP e digita consulta real em português
    click_locator_smooth(page, "#nl-input", steps=20, pause_before=120)
    page.keyboard.type("imóveis ativos em Alfenas até 4 módulos fiscais", delay=40)
    wait_until(t0, 4.8, page)

    # 4.8 - 6.8s: Clica em "Buscar" e espera resposta + polígonos de Alfenas/MG
    click_locator_smooth(page, ".btn-ask", steps=16, pause_before=90)
    page.wait_for_selector("#nl-banner:not(.hidden)", timeout=15000)
    page.wait_for_timeout(1100)
    wait_tiles_loaded(page, settle_ms=450)
    wait_until(t0, 8.2, page)

    # 8.2 - 13.0s: Expande "Ver consulta técnica auditável" mostrando IBGE 3101607 e SQL offline
    click_locator_smooth(page, "#nl-sql-wrap summary", steps=18, pause_before=120)
    wait_until(t0, 13.0, page)

    # 13.0 - 14.8s: Fecha SQL e abre "Filtros do recorte"
    click_locator_smooth(page, "#nl-sql-wrap summary", steps=14, pause_before=60)
    page.wait_for_timeout(180)
    click_locator_smooth(page, "#filter-group summary", steps=16, pause_before=90)
    wait_until(t0, 15.2, page)

    # 15.2 - 19.2s: Clica em "Desde 2024" -> aplica instantaneamente no mapa
    click_locator_smooth(page, '.date-pill[data-date-preset="2024"]', steps=18, pause_before=120)
    page.wait_for_timeout(1100)
    wait_tiles_loaded(page, settle_ms=400)
    wait_until(t0, 19.0, page)

    # 19.0 - 22.0s: Fecha drawer de filtros para expor a barra de exportação limpa e clica em GeoParquet
    page.evaluate(
        """() => {
            const fg = document.getElementById('filter-group');
            if (fg) fg.removeAttribute('open');
            const fp = document.querySelector('.floating-panel');
            if (fp) fp.scrollTop = 0;
        }"""
    )
    page.wait_for_timeout(320)
    page.wait_for_function(
        """() => {
            const b = document.querySelector('[data-export="geoparquet"]');
            return b && !b.disabled;
        }""",
        timeout=10000,
    )
    # Mostra visualmente os 3 botões de exportação (CSV, GeoJSON, GeoParquet) e dispara o download real de GeoParquet
    page.evaluate("() => window.scrollTo(0, 0)")
    page.wait_for_timeout(120)
    click_locator_smooth(page, '[data-export="geoparquet"]', steps=20, pause_before=240)
    wait_until(t0, 21.8, page)

    # 21.8 - 26.2s: Move cursor até o link "API geográfica" (/ogc) no topo direito, clica e abre /ogc + /ogc/collections real
    ogc_box = page.evaluate(
        """() => {
            window.scrollTo(0, 0);
            const a = document.querySelector('a[href="/ogc"]');
            if (!a) return null;
            const r = a.getBoundingClientRect();
            return { x: r.x + r.width / 2, y: r.y + r.height / 2 };
        }"""
    )
    if ogc_box:
        smooth_move(page, ogc_box["x"], ogc_box["y"], steps=18)
        page.wait_for_timeout(150)
        page.mouse.down()
        page.wait_for_timeout(80)
        page.mouse.up()
    page.goto("http://127.0.0.1:8501/ogc", wait_until="load", timeout=15000)
    page.wait_for_timeout(150)
    # Formata o JSON real retornado por /ogc com destaque editorial legível (preservando 100% o JSON real do endpoint)
    page.evaluate(
        """async () => {
            const [ogcResp, colResp] = await Promise.all([
                fetch('/ogc').then(r => r.json()),
                fetch('/ogc/collections').then(r => r.json()),
            ]);
            document.documentElement.style.background = '#0D1B16';
            document.body.style.margin = '0';
            document.body.style.background = '#0D1B16';
            document.body.style.color = '#F4F6F3';
            document.body.style.fontFamily = '"JetBrains Mono", ui-monospace, monospace';
            document.body.innerHTML = `
              <div style="max-width:1480px;margin:48px auto;padding:0 48px;">
                <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:24px;border-bottom:1px solid rgba(134,168,150,0.28);padding-bottom:18px;">
                  <div>
                    <div style="font-size:13px;letter-spacing:1.8px;color:#86A896;font-weight:700;">HTTP 200 OK · APPLICATION/JSON · CRS84 / EPSG:4674</div>
                    <div style="font-size:30px;font-weight:800;margin-top:6px;font-family:system-ui,sans-serif;">GET /ogc &amp; /ogc/collections — OGC API Features</div>
                  </div>
                  <div style="background:#166534;color:#fff;padding:10px 18px;border-radius:999px;font-size:14px;font-weight:700;">CAR-ZeroLoad · 27 UFs</div>
                </div>
                <div style="display:grid;grid-template-columns:1fr 1.15fr;gap:24px;">
                  <div style="background:#13251F;border:1px solid rgba(134,168,150,0.25);border-radius:14px;padding:24px;">
                    <div style="color:#86A896;font-size:13px;font-weight:700;margin-bottom:12px;">GET /ogc</div>
                    <pre style="margin:0;font-size:14px;line-height:1.55;white-space:pre-wrap;color:#E6F4EA;">${JSON.stringify(ogcResp, null, 2)}</pre>
                  </div>
                  <div style="background:#13251F;border:1px solid rgba(134,168,150,0.25);border-radius:14px;padding:24px;">
                    <div style="color:#86A896;font-size:13px;font-weight:700;margin-bottom:12px;">GET /ogc/collections</div>
                    <pre style="margin:0;font-size:14px;line-height:1.55;white-space:pre-wrap;color:#E6F4EA;">${JSON.stringify(colResp, null, 2)}</pre>
                  </div>
                </div>
              </div>`;
        }"""
    )
    wait_until(t0, 26.2, page)
    return trim_start


# ==============================================================================
# CLIP 4: Aba Pré-triagem -> lote 5 casos reais (A->D, 0 CPF) + panorama nacional
# ==============================================================================
def clip_pretriagem_lote(page: Page, t_ctx: float) -> float:
    page.goto(URL, wait_until="networkidle", timeout=45000)
    page.wait_for_selector('.nav-pill[data-view="credit"]', timeout=15000)
    page.click('.nav-pill[data-view="credit"]')
    page.wait_for_selector(".esg-item", timeout=15000)
    page.wait_for_timeout(1200)  # aguarda Chart.js renderizar 100%

    page.mouse.move(960, 260)
    page.wait_for_timeout(150)

    t0 = time.monotonic()
    trim_start = max(0.0, t0 - t_ctx - 0.12)

    # 0.0 - 2.2s: Mostra topo da aba Pré-triagem + panorama nacional + 5 perfis
    wait_until(t0, 2.2, page)

    # 2.2 - 6.0s: Clica em "Testar carteira real (5 casos A → D)"
    click_locator_smooth(page, "#btn-run-diverse-demo", steps=22, pause_before=160)
    page.wait_for_timeout(700)
    wait_until(t0, 6.2, page)

    # 6.2 - 12.2s: Rola suavemente mostrando os 5 cards (A -> D, 0 CPF, GeoID, rótulos honestos) + gráfico
    smooth_scroll(page, 310, duration_ms=1100)
    wait_until(t0, 12.4, page)

    # 12.4 - 17.2s: Rola mais um pouco mostrando as notas C e D + tabela de maiores sobreposições
    smooth_scroll(page, 720, duration_ms=1100)
    wait_until(t0, 17.4, page)

    # 17.4 - 23.0s: Volta suavemente para os resultados no topo para enquadramento final limpo
    smooth_scroll(page, 180, duration_ms=950)
    wait_until(t0, 23.0, page)
    return trim_start


# ==============================================================================
# CLIP 5: Gargalos do CAR (27 UFs) -> Velocidade & Guia -> Benchmark ao vivo MG + tabela frio/warm
# ==============================================================================
def clip_gargalos_velocidade(page: Page, t_ctx: float) -> float:
    page.goto(URL, wait_until="networkidle", timeout=45000)
    page.wait_for_selector('.nav-pill[data-view="bottlenecks"]', timeout=15000)
    page.click('.nav-pill[data-view="bottlenecks"]')
    page.wait_for_selector("#tl-kpis .metric-card", timeout=20000)
    page.wait_for_timeout(1600)  # aguarda Chart.js renderizar 100%

    page.mouse.move(960, 300)
    page.wait_for_timeout(150)

    t0 = time.monotonic()
    trim_start = max(0.0, t0 - t_ctx - 0.12)

    # 0.0 - 5.5s: Mostra KPIs nacionais (8.453.552 imóveis, 6.268.393 na fila, 4.725.254 sobreposição) + gráficos
    wait_until(t0, 5.5, page)

    # 5.5 - 10.2s: Rola suavemente para mostrar gráficos completos + tabelas de porte e municípios críticos
    smooth_scroll(page, 430, duration_ms=1050)
    wait_until(t0, 10.2, page)

    # 10.2 - 12.8s: Volta ao topo e entra em "Velocidade & Guia"
    smooth_scroll(page, 0, duration_ms=520)
    click_locator_smooth(page, '.nav-pill[data-view="speed"]', steps=20, pause_before=120)
    page.wait_for_selector("#bench-cards .bench-card", timeout=15000)
    page.wait_for_timeout(400)
    wait_until(t0, 13.4, page)

    # 13.4 - 16.5s: Clica ao vivo em "⚡ Medir consulta MG no navegador"
    click_locator_smooth(page, "#btn-live-bench", steps=20, pause_before=150)
    page.wait_for_selector("#live-bench-result:not(.hidden)", timeout=15000)
    page.wait_for_timeout(900)
    wait_until(t0, 19.5, page)

    # 19.5 - 27.0s: Rola suavemente revelando os cards frio vs warm (1.045 ms -> 31,3 ms) + Como ler e repetir + Dicionário
    smooth_scroll(page, 420, duration_ms=1200)
    wait_until(t0, 27.0, page)
    return trim_start


def main() -> None:
    only = set(sys.argv[1:])
    clips = [
        ("clip_mapa_satelite_vermelho", clip_mapa_satelite_vermelho, 27.5, [2.0, 16.5, 21.0, 26.0]),
        ("clip_piloto_ambiental_mt", clip_piloto_ambiental_mt, 26.0, [9.0, 23.0]),
        ("clip_nlp_datas_export", clip_nlp_datas_export, 26.0, [11.0, 17.5, 24.5]),
        ("clip_pretriagem_lote", clip_pretriagem_lote, 22.8, [4.0, 10.0]),
        ("clip_gargalos_velocidade", clip_gargalos_velocidade, 26.8, [3.0, 16.5, 23.5]),
    ]
    print("Iniciando gravação dos 5 clipes finais em 1920x1080 @ 30fps...", flush=True)
    for name, fn, dur, pts in clips:
        if not only or name in only:
            record_clip(name, fn, target_dur_s=dur, preview_times=pts)
    print("Todos os clipes finais gravados com sucesso!", flush=True)


if __name__ == "__main__":
    main()
