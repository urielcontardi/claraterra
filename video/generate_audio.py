"""Gera narração v3 em português brasileiro natural, clara, persuasiva e 100% livre
de sopa de siglas ou palavras inglesas mal pronunciadas, com legendas pontuadas
e trilha ambiente suave (escala nacional: 27 UFs · 8,45M imóveis · 840M ha).
"""

from __future__ import annotations

import asyncio
import json
import math
import re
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

# Texto 100% português fluido, enxuto (~165s), zero siglas/termos ingleses mal pronunciados
SCENES: list[dict[str, str]] = [
    {
        "id": "01_dor",
        "chapter": "01 · O Desafio em Escala Nacional",
        "title": "8,45 Milhões de Imóveis que Travam no Acesso",
        "text": (
            "O Cadastro Ambiental Rural reúne oito vírgula quarenta e cinco milhões de imóveis nos vinte e sete estados — "
            "oitocentos e quarenta milhões de hectares vitais para o crédito rural e a fiscalização. "
            "Mas hoje, consultar uma única fazenda ainda trava pesquisadores, fiscais e bancos."
        ),
    },
    {
        "id": "02_diferencial",
        "chapter": "02 · O Salto Frente ao que Já Existe",
        "title": "O que o Governo Já Tem vs. Motor Zero Carga",
        "text": (
            "O governo já possui duas frentes: uma integração fechada para órgãos públicos conveniados, "
            "com burocracia e consulta de um imóvel por vez; "
            "e um portal público de pacotes por estado ou município, sem filtros antes de baixar, "
            "carregando arquivos gigantes na memória e pressionando o servidor de mapas. "
            "Nosso diferencial acopla direto à nuvem que o governo já usa: "
            "organizamos todos os oito vírgula quarenta e cinco milhões de imóveis dos vinte e sete estados em blocos leves com zoom automático, "
            "filtros por data, porte e sobreposição antes de baixar, "
            "verificação bancária em lote sem expor CPF e link direto de auditoria oficial."
        ),
    },
    {
        "id": "03_demo_mapa",
        "chapter": "03 · Navegação Real no Mapa do Brasil",
        "title": "27 Estados, Zoom Suave, Satélite e Origem Oficial",
        "text": (
            "Veja ao vivo na escala do Brasil inteiro. "
            "Vinte e sete bolhas proporcionais reúnem os oito vírgula quarenta e cinco milhões de imóveis reais. "
            "Ao clicar em Mato Grosso, com duzentos e dezessete mil imóveis, o mapa dá zoom suave e desenha centenas de polígonos reais. "
            "Trocamos para satélite e abrimos o inspetor lateral: "
            "lá estão a nota de crédito verde, o código anônimo sem CPF e o link oficial de auditoria."
        ),
    },
    {
        "id": "04_demo_credito",
        "chapter": "04 · Filtros por Data & Crédito Verde",
        "title": "Recorte Instantâneo e Carteira Bancária sem CPF",
        "text": (
            "Um clique no filtro desde dois mil e vinte e quatro recorta o mapa em milissegundos antes de baixar qualquer arquivo. "
            "Na aba de crédito verde, bancos validam cinco imóveis reais de uma vez — da nota A, pronta para crédito, à nota D, bloqueada — "
            "com código anônimo dentro da Lei Geral de Proteção de Dados. "
            "Clicando em ver no mapa, a câmera voa direto para a fazenda."
        ),
    },
    {
        "id": "05_demo_gargalos",
        "chapter": "05 · Gargalos do CAR & Corrida ao Vivo",
        "title": "Painel do Gestor Público + Simulação de Velocidade",
        "text": (
            "Para o Ministério da Gestão e o Serviço Florestal Brasileiro, o painel de gargalos mostra o retrato real: "
            "oito milhões quatrocentos e cinquenta e três mil imóveis, seis vírgula vinte e sete milhões na fila há sete vírgula oitenta e nove anos em média, "
            "mais de noventa e três por cento agricultura familiar. "
            "E na simulação ao vivo, enquanto o fluxo atual trava em dois vírgula dezesseis gigabytes e trinta minutos, "
            "o motor Zero Carga entrega cento e quinze kilobytes em zero vírgula dois segundos."
        ),
    },
    {
        "id": "06_benchmarks",
        "chapter": "06 · Resultados na Escala Brasil",
        "title": "Quase 8.000× Mais Rápido · Todo o Brasil em 3,4 GB",
        "text": (
            "Os testes nos vinte e sete estados provam o salto. "
            "Em Minas Gerais, uma consulta caiu de dois gigabytes e trinta minutos "
            "para cento e quinze kilobytes em duzentos e trinta e dois milissegundos — "
            "noventa e nove vírgula noventa e nove por cento menos tráfego, quase oito mil vezes mais rápido. "
            "Busca por ponto em Mato Grosso: sessenta e um milissegundos, cinco mil e quinhentas vezes mais rápida. "
            "Carteira de cinquenta fazendas: duzentos e quarenta milissegundos, nove mil e duzentas vezes mais rápida, zero CPFs expostos. "
            "Todo o Brasil em apenas três vírgula quatro gigabytes."
        ),
    },
    {
        "id": "07_escala",
        "chapter": "07 · Bem Público Digital Pronto para Escalar",
        "title": "Código Aberto, Gratuito e Acoplável ao Governo",
        "text": (
            "Cem por cento código aberto e gratuito, pronto para acoplar à nuvem oficial do governo. "
            "Já no ar com os vinte e sete estados e oitocentos e quarenta milhões de hectares, "
            "o motor Zero Carga leva velocidade, transparência e privacidade ao Cadastro Ambiental Rural do Brasil e do mundo como Bem Público Digital. "
            "Teste ao vivo agora."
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


def _make_clean_captions(text: str, duration_s: float, max_chars: int = 76) -> list[dict[str, Any]]:
    raw_parts = re.split(r"(?<=[.!?;:])\s+|(?<=—)\s+|(?<=,)\s+", text.strip())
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

    total_chars = sum(len(c) for c in chunks)
    cur = 0.0
    caps: list[dict[str, Any]] = []
    for c in chunks:
        seg = duration_s * (len(c) / max(1, total_chars))
        caps.append({"start": round(cur, 3), "end": round(cur + seg, 3), "text": c})
        cur += seg
    return caps


async def synth_scene(scene: dict[str, str]) -> dict[str, Any]:
    out_mp3 = AUDIO_DIR / f"{scene['id']}.mp3"
    comm = edge_tts.Communicate(scene["text"], voice=VOICE, rate=RATE)
    await comm.save(str(out_mp3))
    dur = _get_duration_sec(out_mp3)
    captions = _make_clean_captions(scene["text"], dur)
    return {
        **scene,
        "audio_file": f"audio/{scene['id']}.mp3",
        "duration_s": round(dur, 3),
        "pad_after_s": 0.35,
        "captions": captions,
    }


def generate_ambient_bgm(total_seconds: float, out_wav: Path) -> None:
    sr = 44100
    n = int((total_seconds + 2.0) * sr)
    t = np.linspace(0, total_seconds + 2.0, n, endpoint=False)
    chords = [
        [130.81, 196.00, 246.94, 293.66, 329.63],
        [110.00, 164.81, 220.00, 246.94, 329.63],
        [87.31, 174.61, 220.00, 261.63, 329.63],
        [98.00, 196.00, 246.94, 293.66, 329.63],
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
        env = np.sin(np.pi * np.clip(lt / bar_sec, 0, 1)) ** 0.45
        pulse = 0.88 + 0.12 * np.sin(2 * np.pi * 1.0 * lt)
        sig_l = np.zeros_like(lt)
        sig_r = np.zeros_like(lt)
        for idx, freq in enumerate(chord):
            detune = 1.0 + (0.0018 if idx % 2 == 0 else -0.0018)
            amp = 0.13 if idx == 0 else 0.075
            sig_l += amp * np.sin(2 * np.pi * freq * lt)
            sig_r += amp * np.sin(2 * np.pi * (freq * detune) * lt + 0.4)
        left[i0:i1] += sig_l * env * pulse
        right[i0:i1] += sig_r * env * pulse

    fade_in = np.minimum(1.0, t / 1.5)
    fade_out = np.minimum(1.0, np.maximum(0.0, (total_seconds + 1.5 - t) / 2.5))
    master_env = fade_in * fade_out
    gain = 0.10
    stereo = np.stack([left * master_env * gain, right * master_env * gain], axis=1)
    pcm = np.clip(stereo * 32767.0, -32767, 32767).astype(np.int16)
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())


async def main() -> None:
    results = []
    cursor_s = 0.35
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

    total_s = round(cursor_s + 0.5, 2)
    total_frames = int(round(total_s * FPS))
    print(f"\nDuração total do vídeo v3: {total_s:.2f}s ({total_s/60:.2f} min) = {total_frames} frames @ {FPS}fps")
    if total_s >= 179.0:
        raise RuntimeError(f"ALERTA: vídeo passou de 3min ({total_s:.2f}s)!")
    if total_s < 155.0 or total_s > 175.0:
        print(f"AVISO: alvo é 155s..175s, atual = {total_s:.2f}s")

    bgm_path = AUDIO_DIR / "bgm.wav"
    generate_ambient_bgm(total_s, bgm_path)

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
    print("timeline.json v3 salvo com sucesso!")


if __name__ == "__main__":
    asyncio.run(main())
