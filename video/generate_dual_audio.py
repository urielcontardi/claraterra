"""Gera trilhas de áudio em pt-BR natural (edge-tts pt-BR-AntonioNeural), trilhas musicais
ambientais (BGM), mixes completos e timelines sincronizados para AMBOS os vídeos finais
obrigatórios do Edital InovaCAR (Cláusulas 6.2.3 e 6.2.4):

  1. Vídeo 1 — Pitch Executivo  -> video/audio_pitch/      (alvo: 152s..168s, < 172s)
  2. Vídeo 2 — Protótipo Técnico -> video/audio_prototipo/ (alvo: 150s..168s, < 172s)

Também copia os ativos para video/remotion-app/public/ e salva stems limpos de BGM em video/stems/.
"""

from __future__ import annotations

import asyncio
import json
import math
import re
import shutil
import subprocess
import wave
from pathlib import Path
from typing import Any

import edge_tts
import imageio_ffmpeg
import numpy as np

BASE = Path(__file__).resolve().parent
PUBLIC_DIR = BASE / "remotion-app" / "public"
STEMS_DIR = BASE / "stems"
STEMS_DIR.mkdir(parents=True, exist_ok=True)

VOICE = "pt-BR-AntonioNeural"
FPS = 30

# ==============================================================================
# ROTEIRO 1: PITCH EXECUTIVO DESDUPLICADO (Claraterra) — 6 CENAS (~150s)
# 100% editorial/vetorial SVG — ZERO repetição com o Vídeo 2 (Protótipo ao Vivo).
# Números 100% verificados em manifest_v2.json, demo_results.json e benchmark_results.json.
# ==============================================================================
PITCH_SCENES: list[dict[str, Any]] = [
    {
        "id": "P01_gancho_d20_d21",
        "chapter": "01 · Convergência D-20 / D-21",
        "title": "D-20 EUDR (30/06/2027) + D-21 CMN 5.303 (01/07/2027)",
        "pad_after_s": 0.40,
        "spoken_text": (
            "Vinte dias após o Demodêi de junho de dois mil e vinte e sete entra em vigor a E-U-D-R para pequenos exportadores. "
            "No dia seguinte, primeiro de julho, dispara a trava PRODES da C-M-N cinco mil trezentos e três — "
            "sobre oito vírgula quarenta e cinco milhões de imóveis nos vinte e sete estados, com seis vírgula vinte e sete milhões na fila. "
            "Para o Desafio Três, criamos o Claraterra."
        ),
        "caption_text": (
            "Demoday 10/06/2027 → D-20 EUDR PME (30/06/2027 · Reg. UE 2025/2650) + D-21 CMN 5.303/2026 (> 4–15 MF · 01/07/2027). "
            "8.453.552 imóveis no CAR (27 UFs · 6,27M na fila). Apresentamos o Claraterra."
        ),
    },
    {
        "id": "P02_slide_hoje",
        "chapter": "02 · Hoje · O Gargalo Real",
        "title": "consulta.car.gov.br (dsp-*) vs. Abismo do Tudo-ou-Nada",
        "pad_after_s": 0.40,
        "spoken_text": (
            "O portal oficial e o Dê Ésse Pê resolvem o mapa um a um e publicam pacotes estaduais no Seaweed armazenamento ésse três. "
            "Mas persiste o abismo do tudo ou nada: recortes filtrados, Trêices Êne Tê e carteiras esbarram em bloqueios contra robôs, "
            "download do estado inteiro, seis órgãos isolados — ou nuvens pagas que exigem upload de carteira e CPF, excluindo mais de mil e oitocentas cooperativas."
        ),
        "caption_text": (
            "Slide A — Hoje: consulta.car.gov.br (dsp-*) resolve WMS 1-a-1 e pacotes S3, mas cria o abismo do tudo-ou-nada: "
            "WAF/CAPTCHA, .gpkg monolítico, 6 órgãos isolados e nuvens que exigem upload de carteira/CPF (> 1.800 cooperativas excluídas)."
        ),
    },
    {
        "id": "P03_slide_arquitetura_claraterra",
        "chapter": "03 · Arquitetura 4 Camadas + Zero-Data-Egress",
        "title": "Read-Only no SeaweedFS S3 · HTTP 206 (3,31%) · 0 Bytes Carteira",
        "pad_after_s": 0.40,
        "spoken_text": (
            "O Claraterra acopla em quatro camadas, somente leitura, sobre o armazenamento ésse três oficial. "
            "Vinte e sete partições Geo Parquê um ponto um em três vírgula quatro gigabytes, validadas no Pi Quê Gis e Gê Dal, "
            "lendo só três vírgula trinta e um por cento via HTTP duzentos e seis — Serra do Navio caiu de seis vírgula setenta e seis megabytes para treze vírgula dois kilobytes — "
            "e respondendo quarenta consultas em trinta e seis vírgula cinquenta e oito milissegundos no Dâck Dê Bê. "
            "No modo Zero Data Egress, carteiras e M-T-E rodam na própria máquina: zero bytes e zero CPFs na rede."
        ),
        "caption_text": (
            "Slide B — 4 Camadas + Zero-Data-Egress (read-only no SeaweedFS S3): GeoParquet 1.1 (3,40 GiB · PyQGIS/GDAL) · "
            "HTTP 206 Range (3,31% lido · AP 6,76 MB → 13,2 KB) · DuckDB Pool (36,58 ms / 40 cons.) · "
            "CLI claraterra_local: 0 bytes de carteira e 0 CPFs na rede."
        ),
    },
    {
        "id": "P04_sete_camadas_e_bonus",
        "chapter": "04 · 27 UFs × 7 Camadas + Bônus Verde",
        "title": "Sidecar EPSG:6933 (266,41 MiB · < 37 ms) + OpenASV-SINAFLOR Neutra",
        "pad_after_s": 0.40,
        "spoken_text": (
            "Pré-cruzamos todos os oito vírgula quarenta e cinco milhões de imóveis nos vinte e sete estados contra sete camadas federais "
            "em duzentos e sessenta e seis megabytes, consultáveis em menos de trinta e sete milissegundos: "
            "IBAMA, FUNAI, ICMBio, Quilombolas, Florestas Tipo B, PRODES dos seis biomas e a Camada Sete Open A-S-V Sinaflór — "
            "identificando de forma neutra cento e vinte e sete vírgula cinco mil imóveis com autorização federal publicada, sem rótulos acusatórios. "
            "O motor YAML filtra ruídos de borda e alimenta o Agro Brasil Mais Sustentável do Serpro como triagem nível um."
        ),
        "caption_text": (
            "Slide C — 27/27 UFs × 7/7 Camadas Federais (EPSG:6933 · 266,41 MiB · < 37 ms): OpenASV-SINAFLOR neutra Do No Harm "
            "(127,5 mil com asv_federal_publicada) + Sliver (< 0,5 ha e < 1%) + Modo Bônus Verde ≤ 4 MF (Triagem Nível 1 → Serpro AB+S)."
        ),
    },
    {
        "id": "P05_dpg_global_colombia",
        "chapter": "05 · Prova Real UN DPGA (Colômbia)",
        "title": "9.260 UAFs × 1.941 RUNAP × 989 Resguardos · 0 Linhas Alteradas",
        "pad_after_s": 0.40,
        "spoken_text": (
            "E provamos o Claraterra como Bem Público Digital global nos nove indicadores da Dê Pê Gê A. "
            "Sem alterar uma única linha de código, carregamos cinquenta e dois vírgula cinquenta e quatro megabytes da Colômbia: "
            "nove mil duzentas e sessenta parcelas cruzadas contra mil novecentos e quarenta e um parques RUNAP e novecentos e oitenta e nove resguardos "
            "em quatro vírgula quinze segundos — setenta e cinco vírgula sete milissegundos por parcela, salvando quinhentas e dezoito propriedades de erros de borda."
        ),
        "caption_text": (
            "Slide D — Prova Real UN DPGA (Colômbia · 9 indicadores · 0 linhas alteradas): 9.260 UAFs ANT × 1.941 RUNAP × 989 Resguardos "
            "(52,54 MiB · CC BY-SA 4.0) em 4,15 s (75,7 ms/parcela) · 518 slivers salvos."
        ),
    },
    {
        "id": "P06_negocio_tco_cta",
        "chapter": "06 · TCO, Modelo Red Hat & Protótipo",
        "title": "GPL-3.0-or-later · R$ 49,5 mil · 57 Testes · proposal.contardi.dev",
        "pad_after_s": 0.50,
        "spoken_text": (
            "Código aberto Gê Pê Éle três, aderente à Cláusula doze e ao modelo Dê Pê Gê, com cinquenta e sete testes automatizados "
            "e TCO piloto de quarenta e nove mil e quinhentos reais. "
            "No modelo Red Hat, o núcleo é gratuito; monetizamos Dossiê PIX de cento e quarenta e nove a cento e noventa e nove reais "
            "e serviço gerenciado para cooperativas — equilíbrio em catorze clientes e margem de cinquenta e cinco a sessenta e cinco por cento. "
            "Teste em proposal ponto contardi ponto dev — e no vídeo do Protótipo, veja o Claraterra rodando ao vivo na tela."
        ),
        "caption_text": (
            "GPL-3.0-or-later (Cláusula 12 & DPG) · 57 testes · TCO piloto R$ 49,5 mil · Modelo Red Hat: Dossiê PIX (R$ 149–199) + "
            "Managed Service Cooperativas (R$ 1,5k–6k/mês · breakeven 14 clientes · margem op. 55–65%). "
            "https://proposal.contardi.dev/ · github.com/urielcontardi/claraterra"
        ),
    },
]

