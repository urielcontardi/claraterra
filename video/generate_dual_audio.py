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
# ROTEIRO 1: PITCH EXECUTIVO (CAR-ZeroLoad) — 7 CENAS (~158s)
# ==============================================================================
PITCH_SCENES: list[dict[str, Any]] = [
    {
        "id": "P01_abertura",
        "chapter": "01 · Escala Nacional",
        "title": "8,45 Milhões de Imóveis · 27 Estados · Desafio 3",
        "pad_after_s": 0.45,
        "spoken_text": (
            "O Cadastro Ambiental Rural reúne oito vírgula quarenta e cinco milhões de imóveis nos vinte e sete estados — "
            "oitocentos e quarenta milhões de hectares. "
            "Para o Desafio Três do Inova CAR, criamos o CAR Zero Load: consulta seletiva, aberta e em milissegundos."
        ),
        "caption_text": (
            "O CAR reúne 8,45 milhões de imóveis nas 27 UFs — 840,6 milhões de hectares. "
            "Para o Desafio 3 do InovaCAR, criamos o CAR-ZeroLoad: consulta seletiva, aberta e em milissegundos."
        ),
    },
    {
        "id": "P02_gargalo_real",
        "chapter": "02 · O Gargalo Real",
        "title": "O que o Portal Já Entrega vs. a Dor do Acesso Seletivo",
        "pad_after_s": 0.50,
        "spoken_text": (
            "O portal oficial e o projeto aberto Dê Ésse Pê já entregam mapa um a um e pacotes estaduais no armazenamento ésse três. "
            "A dor real está no meio: acesso programático sem proteção contra robôs, "
            "recortes por município, data e área, e consultas em lote sem CPF ainda obrigam baixar pacotes estaduais inteiros."
        ),
        "caption_text": (
            "O portal oficial (consulta.car.gov.br / dsp-*) já entrega mapa WMS 1-a-1 e pacotes estaduais no SeaweedFS S3. "
            "A dor real está no meio: acesso programático sem WAF/CAPTCHA, recortes multi-atributo e lotes sem CPF ainda exigem baixar pacotes inteiros."
        ),
    },
    {
        "id": "P03_demo_relampago",
        "chapter": "03 · Sistema Real ao Vivo",
        "title": "27 UFs → Satélite em Sorriso (MT) + Piloto Ambiental Real",
        "pad_after_s": 0.50,
        "spoken_text": (
            "Veja no sistema real. Dos vinte e sete estados, entramos em Mato Grosso até o satélite sobre as divisas. "
            "Clicando no imóvel vermelho em Sorriso, o inspetor exibe na hora: nota D, noventa e oito vírgula oito por cento de sobreposição, código sem CPF e link oficial do SICAR. "
            "E no piloto ambiental de Mato Grosso, nove mil novecentos e quarenta e três imóveis cruzaram em projeção equivalente com IBAMA, FUNAI e ICMBio — "
            "mostrando embargo de cento e setenta e seis hectares e unidade de conservação, versus imóvel limpo sem alertas."
        ),
        "caption_text": (
            "Sistema real: 27 UFs → Satélite (z14) em Sorriso/MT. Imóvel vermelho (Nota D · 98,8% sobreposição): GeoID (0 CPF) + link oficial SICAR. "
            "Piloto Ambiental MT (9.943 imóveis · EPSG:6933): IBAMA (989), FUNAI (29), ICMBio (72) — Nova Bandeirantes (embargo 176,5 ha + UC 768,7 ha) vs Aripuanã (0 alertas)."
        ),
    },
    {
        "id": "P04_slide_hoje",
        "chapter": "04 · Hoje · O Gargalo",
        "title": "Muro entre Consulta 1-a-1 e Pacotes Monolíticos no S3",
        "pad_after_s": 0.45,
        "spoken_text": (
            "Hoje, quem precisa de dados oscila entre dois extremos: consulta visual um a um no portal, barrada contra automação, "
            "ou download de pacotes estaduais inteiros no ésse três, carregados na memória do servidor ou do Géo Sérver, "
            "transferindo milhões de registros excedentes para um simples recorte municipal."
        ),
        "caption_text": (
            "Hoje · O Gargalo: dois extremos — consulta WMS 1-a-1 com bloqueio WAF/CAPTCHA, ou download de pacotes estaduais monolíticos (.gpkg/.csv) "
            "carregados na RAM (byte[]) / GeoServer WFS para filtrar localmente milhões de registros excedentes."
        ),
    },
    {
        "id": "P05_slide_arquitetura",
        "chapter": "05 · Arquitetura em 4 Camadas",
        "title": "Read-Only sobre o SeaweedFS S3 Oficial · Leitura Parcial 206",
        "pad_after_s": 0.50,
        "spoken_text": (
            "O CAR Zero Load acopla em quatro camadas, somente leitura, sobre o Seaweed ésse três oficial. "
            "Primeiro: vinte e sete partições estaduais em três vírgula quatro gigabytes. "
            "Segundo: Geo Parquê um ponto um colunar em SIRGAS dois mil, validado no Pi Quê Gis e Gê Dal. "
            "Terceiro: leitura parcial por faixa de bytes com índice espacial, lendo só três vírgula trinta e um por cento no Seaweed real. "
            "E quarto: motor Dâck Dê Bê com cache em memória, padrão Ó Gê Cê e auditoria criptográfica. "
            "Em Serra do Navio, o mesmo arquivo caiu de seis vírgula setenta e seis megabytes para treze vírgula dois kilobytes."
        ),
        "caption_text": (
            "Arquitetura 4 Camadas (read-only no SeaweedFS S3): 1) 27 UFs em 3,40 GiB ZSTD; 2) GeoParquet 1.1 (EPSG:4674 · PyQGIS/GDAL); "
            "3) HTTP Range 206 + BBOX (SeaweedFS 4.58 real: só 3,31% lido); 4) DuckDB Pool + Cache LRU (31,3 ms em 40 consultas) + OGC (/ogc) + Piloto IBAMA/FUNAI/ICMBio. "
            "Serra do Navio/AP: mesmo CSV (41 imóveis), corpo ASGI 6,76 MB → 13,2 KB (-99,8%)."
        ),
    },
    {
        "id": "P06_valor_ecossistema",
        "chapter": "06 · Valor para Toda a Cadeia",
        "title": "Pré-triagem sem CPF · Gargalos 27 UFs · Busca Offline",
        "pad_after_s": 0.45,
        "spoken_text": (
            "Na prática, toda a cadeia ganha. Bancos e cooperativas fazem pré-triagem cadastral em lote sem expor CPF. "
            "Gestores públicos monitoram seis vírgula vinte e sete milhões de cadastros na fila nos vinte e sete estados, "
            "com quase oito anos de idade média. "
            "E pesquisadores consultam em português nos cinco mil quinhentos e setenta e um municípios do IBGE, "
            "com Ésse Quê Éle auditável cem por cento offline e exportação pronta para o Quê Gis."
        ),
        "caption_text": (
            "Pré-triagem em lote (0 CPF) · Gargalos do CAR (6,27M na fila · 7,89 anos · 27 UFs) · "
            "Busca em português 100% offline (5.571 municípios IBGE + SQL auditável, 0 LLM) · "
            "GeoParquet 1.1 validado em PyQGIS 4.4.1 / GDAL 3.13.3 (EPSG:4674) + OGC API Features."
        ),
    },
    {
        "id": "P07_escala_tco_cta",
        "chapter": "07 · Bem Público Digital",
        "title": "GPL-3.0 · Zero Lock-In · Ao Vivo em proposal.contardi.dev",
        "pad_after_s": 0.60,
        "spoken_text": (
            "Cem por cento código aberto Gê Pê Éle três, compatível com o Bem Público Digital do CAR, "
            "sem dependência de fornecedor, com custo total de referência de quarenta e nove mil e quinhentos reais no primeiro ano "
            "e quarenta consultas respondidas em trinta e um milissegundos no cache aquecido. "
            "Núcleo público gratuito e sustentabilidade via conectores corporativos. "
            "Teste ao vivo em proposal ponto contardi ponto dev. CAR Zero Load."
        ),
        "caption_text": (
            "100% GPL-3.0 (compatível CAR DPG) · Zero vendor lock-in · TCO Ano 1: R$ 49,5 mil (ref.) · "
            "30+ testes · 40 consultas em 31,3 ms (cache LRU) · Núcleo gratuito + conectores EUDR/CMN 5.081. "
            "Ao vivo: https://proposal.contardi.dev/ — CAR-ZeroLoad."
        ),
    },
]

