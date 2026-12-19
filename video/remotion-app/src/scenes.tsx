import React from "react";
import {
  AbsoluteFill,
  OffthreadVideo,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";

const FONT = '"Inter", "Segoe UI", system-ui, -apple-system, sans-serif';

const Badge: React.FC<{
  text: string;
  color?: string;
  bg?: string;
  delay?: number;
}> = ({ text, color = "#e0f2fe", bg = "rgba(56,189,248,0.16)", delay = 0 }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const s = spring({ frame: frame - delay, fps, config: { damping: 16, stiffness: 120 } });
  return (
    <div
      style={{
        display: "inline-flex",
        alignItems: "center",
        padding: "7px 16px",
        borderRadius: 999,
        background: bg,
        border: `1px solid ${color}55`,
        color,
        fontSize: 18,
        fontWeight: 700,
        transform: `scale(${interpolate(s, [0, 1], [0.88, 1])})`,
        opacity: interpolate(s, [0, 1], [0, 1]),
      }}
    >
      {text}
    </div>
  );
};

interface CalloutItem {
  label: string;
  value: string;
  sub: string;
  accent: string;
  delay: number;
}

interface StepCue {
  title: string;
  startSec: number;
  endSec: number;
}

/**
 * Moldura de navegador 16:9 exata (1392x783) com <OffthreadVideo muted /> +
 * coluna lateral animada de métricas e passos ao vivo (zero corte no vídeo real e zero colisão com legendas).
 */
const VideoBrowserShowcase: React.FC<{
  videoSrc: string;
  url: string;
  headline: string;
  subline: string;
  liveTag?: string;
  callouts: CalloutItem[];
  steps: StepCue[];
}> = ({
  videoSrc,
  url,
  headline,
  subline,
  liveTag = "● GRAVAÇÃO REAL AO VIVO · DADOS DO CAR",
  callouts,
  steps,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const sec = frame / fps;
  const enter = spring({ frame, fps, config: { damping: 18, stiffness: 95 } });
  const recPulse = 0.55 + 0.45 * Math.sin(frame / 7);

  return (
    <AbsoluteFill style={{ padding: "62px 64px 104px", fontFamily: FONT }}>
      {/* Header compacto */}
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "baseline",
          marginBottom: 12,
          opacity: enter,
          transform: `translateY(${interpolate(enter, [0, 1], [16, 0])}px)`,
        }}
      >
        <div style={{ fontSize: 33, fontWeight: 900, color: "#fff", letterSpacing: -0.6 }}>
          {headline}
        </div>
        <div style={{ fontSize: 17, color: "#94a3b8", fontWeight: 500 }}>{subline}</div>
      </div>

      {/* Stage principal: Navegador 16:9 exato à esquerda + Rail de Callouts à direita */}
      <div
        style={{
          display: "flex",
          gap: 22,
          alignItems: "stretch",
          height: 815,
        }}
      >
        {/* Browser Frame (1392 x 815 = 32px chrome + 1392x783 exact 16:9 video) */}
        <div
          style={{
            width: 1392,
            height: 815,
            flexShrink: 0,
            borderRadius: 16,
            overflow: "hidden",
            border: "1.5px solid rgba(148,163,184,0.34)",
            boxShadow: "0 24px 70px rgba(0,0,0,0.58)",
            background: "#0f172a",
            display: "flex",
            flexDirection: "column",
            opacity: enter,
            transform: `scale(${interpolate(enter, [0, 1], [0.97, 1])})`,
          }}
        >
          {/* Chrome top bar */}
          <div
            style={{
              height: 32,
              flexShrink: 0,
              background: "#1e293b",
              display: "flex",
              alignItems: "center",
              padding: "0 14px",
              gap: 7,
              borderBottom: "1px solid rgba(148,163,184,0.22)",
            }}
          >
            <div style={{ width: 10, height: 10, borderRadius: 99, background: "#ef4444" }} />
            <div style={{ width: 10, height: 10, borderRadius: 99, background: "#f59e0b" }} />
            <div style={{ width: 10, height: 10, borderRadius: 99, background: "#22c55e" }} />
            <div
              style={{
                marginLeft: 12,
                background: "#0f172a",
                color: "#cbd5e1",
                fontSize: 13,
                padding: "2px 12px",
                borderRadius: 5,
                fontFamily: "monospace",
              }}
            >
              {url}
            </div>
            <div
              style={{
                marginLeft: "auto",
                color: "#4ade80",
                fontSize: 12,
                fontWeight: 800,
                letterSpacing: 0.4,
                opacity: recPulse,
              }}
            >
              {liveTag}
            </div>
          </div>

          {/* Real recorded 1080p app video */}
          <div style={{ width: 1392, height: 783, position: "relative", background: "#0b1320" }}>
            <OffthreadVideo
              src={staticFile(videoSrc)}
              muted
              style={{
                width: "100%",
                height: "100%",
                objectFit: "contain",
              }}
            />
          </div>
        </div>

        {/* Right HUD Rail: Callouts sincronizados + Passos da demonstração */}
        <div
          style={{
            flex: 1,
            display: "flex",
            flexDirection: "column",
            justifyContent: "space-between",
            gap: 14,
          }}
        >
          {/* 3 Callout cards */}
          <div style={{ display: "flex", flexDirection: "column", gap: 13 }}>
            {callouts.map((c, idx) => {
              const sp = spring({ frame: frame - c.delay, fps, config: { damping: 14 } });
              return (
                <div
                  key={idx}
                  style={{
                    background: "rgba(15,23,42,0.9)",
                    border: `1.5px solid ${c.accent}99`,
                    borderLeft: `5px solid ${c.accent}`,
                    borderRadius: 14,
                    padding: "16px 18px",
                    opacity: sp,
                    transform: `translateX(${interpolate(sp, [0, 1], [24, 0])}px)`,
                    boxShadow: `0 10px 28px ${c.accent}1f`,
                  }}
                >
                  <div
                    style={{
                      fontSize: 12,
                      color: "#94a3b8",
                      textTransform: "uppercase",
                      fontWeight: 800,
                      letterSpacing: 0.8,
                    }}
                  >
                    {c.label}
                  </div>
                  <div style={{ fontSize: 30, color: c.accent, fontWeight: 900, marginTop: 4, lineHeight: 1.1 }}>
                    {c.value}
                  </div>
                  <div style={{ fontSize: 14, color: "#cbd5e1", marginTop: 5, lineHeight: 1.3 }}>
                    {c.sub}
                  </div>
                </div>
              );
            })}
          </div>

          {/* Live choreography step list */}
          <div
            style={{
              background: "rgba(9,19,36,0.88)",
              border: "1px solid rgba(56,189,248,0.28)",
              borderRadius: 14,
              padding: "16px 18px",
              display: "flex",
              flexDirection: "column",
              gap: 10,
            }}
          >
            <div
              style={{
                fontSize: 12,
                fontWeight: 800,
                color: "#38bdf8",
                textTransform: "uppercase",
                letterSpacing: 0.9,
              }}
            >
              Em tela agora
            </div>
            {steps.map((st, idx) => {
              const isActive = sec >= st.startSec && sec < st.endSec;
              const isDone = sec >= st.endSec;
              return (
                <div
                  key={idx}
                  style={{
                    display: "flex",
                    alignItems: "center",
                    gap: 10,
                    padding: "8px 10px",
                    borderRadius: 9,
                    background: isActive
                      ? "rgba(34,197,94,0.18)"
                      : isDone
                      ? "rgba(56,189,248,0.08)"
                      : "rgba(15,23,42,0.5)",
                    border: isActive
                      ? "1px solid #4ade80"
                      : "1px solid rgba(148,163,184,0.16)",
                  }}
                >
                  <div
                    style={{
                      width: 22,
                      height: 22,
                      borderRadius: 99,
                      flexShrink: 0,
                      display: "flex",
                      alignItems: "center",
                      justifyContent: "center",
                      fontSize: 12,
                      fontWeight: 900,
                      background: isActive ? "#22c55e" : isDone ? "#38bdf8" : "#334155",
                      color: isActive || isDone ? "#052e16" : "#94a3b8",
                    }}
                  >
                    {isDone ? "✓" : idx + 1}
                  </div>
                  <div
                    style={{
                      fontSize: 14,
                      fontWeight: isActive ? 800 : 600,
                      color: isActive ? "#ffffff" : isDone ? "#bae6fd" : "#94a3b8",
                      lineHeight: 1.25,
                    }}
                  >
                    {st.title}
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </div>
    </AbsoluteFill>
  );
};

/* CENA 1: A DOR EM ESCALA NACIONAL (8,45M IMÓVEIS · 27 UFs · 840M ha) */
export const Scene01Dor: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const s0 = spring({ frame, fps, config: { damping: 16 } });
  const pulse = 0.65 + 0.35 * Math.sin(frame / 6);
  const imoveis = Math.min(8.45, interpolate(frame, [8, 52], [0, 8.45], { extrapolateRight: "clamp" }));
  const hectares = Math.min(840, interpolate(frame, [14, 62], [0, 840], { extrapolateRight: "clamp" }));

  const cards = [
    {
      val: `${imoveis.toFixed(2).replace(".", ",")}M`,
      lbl: "Imóveis nos 27 Estados",
      sub: `${Math.round(hectares)} milhões de hectares reais monitorados`,
      col: "#38bdf8",
      d: 10,
    },
    {
      val: "2,16 GB / UF",
      lbl: "Baixados por Consulta",
      sub: "Até 30 minutos mesmo para olhar uma única fazenda",
      col: "#fb7185",
      d: 26,
    },
    {
      val: "Gargalo no Campo",
      lbl: "Trava Crédito e Fiscalização",
      sub: "Pesquisadores, fiscais e bancos sem recorte instantâneo",
      col: "#f59e0b",
      d: 42,
    },
  ];

  return (
    <AbsoluteFill style={{ padding: "98px 90px 140px", fontFamily: FONT, justifyContent: "space-between" }}>
      <div style={{ opacity: s0, transform: `translateY(${interpolate(s0, [0, 1], [24, 0])}px)` }}>
        <Badge text="INOVACAR · DESAFIO 3 · ESCALA BRASIL (27 UFs · 8,45M IMÓVEIS)" color="#facc15" bg="rgba(250,204,21,0.14)" />
        <h1 style={{ fontSize: 64, fontWeight: 900, color: "#fff", margin: "20px 0 12px", lineHeight: 1.07, letterSpacing: -1.4 }}>
          8,45 milhões de imóveis rurais —
          <br />
          mas consultar <span style={{ color: "#38bdf8" }}>uma fazenda</span> ainda <span style={{ color: "#fb7185" }}>trava o Brasil.</span>
        </h1>
        <p style={{ fontSize: 25, color: "#cbd5e1", maxWidth: 1280, margin: 0, lineHeight: 1.4 }}>
          O Cadastro Ambiental Rural cobre <strong>840 milhões de hectares</strong> vitais para o crédito verde e a fiscalização ambiental — mas o acesso ágil e filtrado ainda é um gargalo.
        </p>
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: 28 }}>
        {cards.map((c, i) => {
          const sp = spring({ frame: frame - c.d, fps, config: { damping: 14 } });
          return (
            <div
              key={i}
              style={{
                background: "rgba(15,23,42,0.86)",
                border: `2px solid ${c.col}77`,
                borderRadius: 20,
                padding: "28px 30px",
                opacity: sp,
                transform: `translateY(${interpolate(sp, [0, 1], [26, 0])}px)`,
                boxShadow: i === 1 ? `0 0 40px rgba(251,113,133,${pulse * 0.28})` : "0 16px 40px rgba(0,0,0,0.35)",
              }}
            >
              <div style={{ fontSize: 48, fontWeight: 900, color: c.col }}>{c.val}</div>
              <div style={{ fontSize: 23, fontWeight: 700, color: "#fff", marginTop: 10 }}>{c.lbl}</div>
              <div style={{ fontSize: 18, color: "#94a3b8", marginTop: 6 }}>{c.sub}</div>
            </div>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};

/* CENA 2: O QUE O GOVERNO JÁ TEM HOJE vs. O SALTO DO CAR-ZEROLOAD */
export const Scene02Diferencial: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const enter = spring({ frame, fps, config: { damping: 16 } });

  const c1 = spring({ frame: frame - 18, fps, config: { damping: 15 } });
  const c2 = spring({ frame: frame - 215, fps, config: { damping: 15 } });
  const c3 = spring({ frame: frame - 470, fps, config: { damping: 14 } });
  const glow3 = 0.24 + 0.14 * Math.sin(frame / 8);

  const columns = [
    {
      sp: c1,
      badge: "HOJE · FRENTE 1",
      title: "Integração Fechada (Órgãos Públicos)",
      subtitle: "Serviço conveniado entre órgãos de governo",
      accent: "#f59e0b",
      highlight: false,
      points: [
        { ok: false, txt: "Acesso restrito apenas a órgãos conveniados" },
        { ok: false, txt: "Alta burocracia (adesão e liberação de rede)" },
        { ok: false, txt: "Consulta apenas 1 imóvel por vez" },
        { ok: false, txt: "Fora do alcance de bancos e pesquisadores" },
      ],
    },
    {
      sp: c2,
      badge: "HOJE · FRENTE 2",
      title: "Portal Público Atual",
      subtitle: "Pacotes pré-gerados por estado ou município",
      accent: "#fb7185",
      highlight: false,
      points: [
        { ok: false, txt: "Entrega arquivos fechados por UF ou município" },
        { ok: false, txt: "Sem filtros por data, porte ou conflito antes de baixar" },
        { ok: false, txt: "Carrega arquivos gigantes inteiros na memória" },
        { ok: false, txt: "Segue pressionando o servidor de mapas na busca" },
      ],
    },
    {
      sp: c3,
      badge: "SALTO · CAR-ZEROLOAD",
      title: "Motor Zero Carga Plug-and-Play",
      subtitle: "Acoplado direto à nuvem que o governo já usa",
      accent: "#4ade80",
      highlight: true,
      points: [
        { ok: true, txt: "8,45M imóveis (27 UFs) em blocos leves + zoom automático" },
        { ok: true, txt: "Filtros por data, porte e sobreposição antes de baixar" },
        { ok: true, txt: "Verificação bancária em lote com 0 CPFs expostos" },
        { ok: true, txt: "Link direto de auditoria para a base oficial do governo" },
      ],
    },
  ];

  return (
    <AbsoluteFill style={{ padding: "84px 68px 124px", fontFamily: FONT, justifyContent: "space-between" }}>
      <div style={{ opacity: enter }}>
        <Badge text="AUDITORIA REAL · COEXISTÊNCIA LIMPA SEM SUBSTITUIR O QUE JÁ FUNCIONA" color="#4ade80" bg="rgba(34,197,94,0.16)" />
        <h2 style={{ fontSize: 50, fontWeight: 900, color: "#fff", margin: "14px 0 6px", letterSpacing: -1 }}>
          O que o governo já tem hoje <span style={{ color: "#94a3b8" }}>vs.</span>{" "}
          <span style={{ color: "#4ade80" }}>O salto do CAR-ZeroLoad</span>
        </h2>
        <p style={{ fontSize: 21, color: "#cbd5e1", margin: 0 }}>
          Não criamos um sistema paralelo: acoplamos ao mesmo armazenamento em nuvem do governo para destravar acesso amplo, filtrado e instantâneo.
        </p>
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1.15fr", gap: 22, alignItems: "stretch" }}>
        {columns.map((col, idx) => (
          <div
            key={idx}
            style={{
              background: col.highlight
                ? "linear-gradient(165deg, rgba(6,78,59,0.58) 0%, rgba(10,24,42,0.94) 100%)"
                : "rgba(15,23,42,0.88)",
              border: `${col.highlight ? 2.5 : 1.5}px solid ${col.accent}${col.highlight ? "dd" : "66"}`,
              borderRadius: 20,
              padding: "24px 24px",
              display: "flex",
              flexDirection: "column",
              justifyContent: "space-between",
              opacity: col.sp,
              transform: `translateY(${interpolate(col.sp, [0, 1], [28, 0])}px) scale(${
                col.highlight ? interpolate(col.sp, [0, 1], [0.95, 1]) : 1
              })`,
              boxShadow: col.highlight
                ? `0 18px 50px rgba(34,197,94,${glow3})`
                : "0 14px 36px rgba(0,0,0,0.38)",
            }}
          >
            <div>
              <div
                style={{
                  display: "inline-block",
                  fontSize: 13,
                  fontWeight: 900,
                  letterSpacing: 1,
                  color: col.accent,
                  background: `${col.accent}1f`,
                  border: `1px solid ${col.accent}66`,
                  padding: "4px 12px",
                  borderRadius: 999,
                }}
              >
                {col.badge}
              </div>
              <div style={{ fontSize: 26, fontWeight: 900, color: "#fff", marginTop: 12, lineHeight: 1.18 }}>
                {col.title}
              </div>
              <div style={{ fontSize: 16, color: "#94a3b8", marginTop: 5 }}>{col.subtitle}</div>
            </div>

            <div style={{ display: "flex", flexDirection: "column", gap: 12, marginTop: 18 }}>
              {col.points.map((pt, pIdx) => (
                <div
                  key={pIdx}
                  style={{
                    display: "flex",
                    alignItems: "flex-start",
                    gap: 11,
                    background: pt.ok ? "rgba(34,197,94,0.12)" : "rgba(15,23,42,0.65)",
                    border: pt.ok ? "1px solid rgba(74,222,128,0.32)" : "1px solid rgba(148,163,184,0.16)",
                    borderRadius: 11,
                    padding: "10px 12px",
                  }}
                >
                  <span
                    style={{
                      fontSize: 17,
                      fontWeight: 900,
                      color: pt.ok ? "#4ade80" : col.accent,
                      lineHeight: 1.2,
                      flexShrink: 0,
                    }}
                  >
                    {pt.ok ? "✓" : "✕"}
                  </span>
                  <span
                    style={{
                      fontSize: 16.5,
                      color: pt.ok ? "#f0fdf4" : "#e2e8f0",
                      fontWeight: pt.ok ? 600 : 500,
                      lineHeight: 1.32,
                    }}
                  >
                    {pt.txt}
                  </span>
                </div>
              ))}
            </div>
          </div>
        ))}
      </div>

      <div style={{ display: "flex", gap: 14, flexWrap: "wrap" }}>
        <Badge text="✓ Zero sistema paralelo" color="#86efac" bg="rgba(34,197,94,0.14)" delay={520} />
        <Badge text="✓ Acoplado à nuvem que o governo já usa" delay={550} />
        <Badge text="✓ 100% Código Aberto GPL-3.0 · LGPD" color="#fde047" bg="rgba(250,204,21,0.14)" delay={580} />
      </div>
    </AbsoluteFill>
  );
};

/* CENA 3: VÍDEO REAL 1 — MAPA NACIONAL, ZOOM EM MATO GROSSO, SATÉLITE E INSPETOR */
export const Scene03DemoMapa: React.FC = () => (
  <VideoBrowserShowcase
    videoSrc="captures/clip1_mapa_zoom.mp4"
    url="https://proposal.contardi.dev/  ·  Atlas Nacional (27 UFs)"
    headline="Ao Vivo: 8,45M Imóveis · Zoom Real · Satélite · Origem Oficial"
    subline="Gravação real sem cortes — clique em MT (217k), polígonos em Canvas e auditoria direta"
    callouts={[
      {
        label: "Visão Nacional",
        value: "27 UFs · 8,45M",
        sub: "Bolhas proporcionais cobrindo 840M hectares reais",
        accent: "#38bdf8",
        delay: 14,
      },
      {
        label: "Zoom em Mato Grosso",
        value: "217 mil imóveis",
        sub: "Centenas de polígonos reais desenhados na hora + Satélite",
        accent: "#4ade80",
        delay: 240,
      },
      {
        label: "Inspetor Lateral",
        value: "0 CPFs · Oficial",
        sub: "Nota Crédito Verde, código anônimo e link oficial de auditoria",
        accent: "#facc15",
        delay: 520,
      },
    ]}
    steps={[
      { title: "27 bolhas proporcionais (8,45M imóveis)", startSec: 0, endSec: 8.1 },
      { title: "Clique em MT (217k) → zoom suave em polígonos", startSec: 8.1, endSec: 14.8 },
      { title: "Alternância para imagem de Satélite real", startSec: 14.8, endSec: 17.8 },
      { title: "Inspetor Lateral: Nota, 0 CPF e Origem Oficial", startSec: 17.8, endSec: 30 },
    ]}
  />
);

/* CENA 4: VÍDEO REAL 2 — FILTRO DE DATA ("DESDE 2024") + CRÉDITO VERDE + VER NO MAPA */
export const Scene04DemoCredito: React.FC = () => (
  <VideoBrowserShowcase
    videoSrc="captures/clip2_datas_credito.mp4"
    url="https://proposal.contardi.dev/  ·  Filtro de Data & Crédito Verde"
    headline="Filtro por Data em Milissegundos + Crédito Verde sem CPF"
    subline="Recorte 'Desde 2024' antes de baixar + carteira real (Nota A → D) voando direto para a fazenda"
    callouts={[
      {
        label: "Filtro Pré-Download",
        value: "Desde 2024",
        sub: "Recorta cadastros atualizados em milissegundos no servidor",
        accent: "#38bdf8",
        delay: 18,
      },
      {
        label: "Carteira Real",
        value: "Nota A → Nota D",
        sub: "5 imóveis validados em lote com parecer ambiental explicável",
        accent: "#4ade80",
        delay: 180,
      },
      {
        label: "Privacidade LGPD",
        value: "0 CPFs expostos",
        sub: "Código anônimo do polígono + clique 'Ver no mapa →'",
        accent: "#facc15",
        delay: 380,
      },
    ]}
    steps={[
      { title: "Filtro 'Desde 2024' recortando o mapa na hora", startSec: 0, endSec: 5.9 },
      { title: "Crédito Verde: mix real de 5 fazendas (A → D)", startSec: 5.9, endSec: 16.0 },
      { title: "Clique em 'Ver no mapa →' voando para o imóvel", startSec: 16.0, endSec: 30 },
    ]}
  />
);

/* CENA 5: VÍDEO REAL 3 — GARGALOS DO CAR + SIMULAÇÃO AO VIVO DO INFOGRÁFICO */
export const Scene05DemoGargalos: React.FC = () => (
  <VideoBrowserShowcase
    videoSrc="captures/clip3_gargalos_infografico.mp4"
    url="https://proposal.contardi.dev/  ·  Gargalos do CAR & Corrida ao Vivo"
    headline="Painel do Gestor Público + Corrida de Velocidade ao Vivo"
    subline="Raio-X real da fila nacional para MGI/SFB + simulação 2,16 GB / 30 min vs 115 KB / 0,2s"
    callouts={[
      {
        label: "Fila Nacional do CAR",
        value: "6,27M na fila",
        sub: "De 8.453.552 imóveis · espera média de 7,89 anos",
        accent: "#f59e0b",
        delay: 18,
      },
      {
        label: "Agricultura Familiar",
        value: "93,6% do total",
        sub: "7,91M pequenas propriedades (≤ 4 módulos fiscais)",
        accent: "#38bdf8",
        delay: 250,
      },
      {
        label: "Simulação ao Vivo",
        value: "115 KB · 0,2s",
        sub: "Contra 2,16 GB e 30 min no fluxo tradicional",
        accent: "#4ade80",
        delay: 480,
      },
    ]}
    steps={[
      { title: "Gargalos: 8,45M imóveis · 6,27M na fila · 7,89 anos", startSec: 0, endSec: 14.3 },
      { title: "Aba Velocidade & Guia (infográfico comparativo)", startSec: 14.3, endSec: 17.0 },
      { title: "Corrida ao vivo: 2,16 GB / 30 min vs 115 KB / 0,2s", startSec: 17.0, endSec: 30 },
    ]}
  />
);

/* CENA 6: RESULTADOS COMPROVADOS NA ESCALA BRASIL (27 UFs · 8,45M IMÓVEIS) */
export const Scene06Benchmarks: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const enter = spring({ frame, fps, config: { damping: 16 } });

  const rows = [
    {
      name: "Consulta em Minas Gerais (1,17M imóveis)",
      oldV: "2,16 GB · 30,6 min",
      newV: "115 KB · 232 ms",
      save: "-99,99%",
      spd: "7.905×",
      d: 26,
    },
    {
      name: "Busca por ponto no mapa em Mato Grosso (217k)",
      oldV: "402 MB · 5,7 min",
      newV: "14,8 KB · 61 ms",
      save: "-99,996%",
      spd: "5.568×",
      d: 440,
    },
    {
      name: "Carteira bancária nacional (50 fazendas · 0 CPF)",
      oldV: "2,60 GB · 36,9 min",
      newV: "37,5 KB · 240 ms",
      save: "-99,999%",
      spd: "9.197×",
      d: 640,
    },
    {
      name: "Exportação pré-filtrada na Amazônia (AP ≤ 4 MF)",
      oldV: "32,6 MB · 27,8 s",
      newV: "64 KB · 25 ms",
      save: "-99,80%",
      spd: "1.092×",
      d: 760,
    },
  ];

  const cardBrazil = spring({ frame: frame - 840, fps, config: { damping: 14 } });

  return (
    <AbsoluteFill style={{ padding: "86px 72px 128px", fontFamily: FONT, justifyContent: "space-between" }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-end", opacity: enter }}>
        <div>
          <Badge text="BENCHMARKS REAIS NA ESCALA BRASIL · 27 ESTADOS · 8.453.552 IMÓVEIS" color="#4ade80" bg="rgba(34,197,94,0.16)" />
          <h2 style={{ fontSize: 50, fontWeight: 900, color: "#fff", margin: "12px 0 0", letterSpacing: -1 }}>
            Salto Comprovado: <span style={{ color: "#4ade80" }}>até 9.200× mais rápido</span>
          </h2>
        </div>

        <div style={{ display: "flex", gap: 16 }}>
          <div
            style={{
              background: "rgba(15,23,42,0.88)",
              border: "1.5px solid rgba(56,189,248,0.45)",
              borderRadius: 14,
              padding: "10px 20px",
              textAlign: "right",
            }}
          >
            <div style={{ fontSize: 13, color: "#94a3b8", fontWeight: 700 }}>40 ACESSOS SIMULTÂNEOS</div>
            <div style={{ fontSize: 32, fontWeight: 900, color: "#38bdf8" }}>801 ms</div>
          </div>
          <div
            style={{
              background: "linear-gradient(135deg, rgba(6,78,59,0.7), rgba(15,23,42,0.92))",
              border: "2px solid #4ade80",
              borderRadius: 14,
              padding: "10px 22px",
              textAlign: "right",
              transform: `scale(${interpolate(cardBrazil, [0, 1], [0.96, 1.04])})`,
              boxShadow: cardBrazil > 0.2 ? "0 0 32px rgba(74,222,128,0.32)" : "none",
            }}
          >
            <div style={{ fontSize: 13, color: "#86efac", fontWeight: 800 }}>TODO O BRASIL (27 UFs)</div>
            <div style={{ fontSize: 32, fontWeight: 900, color: "#facc15" }}>3,4 GB</div>
          </div>
        </div>
      </div>

      <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
        {rows.map((r, i) => {
          const sp = spring({ frame: frame - r.d, fps, config: { damping: 15 } });
          const barW = interpolate(sp, [0, 1], [0, 100]);
          return (
            <div
              key={i}
              style={{
                background: "rgba(15,23,42,0.88)",
                border: "1.5px solid rgba(56,189,248,0.3)",
                borderRadius: 16,
                padding: "18px 26px",
                display: "grid",
                gridTemplateColumns: "1.75fr 1.05fr 1.05fr 0.72fr 0.68fr",
                alignItems: "center",
                gap: 16,
                opacity: sp,
                transform: `translateX(${interpolate(sp, [0, 1], [-26, 0])}px)`,
              }}
            >
              <div style={{ fontSize: 21, fontWeight: 800, color: "#fff" }}>{r.name}</div>
              <div>
                <div style={{ fontSize: 12, color: "#fca5a5", fontWeight: 700, textTransform: "uppercase" }}>Fluxo atual</div>
                <div style={{ fontSize: 18, color: "#fda4af", fontWeight: 700 }}>{r.oldV}</div>
                <div style={{ height: 6, width: `${barW}%`, background: "#ef444477", borderRadius: 4, marginTop: 4 }} />
              </div>
              <div>
                <div style={{ fontSize: 12, color: "#86efac", fontWeight: 700, textTransform: "uppercase" }}>CAR-ZeroLoad</div>
                <div style={{ fontSize: 20, color: "#4ade80", fontWeight: 900 }}>{r.newV}</div>
                <div style={{ height: 6, width: `${Math.max(4, barW * 0.05)}%`, background: "#22c55e", borderRadius: 4, marginTop: 4 }} />
              </div>
              <div style={{ fontSize: 25, fontWeight: 900, color: "#4ade80", textAlign: "right" }}>{r.save}</div>
              <div style={{ fontSize: 26, fontWeight: 900, color: "#facc15", textAlign: "right" }}>{r.spd}</div>
            </div>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};

/* CENA 7: ESCALA, BEM PÚBLICO DIGITAL E FECHAMENTO */
export const Scene07Escala: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const s0 = spring({ frame, fps, config: { damping: 16 } });

  const steps = [
    {
      n: "NO AR HOJE",
      t: "Brasil Inteiro · 27 Estados",
      d: "8,45M imóveis reais · 840M hectares · Tudo em 3,4 GB",
      col: "#38bdf8",
      delay: 14,
    },
    {
      n: "INTEGRAÇÃO LIMPA",
      t: "Plug-and-Play no Governo",
      d: "Acopla direto à nuvem oficial sem substituir o que já funciona",
      col: "#4ade80",
      delay: 30,
    },
    {
      n: "IMPACTO GLOBAL",
      t: "Bem Público Digital",
      d: "100% código aberto GPL-3.0, pronto para outros países tropicais",
      col: "#facc15",
      delay: 46,
    },
  ];

  return (
    <AbsoluteFill style={{ padding: "98px 90px 136px", fontFamily: FONT, justifyContent: "space-between", alignItems: "center", textAlign: "center" }}>
      <div style={{ opacity: s0, transform: `translateY(${interpolate(s0, [0, 1], [22, 0])}px)` }}>
        <Badge text="100% CÓDIGO ABERTO GPL-3.0 · GRATUITO · PRIVACIDADE LGPD" color="#4ade80" bg="rgba(34,197,94,0.16)" />
        <h1 style={{ fontSize: 66, fontWeight: 900, color: "#fff", margin: "18px 0 8px", letterSpacing: -1.4 }}>
          <span style={{ color: "#38bdf8" }}>CAR-ZeroLoad</span>
        </h1>
        <p style={{ fontSize: 26, color: "#cbd5e1", margin: 0 }}>
          Velocidade, transparência e privacidade para os 8,45 milhões de imóveis do Brasil.
        </p>
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: 26, width: "100%" }}>
        {steps.map((st, i) => {
          const sp = spring({ frame: frame - st.delay, fps, config: { damping: 14 } });
          return (
            <div
              key={i}
              style={{
                background: "rgba(15,23,42,0.88)",
                border: `2px solid ${st.col}88`,
                borderRadius: 20,
                padding: "26px 26px",
                textAlign: "left",
                opacity: sp,
                transform: `translateY(${interpolate(sp, [0, 1], [24, 0])}px)`,
              }}
            >
              <div style={{ fontSize: 13, fontWeight: 900, color: st.col, letterSpacing: 1.2 }}>{st.n}</div>
              <div style={{ fontSize: 26, fontWeight: 800, color: "#fff", marginTop: 8 }}>{st.t}</div>
              <div style={{ fontSize: 18, color: "#94a3b8", marginTop: 8, lineHeight: 1.38 }}>{st.d}</div>
            </div>
          );
        })}
      </div>

      <div
        style={{
          background: "linear-gradient(90deg, rgba(19,81,180,0.52), rgba(22,136,33,0.52))",
          border: "1.5px solid #4ade8099",
          borderRadius: 16,
          padding: "16px 38px",
          fontSize: 24,
          color: "#fff",
          fontWeight: 700,
          boxShadow: "0 12px 36px rgba(0,0,0,0.35)",
        }}
      >
        Teste ao vivo agora:{" "}
        <span style={{ color: "#fde047", fontFamily: "monospace", fontWeight: 800 }}>
          https://proposal.contardi.dev
        </span>{" "}
        · InovaCAR Desafio 3
      </div>
    </AbsoluteFill>
  );
};