# ==============================================================================
# ROTEIRO 2: PROTÓTIPO TÉCNICO AO VIVO (Claraterra) — 6 CENAS (~156s, ~93% tela real)
# ZERO repetição com o Vídeo 1 (Pitch Executivo SVG).
# ==============================================================================
PROTOTIPO_SCENES: list[dict[str, Any]] = [
    {
        "id": "D01_abertura",
        "chapter": "01 · Demonstração ao Vivo",
        "title": "Claraterra · Protótipo Técnico em Produção",
        "min_duration_s": 5.0,
        "pad_after_s": 0.25,
        "spoken_text": (
            "Esta é a demonstração ao vivo do Claraterra nos vinte e sete estados."
        ),
        "caption_text": (
            "Claraterra · Demonstração técnica ao vivo · 27 UFs (https://proposal.contardi.dev/)."
        ),
    },
    {
        "id": "D02_mapa_inspetor_7camadas",
        "chapter": "02 · Mapa & Inspetor 7 Camadas",
        "title": "27 UFs → Satélite z14 → Jaciara/MT (OpenASV) & Altamira/PA (>300 ha)",
        "pad_after_s": 0.40,
        "spoken_text": (
            "Começamos no mapa nacional com oito vírgula quarenta e cinco milhões de imóveis nos vinte e sete estados. "
            "No satélite em Jaciara, Mato Grosso, abrimos este imóvel com código sem CPF: "
            "o inspetor exibe em menos de trinta e sete milissegundos o semáforo de cinco normas e as sete camadas em EPSG seis nove três três — "
            "com cinquenta vírgula três hectares de PRODES conciliados de forma neutra a sessenta e cinco vírgula três hectares no Open A-S-V Sinaflór. "
            "Em contraste, este imóvel de setecentos e dezessete hectares em Altamira, Pará, mostra embargo do IBAMA, PRODES pós dois mil e vinte e o gatilho da C-M-N cinco mil duzentos e sessenta e sete."
        ),
        "caption_text": (
            "Mapa 27 UFs (8,45M · 3,40 GiB) → Satélite z14 → Inspetor 7 Camadas (< 37 ms · código sem CPF): "
            "Jaciara/MT (PRODES 50,27 ha + OpenASV-SINAFLOR 65,32 ha = asv_federal_publicada) vs. "
            "Altamira/PA (717,3 ha · Embargo IBAMA + PRODES pós-2020 + CMN 5.267 >300 ha)."
        ),
    },
    {
        "id": "D03_dossie_bonus_traces_cli",
        "chapter": "03 · Dossiê 1-Clique, Bônus Verde & CLI",
        "title": "Dossiê 4-Normas + Bônus Verde DF (5/5) + TRACES NT + Zero-Data-Egress",
        "pad_after_s": 0.40,
        "spoken_text": (
            "Na aba Dossiê e Pré-Triagem, geramos em um clique quatro dossiês reais com SHA duzentos e cinquenta e seis e zero CPF. "
            "Destaque para este imóvel familiar em Brasília, com catorze vírgula quatro hectares e dois vírgula oitenta e oito módulos fiscais: "
            "cinco normas verdes acendem o Modo Bônus Verde — triagem nível um para o Agro Brasil Mais Sustentável do Serpro, sem substituir análise de APP e Reserva Legal. "
            "Baixamos o GeoJSON Trêices Êne Tê, conferimos o C-L-I Zero Data Egress — zero bytes de carteira e zero CPFs na rede — e abrimos o Dossiê H-T-M-L e P-D-F completo."
        ),
        "caption_text": (
            "Aba Dossiê & Pré-Triagem (1-Clique · SHA-256 · 0 CPF): 4 casos reais com Modo Bônus Verde "
            "(Brasília/DF · 14,39 ha · 2,88 MF · 5/5 Verdes → Serpro AB+S), export GeoJSON TRACES NT, "
            "CLI claraterra_local Zero-Data-Egress (0 bytes carteira / 0 CPFs) e Dossiê HTML/PDF auditável."
        ),
    },
    {
        "id": "D04_dpg_colombia_yaml",
        "chapter": "04 · DPG Global (Colômbia) & YAML",
        "title": "Mapa Colômbia (Amazonas → Caquetá) + Rule-as-Code YAML + 9 Indicadores",
        "pad_after_s": 0.40,
        "spoken_text": (
            "Na aba Dê Pê Gê Global Colômbia, o mesmo motor Dâck Dê Bê — com zero linhas de código alteradas — "
            "cruza nove mil duzentas e sessenta parcelas contra mil novecentos e quarenta e um parques RUNAP e novecentos e oitenta e nove resguardos em quatro vírgula quinze segundos. "
            "Filtramos de Amazonas para Caquetá ao vivo no mapa, abrimos as regras declarativas YAML da C-M-N cinco mil cento e noventa e três, cinco mil trezentos e três e internacional com SHA duzentos e cinquenta e seis, "
            "e conferimos os nove indicadores da Dê Pê Gê A."
        ),
        "caption_text": (
            "Aba DPG Global (Colômbia · 0 linhas alteradas): mapa real ANT UAF × RUNAP × Resguardos (Amazonas → Caquetá via DuckDB Spatial), "
            "visualizador Rule-as-Code YAML (cmn_5193, cmn_5303, international_eudr_demo · SHA-256) e matriz dos 9 indicadores UN DPGA."
        ),
    },
    {
        "id": "D05_nlp_gargalos_benchmark",
        "chapter": "05 · NLP Offline, Gargalos & Benchmark",
        "title": "5.571 IBGE Offline + Fila 27 UFs (6,27M) + Benchmark ao Vivo MG (57 Testes)",
        "pad_after_s": 0.40,
        "spoken_text": (
            "Na busca offline nos cinco mil quinhentos e setenta e um municípios do IBGE, consultamos Alfenas com Ésse Quê Éle auditável e Geo Parquê validado no Pi Quê Gis. "
            "Em Gargalos do CAR, acompanhamos seis vírgula vinte e sete milhões de imóveis na fila nas vinte e sete UFs. "
            "E em Velocidade e Guia, medimos Minas Gerais ao vivo no navegador junto aos benchmarks de trinta e seis vírgula seis milissegundos e cinquenta e sete testes automatizados."
        ),
        "caption_text": (
            "NLP offline (5.571 IBGE · 0 LLM + SQL auditável) + GeoParquet 1.1 (PyQGIS/GDAL) + /ogc · "
            "Gargalos 27 UFs (6,27M fila) · Benchmark ao vivo MG + 40 consultas em 36,58 ms + SeaweedFS 3,31% + 57 testes automatizados."
        ),
    },
    {
        "id": "D06_encerramento",
        "chapter": "06 · Código Aberto GPL-3.0-or-later",
        "title": "Claraterra · Ao Vivo em proposal.contardi.dev",
        "min_duration_s": 5.0,
        "pad_after_s": 0.35,
        "spoken_text": (
            "Claraterra: código aberto Gê Pê Éle três, ao vivo em proposal ponto contardi ponto dev."
        ),
        "caption_text": (
            "Claraterra · GPL-3.0-or-later · UN DPGA · https://proposal.contardi.dev/ · github.com/urielcontardi/claraterra"
        ),
    },
]


