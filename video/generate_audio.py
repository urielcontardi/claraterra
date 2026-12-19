"""Gera narração v7 em português brasileiro natural, clara, persuasiva e 100% livre
de pronúncias truncadas de siglas ou termos em inglês, usando dois textos por cena:
  - spoken_text: texto otimizado para pronúncia impecável no edge-tts (pt-BR-AntonioNeural)
  - caption_text: texto técnico limpo para legendas na tela (GeoParquet ZSTD, DuckDB Spatial, etc.)

Versão v7:
  - Cena 03 sincronizada com zoom profundo granular (z10->z14) + modo satélite + clique direto em
    imóvel VERMELHO (Nota D · Sorriso/MT · 277,8 ha · 98,8% sobreposição) abrindo o Inspetor Lateral.
  - Explicação de arquitetura separada em DOIS slides dedicados:
      * 05b_hoje_gargalo (~12s): como funciona hoje e por que é lento (RER-DSP).
      * 05c_arquitetura_solucao (~16s): nossa arquitetura em 4 camadas sobre o S3 oficial.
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
RATE = "+16%"
FPS = 30

# Cada cena tem spoken_text (fonética limpa pt-BR) e caption_text (grafia técnica correta na tela).
SCENES: list[dict[str, str]] = [
    {
        "id": "01_dor",
        "chapter": "01 · O Desafio em Escala Nacional",
        "title": "8,45 Milhões de Imóveis que Travam no Acesso",
        "spoken_text": (
            "O Cadastro Ambiental Rural reúne oito vírgula quarenta e cinco milhões de imóveis nos vinte e sete estados — "
            "oitocentos e quarenta milhões de hectares. "
            "Mas hoje, consultar uma única fazenda ainda trava pesquisadores, fiscais e bancos."
        ),
        "caption_text": (
            "O Cadastro Ambiental Rural reúne 8,45 milhões de imóveis nas 27 UFs — "
            "840 milhões de hectares. "
            "Mas hoje, consultar uma única fazenda ainda trava pesquisadores, fiscais e bancos."
        ),
    },
    {
        "id": "02_diferencial",
        "chapter": "02 · O Salto Frente ao que Já Existe",
        "title": "O que o Governo Já Tem vs. Motor Zero Carga",
        "spoken_text": (
            "O governo já tem duas frentes: uma integração fechada para órgãos conveniados, um imóvel por vez; "
            "e um portal público de pacotes por estado, sem filtros antes de baixar. "
            "Nós acoplamos direto no armazenamento ésse três oficial, "
            "entregando filtros instantâneos, lote bancário sem CPF e link oficial de auditoria."
        ),
        "caption_text": (
            "O governo já tem duas frentes: integração fechada para órgãos conveniados (1 imóvel por vez) "
            "e portal público de pacotes por estado, sem pré-filtros. "
            "Nós acoplamos direto ao SeaweedFS S3 oficial: "
            "filtros instantâneos, lote bancário (0 CPF) e link oficial de auditoria."
        ),
    },
    {
        "id": "03_demo_mapa",
        "chapter": "03 · Navegação Real no Mapa do Brasil",
        "title": "27 Estados, Zoom no Satélite e Clique em Imóvel Vermelho",
        "spoken_text": (
            "Veja ao vivo: vinte e sete bolhas reúnem oito vírgula quarenta e cinco milhões de imóveis no Brasil. "
            "Em Mato Grosso, o zoom profundo no satélite encaixa cada divisa sobre pivôs, lavouras e matas — só oitenta e cinco kilobytes. "
            "Clicando direto num imóvel vermelho em Sorriso, o inspetor revela na hora: nota D, situação ativa no CAR com noventa e oito vírgula oito por cento de sobreposição crítica, código anônimo sem CPF e link direto à base oficial do governo."
        ),
        "caption_text": (
            "Veja ao vivo: 27 bolhas reúnem 8,45 milhões de imóveis no Brasil. "
            "Em Mato Grosso, o zoom profundo (z10→z14) no Satélite encaixa cada divisa sobre pivôs, lavouras e matas — só 85 KB. "
            "Clicando direto num imóvel vermelho em Sorriso (MT), o Inspetor revela na hora: Nota D, Ativo no CAR com 98,8% de sobreposição crítica, GeoID anônimo (0 CPF) e link oficial SICAR."
        ),
    },
    {
        "id": "04_demo_credito",
        "chapter": "04 · Filtros por Data & Crédito Verde",
        "title": "Recorte Instantâneo e Carteira Bancária sem CPF",
        "spoken_text": (
            "Um clique no filtro desde dois mil e vinte e quatro recorta o mapa em milissegundos antes de baixar qualquer arquivo. "
            "Na aba de crédito verde, bancos validam cinco imóveis reais de uma vez — da nota A, pronta para crédito, à nota D, bloqueada — "
            "com código anônimo dentro da Lei Geral de Proteção de Dados. "
            "Clicando em ver no mapa, a câmera voa direto para a fazenda."
        ),
        "caption_text": (
            "Um clique no filtro Desde 2024 recorta o mapa em milissegundos antes de baixar qualquer arquivo. "
            "Na aba Crédito Verde, bancos validam 5 imóveis reais de uma vez — da Nota A (pronta) à Nota D (risco) — "
            "com GeoID anônimo dentro da LGPD. "
            "Clicando em Ver no mapa, a câmera voa direto para a fazenda."
        ),
    },
    {
        "id": "05_demo_gargalos",
        "chapter": "05 · Gargalos do CAR & Corrida ao Vivo",
        "title": "Painel do Gestor Público + Simulação em Tempo Real",
        "spoken_text": (
            "No painel de gargalos para o Ministério da Gestão e o Serviço Florestal: "
            "oito vírgula quarenta e cinco milhões de imóveis, seis vírgula vinte e sete milhões na fila há quase oito anos, "
            "noventa e três por cento agricultura familiar. "
            "E na corrida ao vivo, veja a diferença real: dois vírgula dezesseis gigabytes em trinta minutos "
            "contra cento e quinze kilobytes em zero vírgula dois segundo."
        ),
        "caption_text": (
            "No painel de gargalos para MGI e SFB: "
            "8,45 milhões de imóveis, 6,27 milhões na fila há 7,89 anos, "
            "93,6% agricultura familiar. "
            "Na corrida ao vivo, veja a diferença real: 2,16 GB em 30 min "
            "contra 115 KB em 0,2 s."
        ),
    },
    {
        "id": "05b_hoje_gargalo",
        "chapter": "06 · Como Funciona Hoje (O Gargalo)",
        "title": "Por que o Fluxo Atual Trava em 2,16 GB e 30 Minutos",
        "spoken_text": (
            "Por que hoje é tão lento? "
            "Mesmo para consultar uma única fazenda, o fluxo atual chama o Géo Sérver e carrega o pacote inteiro do estado na memória do servidor — "
            "sem colunas nem índice espacial — travando em dois gigabytes e trinta minutos."
        ),
        "caption_text": (
            "Por que hoje é tão lento? "
            "Mesmo para 1 única fazenda, o fluxo atual chama o GeoServer WFS e carrega o pacote estadual inteiro na RAM (byte[]) — "
            "sem colunas nem índice BBOX — travando em 2,16 GB e ~30 min."
        ),
    },
    {
        "id": "05c_arquitetura_solucao",
        "chapter": "07 · Nossa Arquitetura (4 Camadas)",
        "title": "4 Camadas sobre o S3 Oficial: 115 KB em 0,2 s",
        "spoken_text": (
            "Nossa arquitetura atua em quatro camadas sobre o ésse três oficial. "
            "Partições por estado; Geo Parquê colunar reduzindo o país para três vírgula quatro gigabytes; "
            "índice espacial por blocos granulares pinçando cento e quinze kilobytes por faixa de bytes; "
            "e motor Dâck Dê Bê com cache em memória e padrão Ó Gê Cê sem CPF."
        ),
        "caption_text": (
            "Nossa arquitetura atua em 4 camadas sobre o SeaweedFS S3 oficial. "
            "1º: Partições por UF · 2º: GeoParquet ZSTD colunar (14,6 → 3,4 GB). "
            "3º: Índice BBOX granular + HTTP Range pinçando 115 KB (-99,99%). "
            "4º: DuckDB Spatial + Cache LRU + OGC API Features (0 CPF)."
        ),
    },
    {
        "id": "06_benchmarks",
        "chapter": "08 · Resultados na Escala Brasil",
        "title": "Quase 8.000× Mais Rápido · 40 Acessos em 0,8 s",
        "spoken_text": (
            "Os testes comprovam o salto na escala nacional. "
            "Em Minas Gerais, caiu para cento e quinze kilobytes em duzentos e trinta e dois milissegundos — "
            "quase oito mil vezes mais rápido. "
            "Busca por ponto em Mato Grosso: sessenta e um milissegundos. "
            "Carteira de cinquenta fazendas: duzentos e quarenta milissegundos, "
            "nove mil e duzentas vezes mais rápida, zero CPF. "
            "E quarenta consultas simultâneas em zero vírgula oito segundo."
        ),
        "caption_text": (
            "Os testes comprovam o salto na escala nacional. "
            "Em Minas Gerais: 115 KB em 232 ms — "
            "7.905× mais rápido (-99,99% tráfego). "
            "Busca por ponto em Mato Grosso: 61 ms (5.568×). "
            "Carteira de 50 fazendas: 240 ms, "
            "9.197× mais rápida, 0 CPF. "
            "E 40 consultas simultâneas em 0,8 s."
        ),
    },
    {
        "id": "07_escala",
        "chapter": "09 · Bem Público Digital Pronto para Escalar",
        "title": "Código Aberto GPL-3.0, Gratuito e Acoplável ao Governo",
        "spoken_text": (
            "Cem por cento código aberto e gratuito, plugável na nuvem oficial do governo. "
            "Já no ar com os vinte e sete estados e oitocentos e quarenta milhões de hectares, "
            "como Bem Público Digital. Teste ao vivo agora."
        ),
        "caption_text": (
            "100% código aberto GPL-3.0 e gratuito, plugável ao SeaweedFS S3 oficial do governo. "
            "Já no ar com as 27 UFs e 840 milhões de hectares, "
            "como Bem Público Digital. Teste ao vivo agora."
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


def _split_long_caption(text: str, max_chars: int = 86) -> list[str]:
    if len(text) <= max_chars:
        return [text]
    raw_parts = re.split(r"(?<=[;:])\s+|(?<=—)\s+|(?<=,)\s+", text.strip())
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
    max_chars: int = 86,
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


async def synth_scene(scene: dict[str, str]) -> dict[str, Any]:
    out_mp3 = AUDIO_DIR / f"{scene['id']}.mp3"
    spoken = scene["spoken_text"]
    caption = scene["caption_text"]
    comm = edge_tts.Communicate(spoken, voice=VOICE, rate=RATE)
    await comm.save(str(out_mp3))
    dur = _get_duration_sec(out_mp3)
    captions = _make_clean_captions(caption, dur, spoken_text=spoken)
    return {
        "id": scene["id"],
        "chapter": scene["chapter"],
        "title": scene["title"],
        "spoken_text": spoken,
        "caption_text": caption,
        "text": caption,
        "audio_file": f"audio/{scene['id']}.mp3",
        "duration_s": round(dur, 3),
        "pad_after_s": 0.28,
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
    print(f"\nDuração total do vídeo v7: {total_s:.2f}s ({total_s/60:.2f} min) = {total_frames} frames @ {FPS}fps")
    if total_s >= 178.0:
        raise RuntimeError(f"ALERTA: vídeo passou de 178s ({total_s:.2f}s)!")
    if total_s < 164.0 or total_s > 176.0:
        print(f"AVISO: alvo é 166s..175s, atual = {total_s:.2f}s")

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
    print("timeline.json v7 salvo com sucesso!")


if __name__ == "__main__":
    asyncio.run(main())
