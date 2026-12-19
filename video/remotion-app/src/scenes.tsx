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
import {
  BrandMark,
  COLORS,
  FONTS,
  SHADOWS,
  TopographicWatermark,
} from "./theme";
import {
  DiagramBboxRange,
  DiagramBucketS3,
  DiagramDuckDbOutput,
  DiagramGeoParquet,
  DiagramOldMonolithWfs,
  DiagramOldRamOverflow,
  DiagramOldRequest,
  DiagramOldWaitResult,
  PipelineArrow,
} from "./ArchitectureDiagrams";

const Eyebrow: React.FC<{
  text: string;
  dark?: boolean;
  dotColor?: string;
}> = ({ text, dark = false, dotColor }) => (
  <div
    style={{
      display: "inline-flex",
      alignItems: "center",
      gap: 9,
      fontFamily: FONTS.mono,
      fontSize: 12.5,
      fontWeight: 600,
      letterSpacing: 1.8,
      textTransform: "uppercase",
      color: dark ? COLORS.sage : COLORS.inkMuted,
    }}
  >
    {dotColor && (
      <span
        style={{
          width: 7,
          height: 7,
          borderRadius: 99,
          background: dotColor,
          display: "inline-block",
          flexShrink: 0,
        }}
      />
    )}
    {text}
  </div>
);

interface CalloutItem {
  label: string;
  value: string;
  sub: string;
  tone?: "default" | "brand" | "problem";
  delay: number;
}

interface StepCue {
  title: string;
  startSec: number;
  endSec: number;
}

/**
 * Editorial Minimalist Browser Showcase (Light Cartographic Paper):
 * - Exact 16:9 viewport (1360x765) + refined 32px #F0F4EF top bar
 * - Maximum 3 clean cards on the right rail with zero colorful clutter
 * - Ample breathing room above bottom captions
 */