def _get_duration_sec(path: Path) -> float:
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    proc = subprocess.run([ffmpeg, "-i", str(path)], capture_output=True, text=True)
    for line in proc.stderr.splitlines():
        if "Duration:" in line:
            part = line.split("Duration:")[1].split(",")[0].strip()
            h, m, s = part.split(":")
            return int(h) * 3600 + int(m) * 60 + float(s)
    raise RuntimeError(f"Could not read duration for {path}")


def _split_sentences(text: str) -> list[str]:
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", text.strip()) if s.strip()]


def _split_long_caption(text: str, max_chars: int = 88) -> list[str]:
    if len(text) <= max_chars:
        return [text]
    raw_parts = re.split(r"(?<=[;:])\s+|(?<=—)\s+|(?<=·)\s+|(?<=,)\s+", text.strip())
    chunks: list[str] = []
    buf = ""
    for part in raw_parts:
        if buf and len(buf) + len(part) + 1 > max_chars:
            chunks.append(buf)
            buf = part
        else:
            buf = f"{buf} {part}".strip() if buf else part
    if buf:
        chunks.append(buf)
    return chunks


def _make_clean_captions(
    caption_text: str,
    duration_s: float,
    spoken_text: str | None = None,
    max_chars: int = 88,
) -> list[dict[str, Any]]:
    cap_sents = _split_sentences(caption_text)
    spk_sents = _split_sentences(spoken_text) if spoken_text else cap_sents
    if len(cap_sents) == len(spk_sents) and len(cap_sents) > 0:
        weights = [max(1, len(s)) for s in spk_sents]
    else:
        weights = [max(1, len(s)) for s in cap_sents]

    total_w = sum(weights)
    cur = 0.0
    caps: list[dict[str, Any]] = []
    for cap_s, w in zip(cap_sents, weights):
        sent_dur = duration_s * (w / max(1, total_w))
        sub_chunks = _split_long_caption(cap_s, max_chars=max_chars)
        sub_total = sum(len(c) for c in sub_chunks)
        for c in sub_chunks:
            seg = sent_dur * (len(c) / max(1, sub_total))
            caps.append({"start": round(cur, 3), "end": round(cur + seg, 3), "text": c})
            cur += seg
    return caps