# ==============================================================================
# ROTEIRO 2: PROTÓTIPO TÉCNICO AO VIVO (CAR-ZeroLoad) — 7 CENAS (~158s, ~93% tela real)
# ==============================================================================
PROTOTIPO_SCENES: list[dict[str, Any]] = [
    {
        "id": "D01_abertura",
        "chapter": "01 · Demonstração ao Vivo",
        "title": "CAR-ZeroLoad · Protótipo Técnico em Produção",
        "min_duration_s": 5.0,
        "pad_after_s": 0.40,
        "spoken_text": (
            "Esta é a demonstração técnica ao vivo do CAR Zero Load, rodando nos vinte e sete estados."
        ),
        "caption_text": (
            "CAR-ZeroLoad · Demonstração técnica ao vivo · 27 UFs (https://proposal.contardi.dev/)."
        ),
    },
    {
        "id": "D02_mapa_satelite",
        "chapter": "02 · Mapa & Satélite (z14)",
        "title": "27 Estados (8,45M) → Sorriso/MT → Imóvel Vermelho Nota D",
        "pad_after_s": 0.45,
        "spoken_text": (
            "Começamos na visão nacional: oito vírgula quarenta e cinco milhões de imóveis nos vinte e sete estados "
            "em três vírgula quatro gigabytes particionados. "
            "Clicamos em Mato Grosso, aproximamos os polígonos e ativamos o modo satélite no zoom catorze sobre Sorriso, "
            "encaixando cada divisa sobre lavouras e matas. "
            "Ao clicar nesse imóvel vermelho, o inspetor lateral exibe na hora: nota D, noventa e oito vírgula oito por cento de sobreposição, "
            "código anônimo sem campo de CPF e a rastreabilidade com link oficial do SICAR."
        ),
        "caption_text": (
            "Visão nacional: 8,45M imóveis (27 UFs · 3,40 GiB ZSTD). Zoom em Mato Grosso + Satélite (z14) em Sorriso: "
            "clique no imóvel vermelho (Nota D · 277,8 ha · 98,8% sobreposição) → Inspetor com GeoID (0 CPF) e Origem Oficial SICAR."
        ),
    },
    {
        "id": "D03_piloto_mt",
        "chapter": "03 · Piloto Ambiental MT",
        "title": "Cruzamento Real EPSG:6933 · IBAMA + ICMBio vs Imóvel Limpo",
        "pad_after_s": 0.45,
        "spoken_text": (
            "Agora entramos no nosso piloto ambiental real no noroeste de Mato Grosso: nove mil novecentos e quarenta e três imóveis "
            "cruzados em projeção equivalente EPSG seis nove três três contra bases oficiais do IBAMA, FUNAI e ICMBio, com manifesto criptográfico. "
            "Neste imóvel de setecentos e oitenta e três hectares em Nova Bandeirantes, o inspetor aponta interseção real "
            "com embargo do IBAMA em vinte e dois vírgula cinco por cento e unidade de conservação do ICMBio em noventa e oito por cento — "
            "emitindo revisão sugerida. Em contraste, o imóvel de cento e vinte e seis hectares em Aripuanã aparece sem nenhuma interseção ambiental."
        ),
        "caption_text": (
            "Piloto Ambiental Real MT (9.943 imóveis · EPSG:6933 · SHA-256): Nova Bandeirantes (783,3 ha) mostra IBAMA Embargo (176,5 ha · 22,5%) "
            "+ ICMBio UC (768,7 ha · 98,1%) + IRU×IRU → Revisão sugerida. Contraste: Aripuanã (126,1 ha) → 0 alertas ambientais (Consulta indicativa)."
        ),
    },
    {
        "id": "D04_nlp_datas_sql",
        "chapter": "04 · Busca NLP & SQL Offline",
        "title": "5.571 Municípios IBGE Offline + SQL Auditável + Desde 2024",
        "pad_after_s": 0.45,
        "spoken_text": (
            "Na barra em português natural, digitamos: imóveis ativos em Alfenas até quatro módulos fiscais. "
            "O interpretador determinístico, cem por cento offline sobre os cinco mil quinhentos e setenta e um municípios do IBGE, "
            "resolve o código oficial sem nenhum modelo pago de inteligência artificial e abre o Ésse Quê Éle para auditoria completa. "
            "Em seguida, nos filtros do recorte, um clique em Desde dois mil e vinte e quatro refina o mapa instantaneamente antes de baixar."
        ),
        "caption_text": (
            "Busca em português 100% offline (5.571 municípios IBGE · 0 LLM pago): resolve Alfenas (IBGE 3101607) e exibe SQL auditável. "
            "Nos Filtros do recorte, o atalho \"Desde 2024\" refina os polígonos no mapa instantaneamente antes do download."
        ),
    },
    {
        "id": "D05_export_ogc_lote",
        "chapter": "05 · Exportação, OGC & Lote",
        "title": "GeoParquet 1.1 (PyQGIS) + /ogc + Pré-triagem em Lote (0 CPF)",
        "pad_after_s": 0.45,
        "spoken_text": (
            "Com o recorte pronto, exportamos em CSV, GeoJSON ou Geo Parquê um ponto um — já validado no Pi Quê Gis quatro ponto quatro "
            "e Gê Dal três ponto treze em SIRGAS dois mil — e servimos a coleção aberta no padrão Ó Gê Cê na rota barra ogc. "
            "Na aba Pré-triagem, bancos e cooperativas testam carteiras em lote com um clique: cinco imóveis reais da nota A à nota D, "
            "respondidos em milissegundos, com zero campos de CPF na resposta e panorama nacional dos vinte e sete estados."
        ),
        "caption_text": (
            "Exportação seletiva em GeoParquet 1.1 (validado PyQGIS 4.4.1 / GDAL 3.13.3 · EPSG:4674) + OGC API Features (/ogc). "
            "Aba Pré-triagem: lote real de 5 imóveis (A → D) em milissegundos com 0 CPF na resposta e panorama das 27 UFs."
        ),
    },
    {
        "id": "D06_gargalos_bench",
        "chapter": "06 · Gargalos & Benchmark Real",
        "title": "Fila Nacional (6,27M) + Medição ao Vivo MG + Frio vs Warm",
        "pad_after_s": 0.45,
        "spoken_text": (
            "Na aba Gargalos do CAR, gestores públicos acompanham os vinte e sete estados: oito vírgula quarenta e cinco milhões de imóveis, "
            "seis vírgula vinte e sete milhões aguardando análise, evolução anual, funil estadual e municípios críticos. "
            "Por fim, em Velocidade e Guia, disparamos ao vivo uma consulta real em Minas Gerais direto no navegador "
            "e conferimos o benchmark reproduzível: quarenta consultas caindo de mil e quarenta e cinco para trinta e um vírgula três milissegundos no cache aquecido, "
            "com leitura parcial de três vírgula trinta e um por cento no Seaweed ésse três."
        ),
        "caption_text": (
            "Gargalos do CAR (27 UFs): 8,45M imóveis · 6,27M na fila (7,89 anos) · funil e municípios críticos. "
            "Velocidade & Guia: medição ao vivo MG no navegador + benchmark reproduzível (40 consultas: 1.045,5 ms frio → 31,3 ms warm) + SeaweedFS 3,31% lido."
        ),
    },
    {
        "id": "D07_encerramento",
        "chapter": "07 · Código Aberto GPL-3.0",
        "title": "CAR-ZeroLoad · Ao Vivo em proposal.contardi.dev",
        "min_duration_s": 5.0,
        "pad_after_s": 0.50,
        "spoken_text": (
            "CAR Zero Load: código aberto Gê Pê Éle três, pronto para escalar em proposal ponto contardi ponto dev."
        ),
        "caption_text": (
            "CAR-ZeroLoad · GPL-3.0 · 27 UFs ao vivo em https://proposal.contardi.dev/ · InovaCAR · Desafio 3."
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
        comm = edge_tts.Communicate(s["spoken_text"], voice=VOICE, rate=rate)
        await comm.save(str(out_mp3))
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
    shutil.copy2(bgm_path, STEMS_DIR / f"{track_name}_bgm.wav")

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
    return timeline


async def main() -> None:
    t_pitch = await build_track("pitch", PITCH_SCENES, rate="+17%", seed_shift=0)
    t_proto = await build_track("prototipo", PROTOTIPO_SCENES, rate="+13%", seed_shift=1)

    for name, tl in [("pitch", t_pitch), ("prototipo", t_proto)]:
        dur = tl["total_seconds"]
        if dur < 145.0 or dur > 172.0:
            print(f"AVISO [{name}]: duração {dur:.2f}s fora da faixa ideal 145s..172s — ajuste rate!", flush=True)
        else:
            print(f"✓ [{name}] dentro da janela perfeita: {dur:.2f}s (folga de {180.0 - dur:.1f}s abaixo de 3:00)", flush=True)


if __name__ == "__main__":
    asyncio.run(main())