const VideoBrowserShowcase: React.FC<{
  videoSrc: string;
  url: string;
  headline: string;
  subline: string;
  callouts: CalloutItem[];
  steps: StepCue[];
}> = ({ videoSrc, url, headline, subline, callouts, steps }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const sec = frame / fps;
  const enter = spring({ frame, fps, config: { damping: 22, stiffness: 100 } });
  const liveDotOpacity = 0.45 + 0.55 * (0.5 + 0.5 * Math.sin(frame / 10));

  return (
    <AbsoluteFill
      style={{
        padding: "78px 72px 116px",
        fontFamily: FONTS.body,
        display: "flex",
        flexDirection: "column",
        justifyContent: "space-between",
      }}
    >
      {/* Editorial Header */}
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "baseline",
          gap: 32,
          marginBottom: 16,
          opacity: enter,
          transform: `translateY(${interpolate(enter, [0, 1], [12, 0])}px)`,
        }}
      >
        <h2
          style={{
            margin: 0,
            fontFamily: FONTS.display,
            fontSize: 34,
            fontWeight: 800,
            color: COLORS.ink,
            letterSpacing: -1.1,
            lineHeight: 1.12,
          }}
        >
          {headline}
        </h2>
        <div
          style={{
            fontSize: 15.5,
            color: COLORS.inkMuted,
            fontWeight: 500,
            whiteSpace: "nowrap",
          }}
        >
          {subline}
        </div>
      </div>

      {/* Main Stage: 1360x797 Browser Frame + 388px Editorial Rail */}
      <div
        style={{
          display: "flex",
          gap: 28,
          alignItems: "stretch",
          height: 797,
        }}
      >
        {/* Minimalist Browser Window */}
        <div
          style={{
            width: 1360,
            height: 797,
            flexShrink: 0,
            borderRadius: 12,
            overflow: "hidden",
            border: `1px solid ${COLORS.lineStrong}`,
            boxShadow: SHADOWS.browser,
            background: COLORS.surface,
            display: "flex",
            flexDirection: "column",
            opacity: enter,
            transform: `translateY(${interpolate(enter, [0, 1], [10, 0])}px)`,
          }}
        >
          {/* Thin minimalist top chrome bar in #F0F4EF */}
          <div
            style={{
              height: 32,
              flexShrink: 0,
              background: COLORS.surfaceTint,
              borderBottom: `1px solid ${COLORS.line}`,
              display: "flex",
              alignItems: "center",
              padding: "0 14px",
              gap: 6,
            }}
          >
            <div
              style={{
                width: 8,
                height: 8,
                borderRadius: 99,
                background: COLORS.lineStrong,
              }}
            />
            <div
              style={{
                width: 8,
                height: 8,
                borderRadius: 99,
                background: COLORS.lineStrong,
              }}
            />
            <div
              style={{
                width: 8,
                height: 8,
                borderRadius: 99,
                background: COLORS.lineStrong,
              }}
            />
            <div
              style={{
                marginLeft: 12,
                background: COLORS.surface,
                border: `1px solid ${COLORS.line}`,
                color: COLORS.inkMid,
                fontSize: 11.5,
                padding: "2px 12px",
                borderRadius: 5,
                fontFamily: FONTS.mono,
                fontWeight: 500,
              }}
            >
              {url}
            </div>
            <div
              style={{
                marginLeft: "auto",
                display: "flex",
                alignItems: "center",
                gap: 7,
                fontFamily: FONTS.mono,
                fontSize: 11,
                fontWeight: 600,
                color: COLORS.brand,
                letterSpacing: 0.6,
              }}
            >
              <span
                style={{
                  width: 6,
                  height: 6,
                  borderRadius: 99,
                  background: COLORS.brand,
                  opacity: liveDotOpacity,
                }}
              />
              GRAVAÇÃO REAL AO VIVO
            </div>
          </div>

          {/* Real 16:9 Recorded Demo Video */}
          <div
            style={{
              width: 1360,
              height: 765,
              position: "relative",
              background: COLORS.surfaceTint,
            }}
          >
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

        {/* Right Editorial Rail: Max 3 Clean Metrics + Serene Step List */}
        <div
          style={{
            flex: 1,
            display: "flex",
            flexDirection: "column",
            justifyContent: "space-between",
            gap: 16,
          }}
        >
          {/* Metric Cards */}
          <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
            {callouts.map((c, idx) => {
              const sp = spring({
                frame: frame - c.delay,
                fps,
                config: { damping: 20, stiffness: 110 },
              });
              const isBrand = c.tone === "brand";
              const isProblem = c.tone === "problem";
              return (
                <div
                  key={idx}
                  style={{
                    background: COLORS.surface,
                    border: `1px solid ${isBrand ? COLORS.brandLine : COLORS.line}`,
                    borderLeft: isBrand
                      ? `3px solid ${COLORS.brand}`
                      : `1px solid ${COLORS.line}`,
                    borderRadius: 12,
                    padding: "17px 20px",
                    boxShadow: SHADOWS.card,
                    opacity: sp,
                    transform: `translateY(${interpolate(sp, [0, 1], [14, 0])}px)`,
                  }}
                >
                  <div
                    style={{
                      display: "flex",
                      alignItems: "center",
                      gap: 7,
                      fontFamily: FONTS.mono,
                      fontSize: 11,
                      fontWeight: 600,
                      letterSpacing: 1.2,
                      textTransform: "uppercase",
                      color: COLORS.inkMuted,
                    }}
                  >
                    {isProblem && (
                      <span
                        style={{
                          width: 6,
                          height: 6,
                          borderRadius: 99,
                          background: COLORS.problem,
                        }}
                      />
                    )}
                    {c.label}
                  </div>
                  <div
                    style={{
                      fontFamily: FONTS.mono,
                      fontVariantNumeric: "tabular-nums",
                      fontSize: 27,
                      fontWeight: 700,
                      color: isBrand ? COLORS.brand : COLORS.ink,
                      letterSpacing: -0.6,
                      marginTop: 5,
                      lineHeight: 1.15,
                    }}
                  >
                    {c.value}
                  </div>
                  <div
                    style={{
                      fontSize: 13.5,
                      color: COLORS.inkMid,
                      marginTop: 5,
                      lineHeight: 1.38,
                    }}
                  >
                    {c.sub}
                  </div>
                </div>
              );
            })}
          </div>

          {/* Choreography Step List */}
          <div
            style={{
              background: COLORS.surface,
              border: `1px solid ${COLORS.line}`,
              borderRadius: 12,
              padding: "16px 18px",
              boxShadow: SHADOWS.card,
              display: "flex",
              flexDirection: "column",
              gap: 9,
            }}
          >
            <div
              style={{
                fontFamily: FONTS.mono,
                fontSize: 11,
                fontWeight: 600,
                letterSpacing: 1.3,
                textTransform: "uppercase",
                color: COLORS.inkMuted,
                marginBottom: 2,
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
                    gap: 11,
                    padding: "8px 11px",
                    borderRadius: 8,
                    background: isActive ? COLORS.brandTint : "transparent",
                    borderLeft: isActive
                      ? `2.5px solid ${COLORS.brand}`
                      : "2.5px solid transparent",
                  }}
                >
                  <div
                    style={{
                      width: 20,
                      height: 20,
                      borderRadius: 99,
                      flexShrink: 0,
                      display: "flex",
                      alignItems: "center",
                      justifyContent: "center",
                      fontFamily: FONTS.mono,
                      fontSize: 11,
                      fontWeight: 700,
                      background: isActive
                        ? COLORS.brand
                        : isDone
                        ? COLORS.brandTint
                        : COLORS.surfaceTint,
                      color: isActive
                        ? COLORS.surface
                        : isDone
                        ? COLORS.brand
                        : COLORS.inkMuted,
                    }}
                  >
                    {isDone ? "✓" : idx + 1}
                  </div>
                  <div
                    style={{
                      fontSize: 13.5,
                      fontWeight: isActive ? 700 : 500,
                      color: isActive
                        ? COLORS.ink
                        : isDone
                        ? COLORS.inkMid
                        : COLORS.inkMuted,
                      lineHeight: 1.28,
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

/* ============================================================================
 * CENA 1: ABERTURA EDITORIAL ESCURA (#0D1B16) — A ESCALA DO DESAFIO
 * ============================================================================ */
export const Scene01Dor: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const s0 = spring({ frame, fps, config: { damping: 22, stiffness: 95 } });
  const imoveis = Math.min(
    8.45,
    interpolate(frame, [8, 54], [0, 8.45], { extrapolateRight: "clamp" })
  );
  const hectares = Math.min(
    840,
    interpolate(frame, [14, 64], [0, 840], { extrapolateRight: "clamp" })
  );

  const metrics = [
    {
      eyebrow: "ESCALA NACIONAL",
      val: `${imoveis.toFixed(2).replace(".", ",")}M`,
      lbl: "Imóveis nos 27 estados",
      sub: `${Math.round(hectares)} milhões de hectares reais monitorados no país`,
      problem: false,
      delay: 10,
    },
    {
      eyebrow: "FLUXO ATUAL · GARGALO",
      val: "2,16 GB",
      lbl: "Baixados por consulta estadual",
      sub: "Até 30 minutos de espera mesmo para consultar uma única fazenda",
      problem: true,
      delay: 26,
    },
    {
      eyebrow: "IMPACTO NO CAMPO",
      val: "Trava o acesso",
      lbl: "Crédito rural e fiscalização",
      sub: "Pesquisadores, fiscais e bancos sem recorte geoespacial instantâneo",
      problem: false,
      delay: 42,
    },
  ];

  return (
    <AbsoluteFill
      style={{
        background: COLORS.darkBg,
        padding: "112px 96px 136px",
        fontFamily: FONTS.body,
        justifyContent: "space-between",
      }}
    >
      <TopographicWatermark align="right" />

      {/* Hero Thesis Block */}
      <div
        style={{
          position: "relative",
          zIndex: 2,
          opacity: s0,
          transform: `translateY(${interpolate(s0, [0, 1], [18, 0])}px)`,
        }}
      >
        <Eyebrow
          text="INOVACAR · DESAFIO 3 · CADASTRO AMBIENTAL RURAL"
          dark
        />

        <h1
          style={{
            fontFamily: FONTS.display,
            fontSize: 64,
            fontWeight: 800,
            color: COLORS.chalk,
            margin: "24px 0 22px",
            lineHeight: 1.07,
            letterSpacing: -1.6,
            maxWidth: 1640,
          }}
        >
          8,45 milhões de imóveis rurais —
          <br />
          mas consultar{" "}
          <span style={{ color: COLORS.sage }}>uma única fazenda</span> ainda
          trava o Brasil.
        </h1>

        <p
          style={{
            fontSize: 23,
            color: COLORS.chalkMuted,
            maxWidth: 1320,
            margin: 0,
            lineHeight: 1.48,
            fontWeight: 400,
          }}
        >
          O Cadastro Ambiental Rural cobre{" "}
          <strong style={{ color: COLORS.chalk, fontWeight: 600 }}>
            840 milhões de hectares
          </strong>{" "}
          vitais para o crédito rural e a fiscalização ambiental — mas o acesso
          filtrado em tempo real ainda esbarra em pacotes estaduais gigantes.
        </p>
      </div>

      {/* Architectural Datum Strip */}
      <div
        style={{
          position: "relative",
          zIndex: 2,
          borderTop: `1px solid ${COLORS.darkLineStrong}`,
          paddingTop: 34,
          display: "grid",
          gridTemplateColumns: "repeat(3, 1fr)",
          gap: 32,
        }}
      >
        {metrics.map((m, i) => {
          const sp = spring({
            frame: frame - m.delay,
            fps,
            config: { damping: 20, stiffness: 100 },
          });
          return (
            <div
              key={i}
              style={{
                background: COLORS.darkSurface,
                border: `1px solid ${COLORS.darkLine}`,
                borderRadius: 14,
                padding: "28px 32px",
                opacity: sp,
                transform: `translateY(${interpolate(sp, [0, 1], [18, 0])}px)`,
              }}
            >
              <Eyebrow
                text={m.eyebrow}
                dark
                dotColor={m.problem ? COLORS.problem : undefined}
              />
              <div
                style={{
                  fontFamily:
                    i === 2 ? FONTS.display : FONTS.mono,
                  fontVariantNumeric: "tabular-nums",
                  fontSize: i === 2 ? 42 : 52,
                  fontWeight: 700,
                  color: COLORS.chalk,
                  letterSpacing: -1.2,
                  marginTop: 14,
                  lineHeight: 1.08,
                }}
              >
                {m.val}
              </div>
              <div
                style={{
                  fontSize: 20,
                  fontWeight: 600,
                  color: COLORS.chalk,
                  marginTop: 14,
                }}
              >
                {m.lbl}
              </div>
              <div
                style={{
                  fontSize: 16,
                  color: COLORS.chalkMuted,
                  marginTop: 6,
                  lineHeight: 1.42,
                }}
              >
                {m.sub}
              </div>
            </div>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};

/* ============================================================================
 * CENA 2: O QUE O GOVERNO JÁ TEM vs. CAR-ZEROLOAD (LIGHT PAPER #F6F8F5)
 * ============================================================================ */
export const Scene02Diferencial: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const enter = spring({ frame, fps, config: { damping: 22, stiffness: 100 } });

  const c1 = spring({ frame: frame - 14, fps, config: { damping: 20, stiffness: 105 } });
  const c2 = spring({ frame: frame - 115, fps, config: { damping: 20, stiffness: 105 } });
  const c3 = spring({ frame: frame - 255, fps, config: { damping: 18, stiffness: 100 } });

  const columns = [
    {
      sp: c1,
      eyebrow: "HOJE · FRENTE 1",
      title: "Integração Fechada",
      subtitle: "Serviço conveniado entre órgãos públicos",
      highlight: false,
      points: [
        "Acesso restrito apenas a órgãos públicos conveniados",
        "Alta burocracia de adesão e liberação de rede",
        "Consulta limitada a 1 imóvel por vez",
        "Fora do alcance de bancos e pesquisadores",
      ],
    },
    {
      sp: c2,
      eyebrow: "HOJE · FRENTE 2",
      title: "Portal Público Atual",
      subtitle: "Pacotes pré-gerados por estado ou município",
      highlight: false,
      points: [
        "Entrega arquivos fechados por UF ou município inteiro",
        "Sem filtros por data, porte ou conflito antes de baixar",
        "Carrega arquivos gigantes inteiros na memória",
        "Segue pressionando o servidor de mapas na busca",
      ],
    },
    {
      sp: c3,
      eyebrow: "SALTO · CAR-ZEROLOAD",
      title: "Motor Zero Carga",
      subtitle: "Acoplado direto à nuvem que o governo já usa",
      highlight: true,
      points: [
        "8,45M imóveis (27 UFs) em blocos leves + zoom automático",
        "Filtros por data, porte e sobreposição antes de baixar",
        "Verificação bancária em lote com 0 CPFs expostos",
        "Link direto de auditoria para a base oficial do governo",
      ],
    },
  ];

  const footerItems = [
    "Zero sistema paralelo",
    "Acoplado à nuvem que o governo já usa",
    "100% Código Aberto GPL-3.0 · LGPD",
  ];

  return (
    <AbsoluteFill
      style={{
        padding: "86px 72px 124px",
        fontFamily: FONTS.body,
        justifyContent: "space-between",
      }}
    >
      {/* Editorial Header */}
      <div
        style={{
          opacity: enter,
          transform: `translateY(${interpolate(enter, [0, 1], [12, 0])}px)`,
        }}
      >
        <Eyebrow text="COMPARATIVO ARQUITETURAL · COEXISTÊNCIA SEM SUBSTITUIR O QUE JÁ FUNCIONA" />
        <h2
          style={{
            fontFamily: FONTS.display,
            fontSize: 52,
            fontWeight: 800,
            color: COLORS.ink,
            margin: "12px 0 8px",
            letterSpacing: -1.4,
            lineHeight: 1.08,
          }}
        >
          O que o governo já tem hoje{" "}
          <span style={{ color: COLORS.inkMuted, fontWeight: 600 }}>vs.</span>{" "}
          <span style={{ color: COLORS.brand }}>CAR-ZeroLoad</span>
        </h2>
        <p
          style={{
            fontSize: 20,
            color: COLORS.inkMuted,
            margin: 0,
            maxWidth: 1560,
            lineHeight: 1.42,
          }}
        >
          Não criamos um sistema paralelo: acoplamos ao armazenamento em nuvem
          oficial para destravar acesso amplo, filtrado e instantâneo.
        </p>
      </div>

      {/* 3-Column Comparison Grid */}
      <div
        style={{
          display: "grid",
          gridTemplateColumns: "1fr 1fr 1.14fr",
          gap: 24,
          alignItems: "stretch",
        }}
      >
        {columns.map((col, idx) => (
          <div
            key={idx}
            style={{
              position: "relative",
              overflow: "hidden",
              background: COLORS.surface,
              border: col.highlight
                ? `1.5px solid ${COLORS.brand}`
                : `1px solid ${COLORS.line}`,
              borderRadius: 14,
              padding: "30px 30px",
              display: "flex",
              flexDirection: "column",
              justifyContent: "space-between",
              boxShadow: col.highlight ? SHADOWS.cardElevated : SHADOWS.card,
              opacity: col.sp,
              transform: `translateY(${interpolate(col.sp, [0, 1], [18, 0])}px)`,
            }}
          >
            {col.highlight && (
              <div
                style={{
                  position: "absolute",
                  top: 0,
                  left: 0,
                  right: 0,
                  height: 4,
                  background: COLORS.brand,
                }}
              />
            )}
            <div>
              <div
                style={{
                  display: "inline-flex",
                  alignItems: "center",
                  gap: 8,
                  fontFamily: FONTS.mono,
                  fontSize: 11.5,
                  fontWeight: 700,
                  letterSpacing: 1.3,
                  color: col.highlight ? COLORS.brand : COLORS.inkMuted,
                  textTransform: "uppercase",
                }}
              >
                <span
                  style={{
                    width: 6,
                    height: 6,
                    borderRadius: 99,
                    background: col.highlight ? COLORS.brand : COLORS.problem,
                  }}
                />
                {col.eyebrow}
              </div>
              <div
                style={{
                  fontFamily: FONTS.display,
                  fontSize: 28,
                  fontWeight: 800,
                  color: COLORS.ink,
                  letterSpacing: -0.7,
                  marginTop: 10,
                  lineHeight: 1.15,
                }}
              >
                {col.title}
              </div>
              <div
                style={{
                  fontSize: 15.5,
                  color: COLORS.inkMuted,
                  marginTop: 5,
                }}
              >
                {col.subtitle}
              </div>
            </div>

            <div
              style={{
                display: "flex",
                flexDirection: "column",
                marginTop: 22,
                borderTop: `1px solid ${COLORS.line}`,
              }}
            >
              {col.points.map((txt, pIdx) => (
                <div
                  key={pIdx}
                  style={{
                    display: "flex",
                    alignItems: "flex-start",
                    gap: 12,
                    padding: "13px 0",
                    borderBottom:
                      pIdx < col.points.length - 1
                        ? `1px solid ${COLORS.line}`
                        : "none",
                  }}
                >
                  <span
                    style={{
                      fontFamily: FONTS.mono,
                      fontSize: 14,
                      fontWeight: 700,
                      color: col.highlight ? COLORS.brand : COLORS.problem,
                      marginTop: 2,
                      flexShrink: 0,
                    }}
                  >
                    {col.highlight ? "✓" : "✕"}
                  </span>
                  <span
                    style={{
                      fontSize: 16.5,
                      color: col.highlight ? COLORS.ink : COLORS.inkMid,
                      fontWeight: col.highlight ? 600 : 400,
                      lineHeight: 1.36,
                    }}
                  >
                    {txt}
                  </span>
                </div>
              ))}
            </div>
          </div>
        ))}
      </div>

      {/* Quiet Editorial Footnote Tags */}
      <div style={{ display: "flex", gap: 14, alignItems: "center" }}>
        {footerItems.map((item, idx) => {
          const sp = spring({
            frame: frame - (305 + idx * 18),
            fps,
            config: { damping: 20, stiffness: 110 },
          });
          return (
            <div
              key={idx}
              style={{
                display: "inline-flex",
                alignItems: "center",
                gap: 8,
                background: COLORS.surface,
                border: `1px solid ${COLORS.line}`,
                borderRadius: 999,
                padding: "7px 16px",
                fontSize: 14,
                fontWeight: 600,
                color: COLORS.inkMid,
                opacity: sp,
                transform: `translateY(${interpolate(sp, [0, 1], [8, 0])}px)`,
              }}
            >
              <span style={{ color: COLORS.brand, fontWeight: 700 }}>✓</span>
              {item}
            </div>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};

/* ============================================================================
 * CENA 3: DEMO REAL 1 — MAPA NACIONAL, ZOOM PROFUNDO GRANULAR, SATÉLITE E INSPETOR
 * ============================================================================ */
export const Scene03DemoMapa: React.FC = () => (
  <VideoBrowserShowcase
    videoSrc="captures/clip1_mapa_zoom.mp4"
    url="proposal.contardi.dev  /  atlas-nacional-27-ufs"
    headline="Ao vivo: 8,45M imóveis, satélite e clique em imóvel vermelho"
    subline="Zoom profundo z10→z14 em Mato Grosso · clique no polígono Nota D revela situação, 98,8% sobreposição e origem oficial"
    callouts={[
      {
        label: "Visão Nacional",
        value: "27 UFs · 8,45M",
        sub: "Bolhas proporcionais cobrindo 840M hectares reais",
        tone: "default",
        delay: 14,
      },
      {
        label: "Zoom Profundo · Satélite",
        value: "85,5 KB · 0,2 ms",
        sub: "Polígonos verdes e vermelhos sobre pivôs, lavouras e matas (-99,98%)",
        tone: "brand",
        delay: 260,
      },
      {
        label: "Clique no Vermelho · Sorriso",
        value: "Nota D · 98,8% ov.",
        sub: "277,8 ha, Ativo c/ sobreposição crítica, GeoID (0 CPF) e link SICAR",
        tone: "problem",
        delay: 550,
      },
    ]}
    steps={[
      { title: "27 bolhas proporcionais (8,45M imóveis)", startSec: 0, endSec: 5.5 },
      { title: "Zoom profundo em MT (z10 → z13 · divisas granulares)", startSec: 5.5, endSec: 12.4 },
      { title: "Satélite + z14: imóveis verdes e vermelhos sobre pivôs", startSec: 12.4, endSec: 18.2 },
      { title: "Clique no vermelho: Nota D, 98,8% sobreposição e link SICAR", startSec: 18.2, endSec: 30 },
    ]}
  />
);

/* ============================================================================
 * CENA 4: DEMO REAL 2 — FILTRO POR DATA + CRÉDITO VERDE SEM CPF
 * ============================================================================ */
export const Scene04DemoCredito: React.FC = () => (
  <VideoBrowserShowcase
    videoSrc="captures/clip2_datas_credito.mp4"
    url="proposal.contardi.dev  /  filtros-e-credito-verde"
    headline="Filtro por data em milissegundos e Crédito Verde sem CPF"
    subline="Recorte 'Desde 2024' antes de baixar + carteira bancária em lote (Nota A → D)"
    callouts={[
      {
        label: "Filtro Pré-Download",
        value: "Desde 2024",
        sub: "Recorta cadastros atualizados em milissegundos no servidor",
        tone: "default",
        delay: 18,
      },
      {
        label: "Carteira Bancária",
        value: "Nota A → Nota D",
        sub: "5 imóveis validados em lote com parecer ambiental explicável",
        tone: "brand",
        delay: 180,
      },
      {
        label: "Privacidade LGPD",
        value: "0 CPFs expostos",
        sub: "Código anônimo do polígono e voo direto para o mapa",
        tone: "default",
        delay: 380,
      },
    ]}
    steps={[
      { title: "Filtro 'Desde 2024' recortando na hora", startSec: 0, endSec: 5.9 },
      { title: "Crédito Verde: mix real de 5 fazendas (A → D)", startSec: 5.9, endSec: 16.0 },
      { title: "Clique em 'Ver no mapa' voando até o imóvel", startSec: 16.0, endSec: 30 },
    ]}
  />
);

/* ============================================================================
 * CENA 5: DEMO REAL 3 — GARGALOS DO CAR + SIMULAÇÃO AO VIVO (POR QUE TRAVAVA)
 * ============================================================================ */
export const Scene05DemoGargalos: React.FC = () => (
  <VideoBrowserShowcase
    videoSrc="captures/clip3_gargalos_infografico.mp4"
    url="proposal.contardi.dev  /  gargalos-e-velocidade"
    headline="Gargalos reais e por que o fluxo atual trava"
    subline="Painel MGI/SFB + corrida ao vivo: 2,16 GB / 30 min vs 115 KB / 0,2 s"
    callouts={[
      {
        label: "Fila Nacional · Gargalo",
        value: "6,27M na fila",
        sub: "De 8.453.552 imóveis · espera média de 7,89 anos (93,6% familiar)",
        tone: "default",
        delay: 14,
      },
      {
        label: "Por que Antes Trava",
        value: "RAM + WFS",
        sub: "Carrega pacote estadual inteiro (byte[]) + GeoServer WFS sem índice",
        tone: "problem",
        delay: 340,
      },
      {
        label: "Com CAR-ZeroLoad",
        value: "115 KB · 0,2 s",
        sub: "Leitura parcial por blocos no S3 — contra 2,16 GB e 30 min",
        tone: "brand",
        delay: 460,
      },
    ]}
    steps={[
      { title: "Gargalos: 8,45M imóveis · 6,27M na fila", startSec: 0, endSec: 9.8 },
      { title: "Corrida ao vivo: 2,16 GB vs 115 KB / 0,2 s", startSec: 9.8, endSec: 19.2 },
      { title: "Arquitetura no site: gargalo vs 4 camadas", startSec: 19.2, endSec: 30 },
    ]}
  />
);

/* ============================================================================
 * CENA 5B: SLIDE A — COMO FUNCIONA HOJE E POR QUE É LENTO (TELA INTEIRA)
 * ============================================================================ */
export const Scene05bHojeGargalo: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const sec = frame / fps;

  const enter = spring({ frame, fps, config: { damping: 22, stiffness: 100 } });
  const footerSp = spring({ frame: frame - 52, fps, config: { damping: 20, stiffness: 105 } });

  const stages = [
    {
      num: "01",
      title: "Pedido simples",
      subtitle: "1 fazenda ou 1 filtro",
      metric: "~115 KB",
      metricDetail: "dado realmente útil",
      delay: 8,
      startSec: 0.0,
      endSec: 3.1,
      alert: false,
      renderDiagram: (active: boolean) => <DiagramOldRequest active={active} />,
    },
    {
      num: "02",
      title: "Pacote + GeoServer",
      subtitle: "CSV/GPKG inteiro · WFS",
      metric: "2,16 GB",
      metricDetail: "sem índice espacial",
      delay: 18,
      startSec: 3.1,
      endSec: 6.4,
      alert: false,
      renderDiagram: (active: boolean) => <DiagramOldMonolithWfs active={active} />,
    },
    {
      num: "03",
      title: "RAM estourando",
      subtitle: "JVM Heap · byte[]",
      metric: "99% RAM",
      metricDetail: "lê 100% na memória",
      delay: 28,
      startSec: 6.4,
      endSec: 9.6,
      alert: false,
      renderDiagram: (active: boolean) => <DiagramOldRamOverflow active={active} />,
    },
    {
      num: "04",
      title: "Espera na ponta",
      subtitle: "Resultado de 1 consulta",
      metric: "~30 min",
      metricDetail: "2,16 GB trafegados",
      delay: 38,
      startSec: 9.6,
      endSec: 25.0,
      alert: true,
      renderDiagram: (active: boolean) => <DiagramOldWaitResult active={active} />,
    },
  ];

  return (
    <AbsoluteFill
      style={{
        padding: "86px 76px 120px",
        fontFamily: FONTS.body,
        display: "flex",
        flexDirection: "column",
        justifyContent: "space-between",
        gap: 20,
      }}
    >
      {/* ZONE 1: Clean Editorial Header */}
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          gap: 24,
          opacity: enter,
          transform: `translateY(${interpolate(enter, [0, 1], [10, 0])}px)`,
        }}
      >
        <div>
          <Eyebrow
            text="DIAGNÓSTICO DO FLUXO ATUAL · AUDITORIA RER-DSP"
            dotColor="#B91C1C"
          />
          <h2
            style={{
              fontFamily: FONTS.display,
              fontSize: 44,
              fontWeight: 800,
              color: COLORS.ink,
              margin: "8px 0 0",
              letterSpacing: -1.3,
              lineHeight: 1.06,
            }}
          >
            Como funciona hoje e{" "}
            <span style={{ color: "#B91C1C" }}>por que é lento</span>
          </h2>
        </div>

        {/* High-Contrast Bottleneck Summary Pill */}
        <div
          style={{
            display: "inline-flex",
            alignItems: "center",
            gap: 12,
            background: "#FEF2F2",
            border: "1.5px solid rgba(185, 28, 28, 0.30)",
            borderRadius: 999,
            padding: "10px 22px",
            boxShadow: SHADOWS.card,
            fontFamily: FONTS.mono,
            fontSize: 14.5,
            fontWeight: 700,
            color: "#B91C1C",
          }}
        >
          <span style={{ width: 8, height: 8, borderRadius: 99, background: "#B91C1C" }} />
          1 consulta → 2,16 GB · ~30 min
        </div>
      </div>

      {/* ZONE 2: Full-Height 4 Illustrated Bottleneck Cards */}
      <div
        style={{
          flex: 1,
          display: "grid",
          gridTemplateColumns: "1fr 34px 1fr 34px 1fr 34px 1fr",
          alignItems: "stretch",
          gap: 8,
          minHeight: 0,
        }}
      >
        {stages.map((stage, idx) => {
          const sp = spring({
            frame: frame - stage.delay,
            fps,
            config: { damping: 20, stiffness: 105 },
          });
          const isActive = sec >= stage.startSec && sec < stage.endSec;
          const isDone = sec >= stage.endSec;
          return (
            <React.Fragment key={stage.num}>
              <div
                style={{
                  position: "relative",
                  overflow: "hidden",
                  background: COLORS.surface,
                  border:
                    isActive || stage.alert
                      ? "2px solid #B91C1C"
                      : isDone
                      ? "1.5px solid rgba(185, 28, 28, 0.36)"
                      : `1px solid ${COLORS.lineStrong}`,
                  borderRadius: 16,
                  padding: "18px 18px 16px",
                  display: "flex",
                  flexDirection: "column",
                  justifyContent: "space-between",
                  gap: 12,
                  boxShadow: isActive ? SHADOWS.cardElevated : SHADOWS.card,
                  opacity: sp,
                  transform: `translateY(${interpolate(sp, [0, 1], [14, 0]) + (isActive ? -3 : 0)}px)`,
                }}
              >
                {/* Top slim crimson accent hairline */}
                <div
                  style={{
                    position: "absolute",
                    top: 0,
                    left: 0,
                    right: 0,
                    height: isActive || stage.alert ? 4 : 3,
                    background: isActive || isDone || stage.alert ? "#B91C1C" : "#FCA5A5",
                  }}
                />

                {/* Card Header */}
                <div
                  style={{
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "space-between",
                    gap: 10,
                    paddingTop: 2,
                  }}
                >
                  <div>
                    <div
                      style={{
                        fontFamily: FONTS.display,
                        fontSize: 25,
                        fontWeight: 800,
                        color: stage.alert ? "#B91C1C" : COLORS.ink,
                        letterSpacing: -0.6,
                        lineHeight: 1.08,
                      }}
                    >
                      {stage.title}
                    </div>
                    <div
                      style={{
                        fontSize: 14.5,
                        fontWeight: 600,
                        color: "#64748B",
                        marginTop: 3,
                      }}
                    >
                      {stage.subtitle}
                    </div>
                  </div>

                  <div
                    style={{
                      width: 34,
                      height: 34,
                      borderRadius: 9,
                      flexShrink: 0,
                      display: "flex",
                      alignItems: "center",
                      justifyContent: "center",
                      fontFamily: FONTS.mono,
                      fontSize: 13.5,
                      fontWeight: 700,
                      background: isActive || stage.alert ? "#B91C1C" : "#FEE2E2",
                      color: isActive || stage.alert ? "#FFFFFF" : "#B91C1C",
                    }}
                  >
                    {stage.num}
                  </div>
                </div>

                {/* Large Bespoke SVG Illustration Canvas */}
                <div
                  style={{
                    flex: 1,
                    background: "#FDF8F8",
                    border: "1px solid rgba(185, 28, 28, 0.14)",
                    borderRadius: 12,
                    padding: "4px 4px",
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "center",
                    minHeight: 0,
                  }}
                >
                  {stage.renderDiagram(isActive)}
                </div>

                {/* Compact Bottom Metric Strip */}
                <div
                  style={{
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "space-between",
                    gap: 8,
                    background: isActive || stage.alert ? "#FEE2E2" : "#FEF2F2",
                    border:
                      isActive || stage.alert
                        ? "1px solid #FCA5A5"
                        : "1px solid rgba(185, 28, 28, 0.16)",
                    borderRadius: 10,
                    padding: "10px 14px",
                  }}
                >
                  <span
                    style={{
                      fontFamily: FONTS.mono,
                      fontVariantNumeric: "tabular-nums",
                      fontSize: 16.5,
                      fontWeight: 700,
                      color: "#B91C1C",
                    }}
                  >
                    {stage.metric}
                  </span>
                  <span
                    style={{
                      fontSize: 13,
                      fontWeight: 600,
                      color: "#334155",
                    }}
                  >
                    {stage.metricDetail}
                  </span>
                </div>
              </div>

              {idx < stages.length - 1 && (
                <div
                  style={{
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "center",
                  }}
                >
                  <PipelineArrow red />
                </div>
              )}
            </React.Fragment>
          );
        })}
      </div>

      {/* ZONE 3: Clean 1-Line Footer */}
      <div
        style={{
          background: COLORS.surface,
          border: "1px solid rgba(185, 28, 28, 0.24)",
          borderRadius: 10,
          padding: "11px 24px",
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          gap: 18,
          fontFamily: FONTS.mono,
          fontSize: 13.5,
          fontWeight: 600,
          color: COLORS.inkMid,
          opacity: footerSp,
          transform: `translateY(${interpolate(footerSp, [0, 1], [6, 0])}px)`,
        }}
      >
        <span style={{ display: "inline-flex", alignItems: "center", gap: 8 }}>
          <span style={{ width: 7, height: 7, borderRadius: 99, background: "#B91C1C" }} />
          <strong style={{ color: "#B91C1C" }}>Raiz do gargalo:</strong> sem fatiamento colunar
        </span>
        <span style={{ color: COLORS.lineStrong }}>·</span>
        <span>sem índice espacial BBOX</span>
        <span style={{ color: COLORS.lineStrong }}>·</span>
        <span>
          <strong style={{ color: COLORS.ink }}>100% do estado</strong> carregado por consulta
        </span>
      </div>
    </AbsoluteFill>
  );
};

/* ============================================================================
 * CENA 5C: SLIDE B — NOSSA ARQUITETURA: 4 CAMADAS SOBRE O S3 OFICIAL (TELA INTEIRA)
 * ============================================================================ */
export const Scene05cArquiteturaSolucao: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const sec = frame / fps;

  const enter = spring({ frame, fps, config: { damping: 22, stiffness: 100 } });
  const footerSp = spring({ frame: frame - 58, fps, config: { damping: 20, stiffness: 105 } });

  const stages = [
    {
      num: "01",
      title: "Bucket S3",
      subtitle: "27 UFs particionadas",
      metric: "27 partições",
      metricDetail: "ignora 26 estados",
      delay: 8,
      startSec: 0.0,
      endSec: 4.0,
      renderDiagram: (active: boolean) => <DiagramBucketS3 active={active} />,
    },
    {
      num: "02",
      title: "GeoParquet",
      subtitle: "Colunar ZSTD",
      metric: "14,6 → 3,4 GB",
      metricDetail: "lê só colunas úteis",
      delay: 18,
      startSec: 4.0,
      endSec: 8.2,
      renderDiagram: (active: boolean) => <DiagramGeoParquet active={active} />,
    },
    {
      num: "03",
      title: "BBOX + Range",
      subtitle: "Zoom granular duplo",
      metric: "Pula 99,99%",
      metricDetail: "pinça só 115 KB",
      delay: 28,
      startSec: 8.2,
      endSec: 12.8,
      renderDiagram: (active: boolean) => <DiagramBboxRange active={active} />,
    },
    {
      num: "04",
      title: "DuckDB + Cache",
      subtitle: "Motor vetorial → Saída",
      metric: "0,2 s · 0 CPF",
      metricDetail: "40 acessos em 0,8 s",
      delay: 38,
      startSec: 12.8,
      endSec: 30.0,
      renderDiagram: (active: boolean) => <DiagramDuckDbOutput active={active} />,
    },
  ];

  return (
    <AbsoluteFill
      style={{
        padding: "86px 76px 120px",
        fontFamily: FONTS.body,
        display: "flex",
        flexDirection: "column",
        justifyContent: "space-between",
        gap: 20,
      }}
    >
      {/* ZONE 1: Clean Editorial Header */}
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          gap: 24,
          opacity: enter,
          transform: `translateY(${interpolate(enter, [0, 1], [10, 0])}px)`,
        }}
      >
        <div>
          <Eyebrow
            text="ARQUITETURA CAR-ZEROLOAD · DO BUCKET S3 À TELA EM 0,2 SEGUNDOS"
            dotColor={COLORS.brand}
          />
          <h2
            style={{
              fontFamily: FONTS.display,
              fontSize: 44,
              fontWeight: 800,
              color: COLORS.ink,
              margin: "8px 0 0",
              letterSpacing: -1.3,
              lineHeight: 1.06,
            }}
          >
            Nossa arquitetura:{" "}
            <span style={{ color: COLORS.brand }}>4 camadas sobre o S3 oficial</span>
          </h2>
        </div>

        {/* Crisp Performance Contrast Pill */}
        <div
          style={{
            display: "inline-flex",
            alignItems: "center",
            gap: 12,
            background: COLORS.surface,
            border: `1.5px solid ${COLORS.brandLine}`,
            borderRadius: 999,
            padding: "10px 22px",
            boxShadow: SHADOWS.card,
            fontFamily: FONTS.mono,
            fontSize: 14.5,
            fontWeight: 700,
          }}
        >
          <span style={{ display: "inline-flex", alignItems: "center", gap: 6, color: "#B91C1C" }}>
            <span style={{ width: 7, height: 7, borderRadius: 99, background: "#B91C1C" }} />
            2,16 GB · 30 min
          </span>
          <span style={{ color: "#94A3B8" }}>→</span>
          <span style={{ display: "inline-flex", alignItems: "center", gap: 6, color: COLORS.brand }}>
            <span style={{ width: 7, height: 7, borderRadius: 99, background: COLORS.brand }} />
            115 KB · 0,2 s
          </span>
        </div>
      </div>

      {/* ZONE 2: Full-Height Spacious 4 Illustrated Solution Cards */}
      <div
        style={{
          flex: 1,
          display: "grid",
          gridTemplateColumns: "1fr 34px 1fr 34px 1fr 34px 1fr",
          alignItems: "stretch",
          gap: 8,
          minHeight: 0,
        }}
      >
        {stages.map((stage, idx) => {
          const sp = spring({
            frame: frame - stage.delay,
            fps,
            config: { damping: 20, stiffness: 105 },
          });
          const isActive = sec >= stage.startSec && sec < stage.endSec;
          const isDone = sec >= stage.endSec;
          return (
            <React.Fragment key={stage.num}>
              <div
                style={{
                  position: "relative",
                  overflow: "hidden",
                  background: COLORS.surface,
                  border: isActive
                    ? `2px solid ${COLORS.brand}`
                    : isDone
                    ? "1.5px solid rgba(22, 101, 52, 0.35)"
                    : `1px solid ${COLORS.lineStrong}`,
                  borderRadius: 16,
                  padding: "18px 18px 16px",
                  display: "flex",
                  flexDirection: "column",
                  justifyContent: "space-between",
                  gap: 12,
                  boxShadow: isActive ? SHADOWS.cardElevated : SHADOWS.card,
                  opacity: sp,
                  transform: `translateY(${interpolate(sp, [0, 1], [14, 0]) + (isActive ? -3 : 0)}px)`,
                }}
              >
                {/* Top slim forest-green accent hairline */}
                <div
                  style={{
                    position: "absolute",
                    top: 0,
                    left: 0,
                    right: 0,
                    height: isActive ? 4 : 3,
                    background: isActive || isDone ? COLORS.brand : "#BBF7D0",
                  }}
                />

                {/* Card Header */}
                <div
                  style={{
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "space-between",
                    gap: 10,
                    paddingTop: 2,
                  }}
                >
                  <div>
                    <div
                      style={{
                        fontFamily: FONTS.display,
                        fontSize: 25,
                        fontWeight: 800,
                        color: COLORS.ink,
                        letterSpacing: -0.6,
                        lineHeight: 1.08,
                      }}
                    >
                      {stage.title}
                    </div>
                    <div
                      style={{
                        fontSize: 14.5,
                        fontWeight: 600,
                        color: "#64748B",
                        marginTop: 3,
                      }}
                    >
                      {stage.subtitle}
                    </div>
                  </div>

                  <div
                    style={{
                      width: 34,
                      height: 34,
                      borderRadius: 9,
                      flexShrink: 0,
                      display: "flex",
                      alignItems: "center",
                      justifyContent: "center",
                      fontFamily: FONTS.mono,
                      fontSize: 13.5,
                      fontWeight: 700,
                      background: isActive ? COLORS.brand : "#DCFCE7",
                      color: isActive ? "#FFFFFF" : COLORS.brand,
                    }}
                  >
                    {stage.num}
                  </div>
                </div>

                {/* Large Bespoke SVG Illustration Canvas (now taller & roomier!) */}
                <div
                  style={{
                    flex: 1,
                    background: "#F7FAF7",
                    border: "1px solid #E4E9E3",
                    borderRadius: 12,
                    padding: "4px 4px",
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "center",
                    minHeight: 0,
                  }}
                >
                  {stage.renderDiagram(isActive)}
                </div>

                {/* Compact Bottom Metric Strip */}
                <div
                  style={{
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "space-between",
                    gap: 8,
                    background: isActive ? "#DCFCE7" : "#F0F4EF",
                    border: isActive
                      ? "1px solid #86EFAC"
                      : "1px solid #E4E9E3",
                    borderRadius: 10,
                    padding: "10px 14px",
                  }}
                >
                  <span
                    style={{
                      fontFamily: FONTS.mono,
                      fontVariantNumeric: "tabular-nums",
                      fontSize: 16.5,
                      fontWeight: 700,
                      color: COLORS.brand,
                    }}
                  >
                    {stage.metric}
                  </span>
                  <span
                    style={{
                      fontSize: 13,
                      fontWeight: 600,
                      color: "#334155",
                    }}
                  >
                    {stage.metricDetail}
                  </span>
                </div>
              </div>

              {idx < stages.length - 1 && (
                <div
                  style={{
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "center",
                  }}
                >
                  <PipelineArrow lit={sec >= stage.startSec || frame > stage.delay + 12} />
                </div>
              )}
            </React.Fragment>
          );
        })}
      </div>

      {/* ZONE 3: Clean 1-Line Editorial Footer */}
      <div
        style={{
          background: COLORS.surface,
          border: `1px solid ${COLORS.lineStrong}`,
          borderRadius: 10,
          padding: "11px 24px",
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          gap: 18,
          fontFamily: FONTS.mono,
          fontSize: 13.5,
          fontWeight: 600,
          color: COLORS.inkMid,
          opacity: footerSp,
          transform: `translateY(${interpolate(footerSp, [0, 1], [6, 0])}px)`,
        }}
      >
        <span style={{ display: "inline-flex", alignItems: "center", gap: 8 }}>
          <span style={{ width: 7, height: 7, borderRadius: 99, background: COLORS.brand }} />
          <strong style={{ color: COLORS.ink }}>Plugável</strong> no SeaweedFS S3 oficial
        </span>
        <span style={{ color: COLORS.lineStrong }}>·</span>
        <span>GPL-3.0</span>
        <span style={{ color: COLORS.lineStrong }}>·</span>
        <span>
          <strong style={{ color: COLORS.brand }}>8,45 milhões</strong> de imóveis (27 UFs)
        </span>
      </div>
    </AbsoluteFill>
  );
};

/* ============================================================================
 * CENA 6: BENCHMARKS NA ESCALA BRASIL (LIGHT PAPER #F6F8F5)
 * ============================================================================ */
export const Scene06Benchmarks: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const enter = spring({ frame, fps, config: { damping: 22, stiffness: 100 } });

  const rows = [
    {
      name: "Consulta em Minas Gerais",
      meta: "1,17M imóveis",
      oldV: "2,16 GB · 30,6 min",
      newV: "115 KB · 232 ms",
      save: "-99,99%",
      spd: "7.905×",
      d: 48,
    },
    {
      name: "Busca por ponto em Mato Grosso",
      meta: "217 mil imóveis",
      oldV: "402 MB · 5,7 min",
      newV: "14,8 KB · 61 ms",
      save: "-99,996%",
      spd: "5.568×",
      d: 295,
    },
    {
      name: "Carteira bancária nacional",
      meta: "50 fazendas · 0 CPF",
      oldV: "2,60 GB · 36,9 min",
      newV: "37,5 KB · 240 ms",
      save: "-99,999%",
      spd: "9.197×",
      d: 415,
    },
    {
      name: "Exportação pré-filtrada na Amazônia",
      meta: "Amapá · ≤ 4 módulos fiscais",
      oldV: "32,6 MB · 27,8 s",
      newV: "64 KB · 25 ms",
      save: "-99,80%",
      spd: "1.092×",
      d: 510,
    },
  ];

  const cardBrazil = spring({
    frame: frame - 610,
    fps,
    config: { damping: 18, stiffness: 110 },
  });

  return (
    <AbsoluteFill
      style={{
        padding: "92px 72px 128px",
        fontFamily: FONTS.body,
        display: "flex",
        flexDirection: "column",
        justifyContent: "space-between",
      }}
    >
      {/* Header Row + Two Minimal KPI Tiles */}
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "flex-end",
          gap: 32,
          opacity: enter,
          transform: `translateY(${interpolate(enter, [0, 1], [12, 0])}px)`,
        }}
      >
        <div>
          <Eyebrow text="BENCHMARKS REAIS NA ESCALA BRASIL · 27 ESTADOS · 8.453.552 IMÓVEIS" />
          <h2
            style={{
              fontFamily: FONTS.display,
              fontSize: 50,
              fontWeight: 800,
              color: COLORS.ink,
              margin: "12px 0 8px",
              letterSpacing: -1.4,
              lineHeight: 1.08,
            }}
          >
            Salto comprovado:{" "}
            <span style={{ color: COLORS.brand }}>até 9.200× mais rápido</span>
          </h2>
          <p
            style={{
              fontSize: 19,
              color: COLORS.inkMuted,
              margin: 0,
              lineHeight: 1.4,
            }}
          >
            Comparativo direto entre o download tradicional por estado e consultas filtradas no CAR-ZeroLoad.
          </p>
        </div>

        <div style={{ display: "flex", gap: 16 }}>
          <div
            style={{
              background: COLORS.surface,
              border: `1px solid ${COLORS.line}`,
              borderRadius: 12,
              padding: "14px 22px",
              textAlign: "right",
              boxShadow: SHADOWS.card,
            }}
          >
            <div
              style={{
                fontFamily: FONTS.mono,
                fontSize: 11,
                color: COLORS.inkMuted,
                fontWeight: 600,
                letterSpacing: 1.1,
              }}
            >
              40 ACESSOS SIMULTÂNEOS
            </div>
            <div
              style={{
                fontFamily: FONTS.mono,
                fontVariantNumeric: "tabular-nums",
                fontSize: 30,
                fontWeight: 700,
                color: COLORS.ink,
                marginTop: 3,
              }}
            >
              801 ms
            </div>
          </div>

          <div
            style={{
              background:
                cardBrazil > 0.15 ? COLORS.brandTint : COLORS.surface,
              border: `1.5px solid ${
                cardBrazil > 0.15 ? COLORS.brand : COLORS.line
              }`,
              borderRadius: 12,
              padding: "14px 24px",
              textAlign: "right",
              boxShadow: SHADOWS.card,
              transform: `scale(${interpolate(cardBrazil, [0, 1], [0.98, 1.02])})`,
            }}
          >
            <div
              style={{
                fontFamily: FONTS.mono,
                fontSize: 11,
                color: COLORS.brand,
                fontWeight: 700,
                letterSpacing: 1.1,
              }}
            >
              TODO O BRASIL (27 UFs)
            </div>
            <div
              style={{
                fontFamily: FONTS.mono,
                fontVariantNumeric: "tabular-nums",
                fontSize: 30,
                fontWeight: 700,
                color: COLORS.brand,
                marginTop: 3,
              }}
            >
              3,4 GB
            </div>
          </div>
        </div>
      </div>

      {/* Institutional Editorial Comparison Plate */}
      <div
        style={{
          background: COLORS.surface,
          border: `1px solid ${COLORS.line}`,
          borderRadius: 14,
          boxShadow: SHADOWS.card,
          overflow: "hidden",
        }}
      >
        {/* Table Column Headers */}
        <div
          style={{
            background: COLORS.surfaceTint,
            borderBottom: `1px solid ${COLORS.line}`,
            padding: "15px 30px",
            display: "grid",
            gridTemplateColumns: "1.85fr 1.15fr 1.15fr 0.72fr 0.68fr",
            gap: 20,
            fontFamily: FONTS.mono,
            fontSize: 11.5,
            fontWeight: 600,
            letterSpacing: 1.2,
            textTransform: "uppercase",
            color: COLORS.inkMuted,
          }}
        >
          <div>Cenário testado</div>
          <div style={{ display: "flex", alignItems: "center", gap: 7 }}>
            <span
              style={{
                width: 6,
                height: 6,
                borderRadius: 99,
                background: COLORS.problem,
              }}
            />
            Fluxo atual
          </div>
          <div style={{ display: "flex", alignItems: "center", gap: 7, color: COLORS.brand }}>
            <span
              style={{
                width: 6,
                height: 6,
                borderRadius: 99,
                background: COLORS.brand,
              }}
            />
            CAR-ZeroLoad
          </div>
          <div style={{ textAlign: "right" }}>Tráfego</div>
          <div style={{ textAlign: "right" }}>Ganho</div>
        </div>

        {/* Rows */}
        {rows.map((r, i) => {
          const sp = spring({
            frame: frame - r.d,
            fps,
            config: { damping: 20, stiffness: 105 },
          });
          const barW = interpolate(sp, [0, 1], [0, 100]);
          return (
            <div
              key={i}
              style={{
                padding: "31px 32px",
                borderBottom:
                  i < rows.length - 1 ? `1px solid ${COLORS.line}` : "none",
                display: "grid",
                gridTemplateColumns: "1.85fr 1.15fr 1.15fr 0.72fr 0.68fr",
                alignItems: "center",
                gap: 20,
                opacity: sp,
                transform: `translateY(${interpolate(sp, [0, 1], [12, 0])}px)`,
              }}
            >
              <div>
                <div
                  style={{
                    fontFamily: FONTS.display,
                    fontSize: 21,
                    fontWeight: 700,
                    color: COLORS.ink,
                    letterSpacing: -0.4,
                  }}
                >
                  {r.name}
                </div>
                <div
                  style={{
                    fontSize: 14,
                    color: COLORS.inkMuted,
                    marginTop: 3,
                  }}
                >
                  {r.meta}
                </div>
              </div>

              {/* Fluxo atual (restrained matte carmine micro-bar) */}
              <div>
                <div
                  style={{
                    fontFamily: FONTS.mono,
                    fontVariantNumeric: "tabular-nums",
                    fontSize: 17.5,
                    fontWeight: 600,
                    color: COLORS.inkMid,
                  }}
                >
                  {r.oldV}
                </div>
                <div
                  style={{
                    height: 4,
                    width: "100%",
                    background: COLORS.surfaceTint,
                    borderRadius: 2,
                    marginTop: 8,
                    overflow: "hidden",
                  }}
                >
                  <div
                    style={{
                      height: "100%",
                      width: `${barW}%`,
                      background: COLORS.problem,
                      opacity: 0.72,
                    }}
                  />
                </div>
              </div>

              {/* CAR-ZeroLoad (single brand forest green) */}
              <div>
                <div
                  style={{
                    fontFamily: FONTS.mono,
                    fontVariantNumeric: "tabular-nums",
                    fontSize: 19,
                    fontWeight: 700,
                    color: COLORS.brand,
                  }}
                >
                  {r.newV}
                </div>
                <div
                  style={{
                    height: 4,
                    width: "100%",
                    background: COLORS.surfaceTint,
                    borderRadius: 2,
                    marginTop: 8,
                    overflow: "hidden",
                  }}
                >
                  <div
                    style={{
                      height: "100%",
                      width: `${Math.max(3, barW * 0.04)}%`,
                      background: COLORS.brand,
                    }}
                  />
                </div>
              </div>

              {/* Redução */}
              <div
                style={{
                  fontFamily: FONTS.mono,
                  fontVariantNumeric: "tabular-nums",
                  fontSize: 22,
                  fontWeight: 700,
                  color: COLORS.ink,
                  textAlign: "right",
                }}
              >
                {r.save}
              </div>

              {/* Aceleração */}
              <div
                style={{
                  fontFamily: FONTS.mono,
                  fontVariantNumeric: "tabular-nums",
                  fontSize: 25,
                  fontWeight: 700,
                  color: COLORS.brand,
                  textAlign: "right",
                }}
              >
                {r.spd}
              </div>
            </div>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};

/* ============================================================================
 * CENA 7: ENCERRAMENTO EDITORIAL ESCURO (#0D1B16) — BEM PÚBLICO DIGITAL
 * ============================================================================ */
export const Scene07Escala: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const s0 = spring({ frame, fps, config: { damping: 22, stiffness: 95 } });
  const ctaSp = spring({ frame: frame - 64, fps, config: { damping: 20, stiffness: 100 } });

  const pillars = [
    {
      eyebrow: "NO AR HOJE",
      title: "Brasil Inteiro · 27 Estados",
      desc: "8,45M imóveis reais e 840M de hectares acessíveis em 3,4 GB no total.",
      delay: 16,
    },
    {
      eyebrow: "INTEGRAÇÃO LIMPA",
      title: "Plug-and-Play no Governo",
      desc: "Acopla direto à nuvem oficial sem substituir os sistemas existentes.",
      delay: 32,
    },
    {
      eyebrow: "IMPACTO GLOBAL",
      title: "Bem Público Digital",
      desc: "100% código aberto GPL-3.0, pronto para outros países tropicais.",
      delay: 48,
    },
  ];

  return (
    <AbsoluteFill
      style={{
        background: COLORS.darkBg,
        padding: "106px 96px 132px",
        fontFamily: FONTS.body,
        justifyContent: "space-between",
        alignItems: "center",
        textAlign: "center",
      }}
    >
      <TopographicWatermark align="center" />

      {/* Centered Editorial Lockup */}
      <div
        style={{
          position: "relative",
          zIndex: 2,
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          opacity: s0,
          transform: `translateY(${interpolate(s0, [0, 1], [16, 0])}px)`,
        }}
      >
        <Eyebrow
          text="100% CÓDIGO ABERTO GPL-3.0 · GRATUITO · PRIVACIDADE LGPD"
          dark
        />

        <div
          style={{
            display: "flex",
            alignItems: "center",
            gap: 20,
            marginTop: 22,
          }}
        >
          <BrandMark size={58} dark />
          <h1
            style={{
              fontFamily: FONTS.display,
              fontSize: 68,
              fontWeight: 800,
              color: COLORS.chalk,
              margin: 0,
              letterSpacing: -1.8,
              lineHeight: 1.04,
            }}
          >
            CAR-ZeroLoad
          </h1>
        </div>

        <p
          style={{
            fontSize: 23,
            color: COLORS.chalkMuted,
            margin: "18px 0 0",
            maxWidth: 1180,
            lineHeight: 1.44,
          }}
        >
          Velocidade, transparência e privacidade para os{" "}
          <strong style={{ color: COLORS.chalk, fontWeight: 600 }}>
            8,45 milhões de imóveis
          </strong>{" "}
          do Brasil.
        </p>
      </div>

      {/* 3 Monochromatic Architectural Pillars */}
      <div
        style={{
          position: "relative",
          zIndex: 2,
          display: "grid",
          gridTemplateColumns: "repeat(3, 1fr)",
          gap: 28,
          width: "100%",
        }}
      >
        {pillars.map((p, i) => {
          const sp = spring({
            frame: frame - p.delay,
            fps,
            config: { damping: 20, stiffness: 105 },
          });
          return (
            <div
              key={i}
              style={{
                background: COLORS.darkSurface,
                border: `1px solid ${COLORS.darkLine}`,
                borderRadius: 14,
                padding: "30px 32px",
                textAlign: "left",
                opacity: sp,
                transform: `translateY(${interpolate(sp, [0, 1], [16, 0])}px)`,
              }}
            >
              <Eyebrow text={p.eyebrow} dark />
              <div
                style={{
                  fontFamily: FONTS.display,
                  fontSize: 27,
                  fontWeight: 700,
                  color: COLORS.chalk,
                  letterSpacing: -0.6,
                  marginTop: 12,
                }}
              >
                {p.title}
              </div>
              <div
                style={{
                  fontSize: 17,
                  color: COLORS.chalkMuted,
                  marginTop: 10,
                  lineHeight: 1.45,
                }}
              >
                {p.desc}
              </div>
            </div>
          );
        })}
      </div>

      {/* Crisp Editorial Closing Bar */}
      <div
        style={{
          position: "relative",
          zIndex: 2,
          display: "inline-flex",
          alignItems: "center",
          gap: 18,
          background: COLORS.chalk,
          color: COLORS.ink,
          borderRadius: 999,
          padding: "16px 38px",
          fontSize: 20,
          fontWeight: 600,
          opacity: ctaSp,
          transform: `translateY(${interpolate(ctaSp, [0, 1], [12, 0])}px)`,
        }}
      >
        <span>Teste ao vivo agora</span>
        <span style={{ color: COLORS.lineStrong }}>|</span>
        <span
          style={{
            fontFamily: FONTS.mono,
            fontWeight: 700,
            color: COLORS.brand,
          }}
        >
          https://proposal.contardi.dev
        </span>
        <span style={{ color: COLORS.lineStrong }}>|</span>
        <span style={{ color: COLORS.inkMuted, fontSize: 17 }}>
          InovaCAR Desafio 3
        </span>
      </div>
    </AbsoluteFill>
  );
};