def generate_ambient_bgm(total_seconds: float, out_wav: Path, seed_shift: int = 0) -> None:
    sr = 44100
    n = int((total_seconds + 2.0) * sr)
    t = np.linspace(0, total_seconds + 2.0, n, endpoint=False)
    chords = [
        [130.81, 196.00, 246.94, 293.66, 329.63],  # Cmaj9
        [110.00, 164.81, 220.00, 246.94, 329.63],  # Am9
        [87.31, 174.61, 220.00, 261.63, 329.63],   # Fmaj7
        [98.00, 196.00, 246.94, 293.66, 329.63],   # G6
    ]
    if seed_shift:
        chords = chords[seed_shift:] + chords[:seed_shift]

    left = np.zeros(n, dtype=np.float64)
    right = np.zeros(n, dtype=np.float64)
    bar_sec = 4.0
    for bar_idx in range(int(math.ceil((total_seconds + 2.0) / bar_sec))):
        chord = chords[bar_idx % len(chords)]
        i0 = int(bar_idx * bar_sec * sr)
        i1 = min(n, int((bar_idx + 1) * bar_sec * sr))
        if i0 >= n:
            break
        lt = t[i0:i1] - (bar_idx * bar_sec)
        env = np.sin(np.pi * np.clip(lt / bar_sec, 0, 1)) ** 0.45
        pulse = 0.88 + 0.12 * np.sin(2 * np.pi * 1.0 * lt)
        sig_l = np.zeros_like(lt)
        sig_r = np.zeros_like(lt)
        for idx, freq in enumerate(chord):
            detune = 1.0 + (0.0018 if idx % 2 == 0 else -0.0018)
            amp = 0.125 if idx == 0 else 0.072
            sig_l += amp * np.sin(2 * np.pi * freq * lt)
            sig_r += amp * np.sin(2 * np.pi * (freq * detune) * lt + 0.4)
        left[i0:i1] += sig_l * env * pulse
        right[i0:i1] += sig_r * env * pulse

    fade_in = np.minimum(1.0, t / 1.5)
    fade_out = np.minimum(1.0, np.maximum(0.0, (total_seconds + 1.5 - t) / 2.5))
    master_env = fade_in * fade_out
    gain = 0.095
    stereo = np.stack([left * master_env * gain, right * master_env * gain], axis=1)
    pcm = np.clip(stereo * 32767.0, -32767, 32767).astype(np.int16)
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())


