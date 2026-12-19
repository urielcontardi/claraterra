"""Gera narração v2 em português brasileiro natural, clara, persuasiva e 100% livre
de sopa de siglas ou palavras inglesas mal pronunciadas, com legendas pontuadas
e trilha ambiente suave.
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
RATE = "+13%"
FPS = 30

# Cada cena traz texto 100% português fluido, foco no valor real, zero siglas mal pronunciadas
SCENES: list[dict[str, str]] = [
    {
        "id": "01_dor",
        "chapter": "01 · O Problema na Vida Real",
        "title": "Por que acessar o CAR hoje trava o Brasil",
        "text": (
            "O Cadastro Ambiental Rural reúne mais de oito milhões de imóveis e sustenta o crédito rural, "
            "a fiscalização e o combate ao desmatamento no Brasil. "
            "Só que hoje, se um pesquisador, um fiscal ou um banco precisa verificar uma única fazenda ou um município, "
            "o sistema obriga a baixar o estado inteiro. "
            "São arquivos gigantes e demorados que derrubam os servidores do governo e atrasam o crédito verde no campo."
        ),
    },
    {
        "id": "02_arquitetura",
        "chapter": "02 · A Solução na Prática",
        "title": "Só o dado que você precisa, em milissegundos",
        "text": (
            "A nossa solução, o motor Zero Carga do Cadastro Ambiental Rural, resolve esse gargalo na raiz. "
            "Em vez de criar um sistema paralelo, conectamos direto ao armazenamento em nuvem que o governo já utiliza "
            "e organizamos o mapa em blocos leves por região. "
            "Assim, cada consulta devolve apenas os poucos kilobytes daquela área exata em milissegundos, "
            "aliviando mais de noventa e nove por cento da carga nos servidores centrais."
        ),
    },
    {
        "id": "03_demo_mapa",
        "chapter": "03 · Veja Funcionando Agora",
        "title": "38.649 Imóveis Reais no Mapa Interativo",
        "text": (
            "Isso não é só uma ideia: já está rodando agora com trinta e oito mil seiscentos e quarenta e nove imóveis reais "
            "no Distrito Federal e no Amapá — mais de oito milhões de hectares entre Cerrado e Amazônia Legal. "
            "Qualquer pessoa filtra antes de baixar por estado, município, porte ou sobreposição, "
            "vê cada propriedade no mapa instantaneamente e exporta só o recorte que precisa em planilha ou mapa."
        ),
    },
    {
        "id": "04_demo_esg",
        "chapter": "04 · Crédito Verde & Privacidade",
        "title": "Análise Bancária Segura sem Expor CPF",
        "text": (
            "Para destravar o crédito rural sustentável com privacidade total, criamos um verificador instantâneo "
            "inspirado em padrões da Organização das Nações Unidas. "
            "Bancos e cooperativas analisam dezenas de imóveis de uma vez usando um código anônimo "
            "que comprova regularidade sem nunca expor o CPF nem os dados pessoais do produtor. "
            "O sistema ainda detecta sobreposições entre vizinhos e destaca mais de nove mil pequenas propriedades prontas para crédito verde."
        ),
    },
    {
        "id": "05_demo_intel",
        "chapter": "05 · Gestão Pública & Simplicidade",
        "title": "Raio-X da Fila + Perguntas em Português",
        "text": (
            "Para os gestores do Ministério da Gestão e do Serviço Florestal Brasileiro, "
            "nosso painel mostra exatamente onde a regularização trava: "
            "oitenta e três por cento são agricultura familiar, esperando quase sete anos na fila. "
            "E para quem não domina mapas, basta digitar uma pergunta em português simples — como numa conversa — "
            "e o sistema responde na hora, sem nenhum custo de inteligência artificial paga."
        ),
    },
    {
        "id": "06_benchmarks",
        "chapter": "06 · Resultados Comprovados",
        "title": "De 33 Segundos para 32 Milissegundos",
        "text": (
            "Os testes reais provam o salto: uma consulta que exigia baixar trinta e nove megabytes em trinta e três segundos "
            "caiu para oito kilobytes em trinta e dois milissegundos — noventa e nove vírgula noventa e oito por cento menos tráfego "
            "e mais de mil vezes mais velocidade. "
            "Um lote bancário de cinquenta imóveis é validado em apenas vinte milissegundos, mesmo sob dezenas de acessos simultâneos."
        ),
    },
    {
        "id": "07_escala",
        "chapter": "07 · Futuro do CAR no Brasil e no Mundo",
        "title": "Código Aberto, Gratuito e Pronto para Escalar",
        "text": (
            "Todo o projeto é cem por cento código aberto e gratuito, sem licenças caras e sem dependência de fornecedor. "
            "Essa mesma arquitetura leve escala de dois estados para todos os oito milhões de imóveis do Brasil "
            "e leva o Cadastro Ambiental Rural a outros países tropicais como Bem Público Digital. "
            "Na aceleração, queremos integrar esse motor direto à plataforma oficial do governo, "
            "transformando dados ambientais em velocidade, transparência e desenvolvimento sustentável."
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
        "pad_after_s": 0.4,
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
    print(f"\nDuração total do vídeo v2: {total_s:.2f}s ({total_s/60:.2f} min) = {total_frames} frames @ {FPS}fps")
    if total_s >= 179.0:
        raise RuntimeError(f"ALERTA: vídeo passou de 3min ({total_s:.2f}s)!")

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
    print("timeline.json v2 salvo com sucesso!")


if __name__ == "__main__":
    asyncio.run(main())
