"""Gera narração neural em pt-BR (edge-tts) cena a cena com timestamps precisos
para legendas sincronizadas + trilha sonora ambiente original suave (WAV estéreo).
"""

from __future__ import annotations

import asyncio
import json
import math
import subprocess
import wave
from pathlib import Path
from typing import Any

import edge_tts
import imageio_ffmpeg
import numpy as np

BASE = Path(__file__).resolve().parent
AUDIO_DIR = BASE / "assets" / "audio"
AUDIO_DIR.mkdir(parents=True, exist_ok=True)

VOICE = "pt-BR-AntonioNeural"
RATE = "+15%"
FPS = 30

SCENES: list[dict[str, str]] = [
    {
        "id": "01_dor",
        "chapter": "01 · O Problema Real",
        "title": "O Gargalo de Terabytes do SICAR",
        "text": (
            "O Cadastro Ambiental Rural reúne mais de oito milhões de imóveis e terabytes de dados. "
            "Mas hoje, para consultar um único imóvel ou um município, pesquisadores, fiscais e bancos de crédito verde "
            "precisam baixar bases estaduais inteiras. "
            "Mesmo na nova Data Sharing Platform do MGI, downloads espaciais ainda sobrecarregam o GeoServer, "
            "gerando lentidão, instabilidade e alto custo operacional."
        ),
    },
    {
        "id": "02_arquitetura",
        "chapter": "02 · Solução CAR-ZeroLoad",
        "title": "Cloud-Native Plug-and-Play no RER-DSP",
        "text": (
            "Criamos o CAR-ZeroLoad: um módulo cem por cento código aberto, na mesma licença GPL-3 do Rural Environmental Registry, "
            "que se pluga direto no SeaweedFS S3 já usado pelo RER-DSP. "
            "Trazemos o padrão global Cloud-Native Geospatial da Overture Maps: GeoParquet particionado por estado, "
            "ordenação espacial Morton e DuckDB Spatial. "
            "O GeoServer deixa de ser o gargalo, e cada consulta devolve apenas os kilobytes necessários em milissegundos."
        ),
    },
    {
        "id": "03_demo_mapa",
        "chapter": "03 · Demo Real: Mapa & OGC",
        "title": "38.649 Imóveis Reais em Dois Biomas",
        "text": (
            "Veja o protótipo rodando agora sobre trinta e oito mil seiscentos e quarenta e nove imóveis reais do SICAR "
            "no Distrito Federal e no Amapá — mais de oito milhões de hectares em Cerrado e Amazônia Legal. "
            "Você filtra antes de baixar por estado, município, área visível no mapa, status, módulos fiscais ou sobreposição, "
            "exporta em GeoJSON, CSV ou GeoParquet, e conecta direto no QGIS via OGC API Features, padrão da Kartverket da Noruega."
        ),
    },
    {
        "id": "04_demo_esg",
        "chapter": "04 · GeoID, ESG & LGPD",
        "title": "Crédito Verde sem Expor Dados Pessoais",
        "text": (
            "Para crédito verde e rastreabilidade EUDR, implementamos o Passaporte GeoID, inspirado na ONU FAO e Linux Foundation AgStack: "
            "bancos validam lotes inteiros de imóveis em milissegundos com zero exposição de CPF, cem por cento alinhado à LGPD. "
            "O motor ainda detecta sobreposições geométricas reais, calcula qualidade ISO 19157 compatível com o plugin do MGI "
            "e identifica automaticamente mais de nove mil pequenas propriedades com alta prontidão ESG."
        ),
    },
    {
        "id": "05_demo_intel",
        "chapter": "05 · Timeline & NL-to-SQL",
        "title": "Observabilidade MGI/SFB + Busca Natural",
        "text": (
            "Para gestores do MGI e SFB, o Dashboard de Linha do Tempo expõe gargalos reais da fila: "
            "oitenta e três por cento são agricultura familiar, com quase sete anos de idade média. "
            "E o assistente em linguagem natural traduz perguntas em português para SQL espacial auditável, "
            "rodando cem por cento offline e sem custo de API paga."
        ),
    },
    {
        "id": "06_benchmarks",
        "chapter": "06 · Benchmarks Reais",
        "title": "99,98% Menos Banda · 1.011x Mais Rápido",
        "text": (
            "Os benchmarks reais comprovam o salto: uma consulta que exigia trinta e nove megabytes em trinta e três segundos "
            "caiu para oito kilobytes em trinta e dois milissegundos — noventa e nove vírgula noventa e oito por cento menos banda "
            "e mais de mil vezes mais rápido. "
            "Um lote bancário de cinquenta imóveis responde em vinte milissegundos, e quarenta requisições simultâneas rodam em menos de trezentos milissegundos."
        ),
    },
    {
        "id": "07_escala",
        "chapter": "07 · Escala & CAR DPG",
        "title": "Pronto para o Brasil e o Mundo",
        "text": (
            "Sem licenças proprietárias, sem vendor lock-in e empacotado em Docker com testes automatizados, "
            "o CAR-ZeroLoad escala para os oito milhões de imóveis do Brasil e fortalece o CAR como Bem Público Digital global. "
            "Na aceleração do InovaCAR, queremos plugar este motor no dsp-core com o MGI, a FBDS e o mercado de crédito sustentável. "
            "CAR-ZeroLoad: acesso ágil, aberto e inteligente para o futuro do CAR."
        ),
    },
]