def build_full_wavs(out_dir: Path, timeline: dict[str, Any], bgm_path: Path) -> None:
    """Constrói narration_full.wav e mix_full.wav com sincronia exata ao timeline."""
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    narration_wav = out_dir / "narration_full.wav"
    mix_wav = out_dir / "mix_full.wav"
    total_s = timeline["total_seconds"]

    # Cria trilha de narração concatenada com delays exatos
    inputs: list[str] = []
    filter_parts: list[str] = []
    labels: list[str] = []
    for idx, sc in enumerate(timeline["scenes"]):
        mp3_path = out_dir / f"{sc['id']}.mp3"
        inputs.extend(["-i", str(mp3_path)])
        delay_ms = int(round(sc["start_s"] * 1000))
        filter_parts.append(
            f"[{idx}:a]aformat=sample_rates=44100:channel_layouts=stereo,adelay={delay_ms}|{delay_ms}[s{idx}]"
        )
        labels.append(f"[s{idx}]")

    amix = f"{''.join(labels)}amix=inputs={len(labels)}:duration=longest:dropout_transition=0:normalize=0,apad,atrim=0:{total_s:.3f}[narr]"
    filter_complex = ";".join(filter_parts + [amix])

    subprocess.run(
        [
            ffmpeg,
            "-y",
            *inputs,
            "-filter_complex",
            filter_complex,
            "-map",
            "[narr]",
            "-c:a",
            "pcm_s16le",
            "-ar",
            "44100",
            "-ac",
            "2",
            str(narration_wav),
        ],
        check=True,
        capture_output=True,
        text=True,
    )

    # Mix completo (narração 1.0 + BGM 0.50)
    subprocess.run(
        [
            ffmpeg,
            "-y",
            "-i",
            str(narration_wav),
            "-i",
            str(bgm_path),
            "-filter_complex",
            f"[0:a]volume=1.0[v0];[1:a]volume=0.50,atrim=0:{total_s:.3f}[v1];[v0][v1]amix=inputs=2:duration=first:normalize=0[mix]",
            "-map",
            "[mix]",
            "-c:a",
            "pcm_s16le",
            "-ar",
            "44100",
            "-ac",
            "2",
            str(mix_wav),
        ],
        check=True,
        capture_output=True,
        text=True,
    )