def _get_duration_sec(path: Path) -> float:
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    proc = subprocess.run(
        [ffmpeg, "-i", str(path)],
        capture_output=True,
        text=True,
    )
    # Parse "Duration: 00:00:24.12"
    for line in proc.stderr.splitlines():
        if "Duration:" in line:
            part = line.split("Duration:")[1].split(",")[0].strip()
            h, m, s = part.split(":")
            return int(h) * 3600 + int(m) * 60 + float(s)
    raise RuntimeError(f"Could not read duration for {path}")


def _split_caption_chunks(word_events: list[dict[str, Any]], max_chars: int = 72) -> list[dict[str, Any]]:
    """Agrupa word boundaries em legendas legíveis de 1-2 linhas curtas."""
    chunks: list[dict[str, Any]] = []
    buf: list[str] = []
    start_s = 0.0
    end_s = 0.0
    cur_len = 0

    for ev in word_events:
        w = ev["text"].strip()
        if not w:
            continue
        w_start = ev["offset_s"]
        w_end = ev["offset_s"] + ev["duration_s"]
        if not buf:
            start_s = w_start
        if cur_len + len(w) + 1 > max_chars and buf:
            chunks.append({"start": round(start_s, 3), "end": round(end_s, 3), "text": " ".join(buf)})
            buf = [w]
            start_s = w_start
            cur_len = len(w)
        else:
            buf.append(w)
            cur_len += len(w) + 1
        end_s = w_end

        if w.endswith((".", "!", "?", ":")) and cur_len >= 28:
            chunks.append({"start": round(start_s, 3), "end": round(end_s, 3), "text": " ".join(buf)})
            buf = []
            cur_len = 0

    if buf:
        chunks.append({"start": round(start_s, 3), "end": round(end_s, 3), "text": " ".join(buf)})
    return chunks


async def synth_scene(scene: dict[str, str]) -> dict[str, Any]:
    out_mp3 = AUDIO_DIR / f"{scene['id']}.mp3"
    comm = edge_tts.Communicate(
        scene["text"],
        voice=VOICE,
        rate=RATE,
        boundary="WordBoundary",
    )
    word_events: list[dict[str, Any]] = []
    with out_mp3.open("wb") as fh:
        async for chunk in comm.stream():
            if chunk["type"] == "audio":
                fh.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                word_events.append(
                    {
                        "text": chunk["text"],
                        "offset_s": chunk["offset"] / 10_000_000.0,
                        "duration_s": chunk["duration"] / 10_000_000.0,
                    }
                )

    dur = _get_duration_sec(out_mp3)
    captions = _split_caption_chunks(word_events)
    if not captions:
        captions = [{"start": 0.0, "end": round(dur, 2), "text": scene["text"]}]
    return {
        **scene,
        "audio_file": f"audio/{scene['id']}.mp3",
        "duration_s": round(dur, 3),
        "pad_after_s": 0.35,
        "captions": captions,
    }


def generate_ambient_bgm(total_seconds: float, out_wav: Path) -> None:
    """Sintetiza uma trilha ambiente suave e calorosa (progressão Cmaj9 - Am9 - Fmaj7 - G6) em estéreo."""
    sr = 44100
    n = int((total_seconds + 2.0) * sr)
    t = np.linspace(0, total_seconds + 2.0, n, endpoint=False)

    # Progressão inspiradora de 4 acordes, 4 segundos cada (ciclo de 16s)
    chords = [
        [130.81, 196.00, 246.94, 293.66, 329.63],  # Cmaj9
        [110.00, 164.81, 220.00, 246.94, 329.63],  # Am9
        [87.31, 174.61, 220.00, 261.63, 329.63],   # Fmaj7
        [98.00, 196.00, 246.94, 293.66, 329.63],   # G6
    ]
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
        # Envelope macio por compasso (sem cliques)
        env = np.sin(np.pi * np.clip(lt / bar_sec, 0, 1)) ** 0.45
        # Pulso rítmico sutil de 120 BPM (0.5s) para sensação de progresso/inovação
        pulse = 0.85 + 0.15 * np.sin(2 * np.pi * 1.0 * lt)
        sig_l = np.zeros_like(lt)
        sig_r = np.zeros_like(lt)
        for idx, freq in enumerate(chord):
            detune = 1.0 + (0.0018 if idx % 2 == 0 else -0.0018)
            amp = 0.14 if idx == 0 else 0.08
            sig_l += amp * np.sin(2 * np.pi * freq * lt)
            sig_r += amp * np.sin(2 * np.pi * (freq * detune) * lt + 0.4)
        left[i0:i1] += sig_l * env * pulse
        right[i0:i1] += sig_r * env * pulse

    # Fade in (1.5s) e fade out (2.5s)
    fade_in = np.minimum(1.0, t / 1.5)
    fade_out = np.minimum(1.0, np.maximum(0.0, (total_seconds + 1.5 - t) / 2.5))
    master_env = fade_in * fade_out
    # Volume suave para ficar confortavelmente abaixo da voz
    gain = 0.11
    stereo = np.stack([left * master_env * gain, right * master_env * gain], axis=1)
    pcm = np.clip(stereo * 32767.0, -32767, 32767).astype(np.int16)

    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())


async def main() -> None:
    results = []
    cursor_s = 0.4  # breve respiro inicial
    for s in SCENES:
        print(f"Sintetizando {s['id']}...", flush=True)
        item = await synth_scene(s)
        item["start_s"] = round(cursor_s, 3)
        item["start_frame"] = int(round(cursor_s * FPS))
        total_scene_s = item["duration_s"] + item["pad_after_s"]
        item["duration_frames"] = int(round(total_scene_s * FPS))
        cursor_s += total_scene_s
        results.append(item)
        print(f"  -> {item['duration_s']:.2f}s ({len(item['captions'])} legendas)", flush=True)

    total_s = round(cursor_s + 0.6, 2)
    total_frames = int(round(total_s * FPS))
    print(f"\nDuração total do vídeo: {total_s:.2f}s ({total_s/60:.2f} min) = {total_frames} frames @ {FPS}fps")
    if total_s >= 179.0:
        raise RuntimeError(f"ALERTA: vídeo passou do limite de 3min ({total_s:.2f}s)!")

    bgm_path = AUDIO_DIR / "bgm.wav"
    generate_ambient_bgm(total_s, bgm_path)
    print(f"Trilha ambiente gerada: {bgm_path}")

    timeline = {
        "fps": FPS,
        "width": 1920,
        "height": 1080,
        "total_seconds": total_s,
        "total_frames": total_frames,
        "bgm_file": "audio/bgm.wav",
        "scenes": results,
    }
    (BASE / "assets" / "timeline.json").write_text(
        json.dumps(timeline, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print("timeline.json salvo com sucesso!")


if __name__ == "__main__":
    asyncio.run(main())