async def build_track(
    track_name: str,
    scenes: list[dict[str, Any]],
    rate: str,
    seed_shift: int = 0,
) -> dict[str, Any]:
    out_dir = BASE / f"audio_{track_name}"
    pub_audio_dir = PUBLIC_DIR / f"audio_{track_name}"
    out_dir.mkdir(parents=True, exist_ok=True)
    pub_audio_dir.mkdir(parents=True, exist_ok=True)

    results = []
    cursor_s = 0.30
    print(f"\n=== Gerando trilha: {track_name} (rate={rate}) ===", flush=True)
    for s in scenes:
        out_mp3 = out_dir / f"{s['id']}.mp3"
        last_err: Exception | None = None
        for attempt in range(1, 5):
            try:
                comm = edge_tts.Communicate(s["spoken_text"], voice=VOICE, rate=rate)
                await comm.save(str(out_mp3))
                last_err = None
                break
            except Exception as exc:
                last_err = exc
                print(f"  [retry {attempt}/4] {s['id']} falhou ({type(exc).__name__}), aguardando {attempt * 2}s...", flush=True)
                await asyncio.sleep(attempt * 2)
        if last_err is not None:
            raise last_err
        shutil.copy2(out_mp3, pub_audio_dir / out_mp3.name)
        speech_dur = _get_duration_sec(out_mp3)
        pad_after = float(s.get("pad_after_s", 0.45))
        min_dur = float(s.get("min_duration_s", 0.0))
        total_scene_s = max(min_dur, speech_dur + pad_after)

        captions = _make_clean_captions(s["caption_text"], speech_dur, spoken_text=s["spoken_text"])
        item = {
            "id": s["id"],
            "chapter": s["chapter"],
            "title": s["title"],
            "spoken_text": s["spoken_text"],
            "caption_text": s["caption_text"],
            "audio_file": f"audio_{track_name}/{s['id']}.mp3",
            "duration_s": round(speech_dur, 3),
            "scene_total_s": round(total_scene_s, 3),
            "pad_after_s": round(total_scene_s - speech_dur, 3),
            "start_s": round(cursor_s, 3),
            "start_frame": int(round(cursor_s * FPS)),
            "duration_frames": int(round(total_scene_s * FPS)),
            "captions": captions,
        }
        cursor_s += total_scene_s
        results.append(item)
        print(
            f"  {s['id']:22s} | fala={speech_dur:5.2f}s | cena={total_scene_s:5.2f}s | {len(captions)} legendas",
            flush=True,
        )

    total_s = round(cursor_s + 0.40, 2)
    total_frames = int(round(total_s * FPS))
    print(f"-> TOTAL {track_name}: {total_s:.2f}s ({total_s/60:.2f} min) = {total_frames} frames @ {FPS}fps", flush=True)

    bgm_path = out_dir / "bgm.wav"
    generate_ambient_bgm(total_s, bgm_path, seed_shift=seed_shift)
    shutil.copy2(bgm_path, pub_audio_dir / "bgm.wav")
    shutil.copy2(bgm_path, STEMS_DIR / f"claraterra_{track_name}_bgm.wav")

    timeline = {
        "track": track_name,
        "fps": FPS,
        "width": 1920,
        "height": 1080,
        "total_seconds": total_s,
        "total_frames": total_frames,
        "bgm_file": f"audio_{track_name}/bgm.wav",
        "scenes": results,
    }
    (out_dir / "timeline.json").write_text(
        json.dumps(timeline, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    (PUBLIC_DIR / f"timeline_{track_name}.json").write_text(
        json.dumps(timeline, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    build_full_wavs(out_dir, timeline, bgm_path)
    shutil.copy2(out_dir / "narration_full.wav", STEMS_DIR / f"claraterra_{track_name}_voice_only.wav")
    return timeline


import argparse


async def main() -> None:
    parser = argparse.ArgumentParser(description="Gera áudios e timelines dos vídeos Claraterra")
    parser.add_argument(
        "--only",
        choices=["pitch", "prototipo", "both"],
        default="both",
        help="Qual trilha gerar (use 'pitch' para não tocar no Protótipo).",
    )
    parser.add_argument(
        "--pitch-rate",
        default="+18%",
        help="Taxa de fala edge-tts para o Pitch (ex.: +18%).",
    )
    parser.add_argument(
        "--proto-rate",
        default="+15%",
        help="Taxa de fala edge-tts para o Protótipo (ex.: +15%).",
    )
    args = parser.parse_args()

    tracks: list[tuple[str, dict[str, Any]]] = []
    if args.only in ("pitch", "both"):
        t_pitch = await build_track("pitch", PITCH_SCENES, rate=args.pitch_rate, seed_shift=0)
        tracks.append(("pitch", t_pitch))
    if args.only in ("prototipo", "both"):
        t_proto = await build_track("prototipo", PROTOTIPO_SCENES, rate=args.proto_rate, seed_shift=1)
        tracks.append(("prototipo", t_proto))

    for name, tl in tracks:
        dur = tl["total_seconds"]
        if dur < 130.0 or dur > 168.0:
            print(f"AVISO [{name}]: duração {dur:.2f}s fora da faixa ideal 130s..168s — ajuste rate!", flush=True)
        else:
            print(f"✓ [{name}] dentro da janela perfeita: {dur:.2f}s (folga de {180.0 - dur:.1f}s abaixo de 3:00)", flush=True)


if __name__ == "__main__":
    asyncio.run(main())
