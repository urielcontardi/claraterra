import React, { useEffect, useState } from "react";
import {
  AbsoluteFill,
  Audio,
  OffthreadVideo,
  Sequence,
  continueRender,
  delayRender,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import timeline from "../public/timeline_pitch.json";
import {
  BrandMark,
  COLORS,
  CartographicHairlines,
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

const PITCH_DARK_SCENES = new Set(["P01_abertura", "P07_escala_tco_cta"]);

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

interface ClipSegment {
  videoSrc: string;
  url: string;
  startFrame: number;
  durationFrames: number;
  startFrom?: number;
  playbackRate?: number;
}

const MultiClipBrowserShowcase: React.FC<{
  segments: ClipSegment[];
  headline: string;
  subline: string;
  callouts: CalloutItem[];
  steps: StepCue[];
}> = ({ segments, headline, subline, callouts, steps }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const sec = frame / fps;
  const enter = spring({ frame, fps, config: { damping: 22, stiffness: 100 } });
  const liveDotOpacity = 0.45 + 0.55 * (0.5 + 0.5 * Math.sin(frame / 10));

  const activeSeg =
    segments.find(
      (s) => frame >= s.startFrame && frame < s.startFrame + s.durationFrames
    ) || segments[segments.length - 1];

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
          marginBottom: 14,
          opacity: enter,
          transform: `translateY(${interpolate(enter, [0, 1], [12, 0])}px)`,
        }}
      >
        <h2
          style={{
            margin: 0,
            fontFamily: FONTS.display,
            fontSize: 33,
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
            fontSize: 15,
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
          {/* Thin minimalist top chrome bar */}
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
            <div style={{ width: 8, height: 8, borderRadius: 99, background: COLORS.lineStrong }} />
            <div style={{ width: 8, height: 8, borderRadius: 99, background: COLORS.lineStrong }} />
            <div style={{ width: 8, height: 8, borderRadius: 99, background: COLORS.lineStrong }} />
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
              {activeSeg.url}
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
              SISTEMA REAL AO VIVO
            </div>
          </div>

          {/* 16:9 Recorded Demo Clips */}
          <div
            style={{
              width: 1360,
              height: 765,
              position: "relative",
              background: COLORS.darkBg,
            }}
          >
            {segments.map((seg, idx) => (
              <Sequence
                key={idx}
                from={seg.startFrame}
                durationInFrames={seg.durationFrames}
              >
                <OffthreadVideo
                  src={staticFile(seg.videoSrc)}
                  startFrom={seg.startFrom ?? 0}
                  playbackRate={seg.playbackRate ?? 1}
                  muted
                  style={{
                    width: "100%",
                    height: "100%",
                    objectFit: "cover",
                  }}
                />
              </Sequence>
            ))}
          </div>
        </div>

        {/* Right Editorial Rail */}
        <div
          style={{
            flex: 1,
            display: "flex",
            flexDirection: "column",
            justifyContent: "space-between",
            gap: 14,
          }}
        >
          <div style={{ display: "flex", flexDirection: "column", gap: 13 }}>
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
                      : isProblem
                      ? "3px solid #B91C1C"
                      : `1px solid ${COLORS.line}`,
                    borderRadius: 12,
                    padding: "16px 19px",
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
                      letterSpacing: 1.1,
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
                          background: "#B91C1C",
                        }}
                      />
                    )}
                    {c.label}
                  </div>
                  <div
                    style={{
                      fontFamily: FONTS.mono,
                      fontVariantNumeric: "tabular-nums",
                      fontSize: 25,
                      fontWeight: 700,
                      color: isBrand ? COLORS.brand : isProblem ? "#B91C1C" : COLORS.ink,
                      letterSpacing: -0.6,
                      marginTop: 5,
                      lineHeight: 1.15,
                    }}
                  >
                    {c.value}
                  </div>
                  <div
                    style={{
                      fontSize: 13.2,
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

          <div
            style={{
              background: COLORS.surface,
              border: `1px solid ${COLORS.line}`,
              borderRadius: 12,
              padding: "15px 18px",
              boxShadow: SHADOWS.card,
              display: "flex",
              flexDirection: "column",
              gap: 8,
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
                    gap: 10,
                    padding: "7px 10px",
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
                      fontSize: 13.2,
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
 * P01: ABERTURA EDITORIAL ESCURA (#0D1B16) — ESCALA NACIONAL
 * ============================================================================ */
const SceneP01Abertura: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const s0 = spring({ frame, fps, config: { damping: 22, stiffness: 95 } });
  const imoveis = Math.min(
    8.45,
    interpolate(frame, [8, 52], [0, 8.45], { extrapolateRight: "clamp" })
  );
  const hectares = Math.min(
    840.6,
    interpolate(frame, [14, 62], [0, 840.6], { extrapolateRight: "clamp" })
  );

  const metrics = [
    {
      eyebrow: "ESCALA NACIONAL · 27 UFs",
      val: `${imoveis.toFixed(2).replace(".", ",")}M`,
      lbl: "Imóveis rurais integrados",
      sub: "8.453.552 polígonos reais em 3,40 GiB GeoParquet ZSTD",
      delay: 10,
    },
    {
      eyebrow: "TERRITÓRIO MONITORADO",
      val: `${hectares.toFixed(1).replace(".", ",")}M ha`,
      lbl: "Área cadastrada nos 27 estados",
      sub: "Base pública SICAR organizada para recorte espacial em ms",
      delay: 26,
    },
    {
      eyebrow: "INOVACAR · DESAFIO 3",
      val: "CAR-ZeroLoad",
      lbl: "Consulta seletiva, aberta e em ms",
      sub: "GPL-3.0 · leitura parcial read-only sobre SeaweedFS S3",
      delay: 42,
    },
  ];

  return (
    <AbsoluteFill
      style={{
        background: COLORS.darkBg,
        padding: "110px 96px 136px",
        fontFamily: FONTS.body,
        justifyContent: "space-between",
      }}
    >
      <TopographicWatermark align="right" />

      <div
        style={{
          position: "relative",
          zIndex: 2,
          opacity: s0,
          transform: `translateY(${interpolate(s0, [0, 1], [18, 0])}px)`,
        }}
      >
        <Eyebrow text="INOVACAR · CICLO 1 · FASE 1 · DESAFIO 3" dark />
        <div style={{ display: "flex", alignItems: "center", gap: 18, marginTop: 22 }}>
          <BrandMark size={52} dark />
          <span
            style={{
              fontFamily: FONTS.display,
              fontSize: 34,
              fontWeight: 800,
              color: COLORS.sage,
              letterSpacing: -0.9,
            }}
          >
            CAR-ZeroLoad
          </span>
        </div>

        <h1
          style={{
            fontFamily: FONTS.display,
            fontSize: 62,
            fontWeight: 800,
            color: COLORS.chalk,
            margin: "18px 0 20px",
            lineHeight: 1.07,
            letterSpacing: -1.6,
            maxWidth: 1620,
          }}
        >
          8,45 milhões de imóveis rurais —
          <br />
          consulta <span style={{ color: COLORS.sage }}>seletiva, aberta e em milissegundos.</span>
        </h1>

        <p
          style={{
            fontSize: 22.5,
            color: COLORS.chalkMuted,
            maxWidth: 1320,
            margin: 0,
            lineHeight: 1.48,
          }}
        >
          O Cadastro Ambiental Rural cobre{" "}
          <strong style={{ color: COLORS.chalk, fontWeight: 600 }}>
            840,6 milhões de hectares nos 27 estados
          </strong>
          . Destravamos o acesso seletivo, auditável e sem CPF sobre a infraestrutura que o governo já usa.
        </p>
      </div>

      <div
        style={{
          position: "relative",
          zIndex: 2,
          borderTop: `1px solid ${COLORS.darkLineStrong}`,
          paddingTop: 32,
          display: "grid",
          gridTemplateColumns: "repeat(3, 1fr)",
          gap: 30,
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
                border: `1px solid ${i === 2 ? COLORS.darkLineStrong : COLORS.darkLine}`,
                borderRadius: 14,
                padding: "26px 30px",
                opacity: sp,
                transform: `translateY(${interpolate(sp, [0, 1], [18, 0])}px)`,
              }}
            >
              <Eyebrow text={m.eyebrow} dark dotColor={i === 2 ? COLORS.sage : undefined} />
              <div
                style={{
                  fontFamily: i === 2 ? FONTS.display : FONTS.mono,
                  fontVariantNumeric: "tabular-nums",
                  fontSize: i === 2 ? 42 : 50,
                  fontWeight: 700,
                  color: i === 2 ? COLORS.sage : COLORS.chalk,
                  letterSpacing: -1.2,
                  marginTop: 14,
                  lineHeight: 1.08,
                }}
              >
                {m.val}
              </div>
              <div
                style={{
                  fontSize: 19.5,
                  fontWeight: 600,
                  color: COLORS.chalk,
                  marginTop: 12,
                }}
              >
                {m.lbl}
              </div>
              <div
                style={{
                  fontSize: 15.5,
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
 * P02: O GARGALO REAL — HONESTIDADE SOBRE dsp-* / consulta.car.gov.br vs DOR REAL
 * ============================================================================ */
const SceneP02GargaloReal: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const enter = spring({ frame, fps, config: { damping: 22, stiffness: 100 } });
  const c1 = spring({ frame: frame - 12, fps, config: { damping: 20, stiffness: 105 } });
  const c2 = spring({ frame: frame - 85, fps, config: { damping: 20, stiffness: 105 } });
  const c3 = spring({ frame: frame - 175, fps, config: { damping: 18, stiffness: 100 } });

  const columns = [
    {
      sp: c1,
      eyebrow: "O QUE O PORTAL JÁ ENTREGA",
      title: "consulta.car.gov.br (dsp-*)",
      subtitle: "Base pública valiosa já em operação",
      tone: "neutral" as const,
      points: [
        "Mapa visual WMS 1-a-1 para conferência manual",
        "Pacotes estaduais publicados no SeaweedFS S3",
        "Infraestrutura aberta e bem-sucedida para downloads por UF",
        "Não precisa ser substituída — deve ser potencializada",
      ],
    },
    {
      sp: c2,
      eyebrow: "A DOR REAL DO DESAFIO 3",
      title: "O Vazio no Meio",
      subtitle: "Onde pesquisadores, bancos e gestores travam",
      tone: "problem" as const,
      points: [
        "Bloqueio WAF / CAPTCHA no acesso programático automatizado",
        "Recortes por município, data ou área exigem baixar a UF inteira",
        "Sem pré-triagem em lote (0 CPF) para cooperativas e bancos",
        "Sem GeoParquet 1.1 colunar nem OGC API Features (/ogc)",
      ],
    },
    {
      sp: c3,
      eyebrow: "SOLUÇÃO · CAR-ZEROLOAD",
      title: "Acesso Seletivo Read-Only",
      subtitle: "Acoplado ao SeaweedFS S3 oficial sem sistema paralelo",
      tone: "brand" as const,
      points: [
        "Recortes multi-atributo e espaciais em milissegundos",
        "HTTP Range 206 lendo só 3,31% no SeaweedFS real",
        "Pré-triagem em lote com GeoID (0 CPF) + link SICAR",
        "GeoParquet 1.1 (PyQGIS/GDAL EPSG:4674) + /ogc + Piloto MT",
      ],
    },
  ];

  return (
    <AbsoluteFill
      style={{
        padding: "86px 72px 124px",
        fontFamily: FONTS.body,
        justifyContent: "space-between",
      }}
    >
      <div
        style={{
          opacity: enter,
          transform: `translateY(${interpolate(enter, [0, 1], [12, 0])}px)`,
        }}
      >
        <Eyebrow text="DIAGNÓSTICO HONESTO · COMPLEMENTANDO O QUE O GOVERNO JÁ CONSTRUIU" />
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
          Do portal <span style={{ color: COLORS.inkMuted }}>1-a-1 / pacotes S3</span> ao{" "}
          <span style={{ color: COLORS.brand }}>acesso seletivo</span>
        </h2>
        <p style={{ fontSize: 19.5, color: COLORS.inkMuted, margin: 0, maxWidth: 1560, lineHeight: 1.42 }}>
          Reconhecemos o avanço do <strong style={{ color: COLORS.ink }}>dsp-*</strong> e atacamos a lacuna exata do Desafio 3: recortes filtrados, API aberta e lotes sem CPF.
        </p>
      </div>

      <div
        style={{
          display: "grid",
          gridTemplateColumns: "1fr 1fr 1.12fr",
          gap: 24,
          alignItems: "stretch",
        }}
      >
        {columns.map((col, idx) => {
          const isBrand = col.tone === "brand";
          const isProblem = col.tone === "problem";
          return (
            <div
              key={idx}
              style={{
                position: "relative",
                overflow: "hidden",
                background: COLORS.surface,
                border: isBrand
                  ? `1.5px solid ${COLORS.brand}`
                  : isProblem
                  ? "1.5px solid rgba(185, 28, 28, 0.34)"
                  : `1px solid ${COLORS.line}`,
                borderRadius: 14,
                padding: "28px 28px",
                display: "flex",
                flexDirection: "column",
                justifyContent: "space-between",
                boxShadow: isBrand ? SHADOWS.cardElevated : SHADOWS.card,
                opacity: col.sp,
                transform: `translateY(${interpolate(col.sp, [0, 1], [18, 0])}px)`,
              }}
            >
              {(isBrand || isProblem) && (
                <div
                  style={{
                    position: "absolute",
                    top: 0,
                    left: 0,
                    right: 0,
                    height: 4,
                    background: isBrand ? COLORS.brand : "#B91C1C",
                  }}
                />
              )}
              <div>
                <Eyebrow
                  text={col.eyebrow}
                  dotColor={isBrand ? COLORS.brand : isProblem ? "#B91C1C" : COLORS.inkMuted}
                />
                <div
                  style={{
                    fontFamily: FONTS.display,
                    fontSize: 27,
                    fontWeight: 800,
                    color: isProblem ? "#B91C1C" : COLORS.ink,
                    letterSpacing: -0.7,
                    marginTop: 10,
                    lineHeight: 1.15,
                  }}
                >
                  {col.title}
                </div>
                <div style={{ fontSize: 15, color: COLORS.inkMuted, marginTop: 5 }}>
                  {col.subtitle}
                </div>
              </div>

              <div
                style={{
                  display: "flex",
                  flexDirection: "column",
                  marginTop: 20,
                  borderTop: `1px solid ${COLORS.line}`,
                }}
              >
                {col.points.map((txt, pIdx) => (
                  <div
                    key={pIdx}
                    style={{
                      display: "flex",
                      alignItems: "flex-start",
                      gap: 11,
                      padding: "13px 0",
                      borderBottom: pIdx < col.points.length - 1 ? `1px solid ${COLORS.line}` : "none",
                    }}
                  >
                    <span
                      style={{
                        fontFamily: FONTS.mono,
                        fontSize: 14,
                        fontWeight: 700,
                        color: isBrand ? COLORS.brand : isProblem ? "#B91C1C" : COLORS.inkMuted,
                        marginTop: 2,
                        flexShrink: 0,
                      }}
                    >
                      {isBrand ? "✓" : isProblem ? "✕" : "•"}
                    </span>
                    <span
                      style={{
                        fontSize: 16,
                        color: isBrand ? COLORS.ink : COLORS.inkMid,
                        fontWeight: isBrand ? 600 : 400,
                        lineHeight: 1.36,
                      }}
                    >
                      {txt}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          );
        })}
      </div>

      <div style={{ display: "flex", gap: 14, alignItems: "center" }}>
        {[
          "Zero sistema paralelo",
          "Read-only no SeaweedFS S3 oficial",
          "GPL-3.0 · LGPD v2 (HMAC)",
        ].map((item, idx) => (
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
            }}
          >
            <span style={{ color: COLORS.brand, fontWeight: 700 }}>✓</span>
            {item}
          </div>
        ))}
      </div>
    </AbsoluteFill>
  );
};

/* ============================================================================
 * P03: DEMO RELÂMPAGO — TELA REAL (27 UFs -> Sorriso Satélite Nota D -> Piloto Ambiental MT)
 * ============================================================================ */
const SceneP03DemoRelampago: React.FC<{ durationInFrames: number }> = ({ durationInFrames }) => {
  const split = Math.round(durationInFrames * 0.50);
  const seg1Dur = split;
  const seg2Dur = Math.max(30, durationInFrames - split);

  return (
    <MultiClipBrowserShowcase
      segments={[
        {
          videoSrc: "captures_final/clip_mapa_satelite_vermelho.mp4",
          url: "proposal.contardi.dev  /  atlas-27-ufs  ·  sorriso-mt-satelite",
          startFrame: 0,
          durationFrames: seg1Dur,
          startFrom: 0,
          playbackRate: 27.0 / (seg1Dur / 30),
        },
        {
          videoSrc: "captures_final/clip_piloto_ambiental_mt.mp4",
          url: "proposal.contardi.dev  /  piloto-ambiental-mt  ·  EPSG:6933",
          startFrame: seg1Dur,
          durationFrames: seg2Dur,
          startFrom: 60, // entra direto no zoom + clique sobre Nova Bandeirantes -> IBAMA/ICMBio -> Aripuanã
          playbackRate: 23.5 / (seg2Dur / 30),
        },
      ]}
      headline="Ao vivo: 27 UFs, Satélite em Sorriso (MT) e Piloto Ambiental"
      subline="Captura real 1080p · Nota D (98,8% sobreposição) + cruzamento EPSG:6933 IBAMA, FUNAI e ICMBio"
      callouts={[
        {
          label: "Sorriso/MT · Satélite z14",
          value: "Nota D · 98,8%",
          sub: "277,8 ha · GeoID (0 CPF) + rastreabilidade oficial SICAR",
          tone: "problem",
          delay: 14,
        },
        {
          label: "Piloto MT · Nova Bandeirantes",
          value: "IBAMA + ICMBio",
          sub: "Embargo 176,5 ha (22,5%) + UC 768,7 ha (98,1%) → Revisão sugerida",
          tone: "problem",
          delay: split + 10,
        },
        {
          label: "Contraste Real · Aripuanã/MT",
          value: "0 alertas · 126 ha",
          sub: "9.943 imóveis cruzados em EPSG:6933 · manifesto SHA-256",
          tone: "brand",
          delay: split + Math.round(seg2Dur * 0.55),
        },
      ]}
      steps={[
        { title: "27 UFs (8,45M) → Satélite z14 em Sorriso/MT", startSec: 0, endSec: (seg1Dur / 30) * 0.62 },
        { title: "Imóvel vermelho Nota D (98,8% ov.) · 0 CPF", startSec: (seg1Dur / 30) * 0.62, endSec: seg1Dur / 30 },
        { title: "Piloto MT: IBAMA 176,5 ha + ICMBio 768,7 ha", startSec: seg1Dur / 30, endSec: (seg1Dur + seg2Dur * 0.6) / 30 },
        { title: "Contraste limpo: Aripuanã (0 alertas · 126 ha)", startSec: (seg1Dur + seg2Dur * 0.6) / 30, endSec: 60 },
      ]}
    />
  );
};

/* ============================================================================
 * P04: SLIDE A — HOJE · O GARGALO REAL (4 DIAGRAMAS SVG DEDICADOS)
 * ============================================================================ */
const SceneP04SlideHoje: React.FC<{ durationInFrames: number }> = ({ durationInFrames }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const sec = frame / fps;
  const totalSec = durationInFrames / fps;
  const stepDur = totalSec / 4;

  const enter = spring({ frame, fps, config: { damping: 22, stiffness: 100 } });
  const footerSp = spring({ frame: frame - 46, fps, config: { damping: 20, stiffness: 105 } });

  const stages = [
    {
      num: "01",
      title: "WMS 1-a-1 vs Lote",
      subtitle: "consulta.car.gov.br",
      metric: "WAF / CAPTCHA",
      metricDetail: "barra automação",
      delay: 6,
      startSec: 0,
      endSec: stepDur,
      alert: false,
      renderDiagram: (active: boolean) => <DiagramOldRequest active={active} />,
    },
    {
      num: "02",
      title: "Pacote Estadual S3",
      subtitle: ".gpkg / .csv monolítico",
      metric: "100% da UF",
      metricDetail: "sem índice espacial",
      delay: 16,
      startSec: stepDur,
      endSec: stepDur * 2,
      alert: false,
      renderDiagram: (active: boolean) => <DiagramOldMonolithWfs active={active} />,
    },
    {
      num: "03",
      title: "RAM + GeoServer",
      subtitle: "byte[] · WFS full scan",
      metric: "99% RAM",
      metricDetail: "milhões excedentes",
      delay: 26,
      startSec: stepDur * 2,
      endSec: stepDur * 3,
      alert: false,
      renderDiagram: (active: boolean) => <DiagramOldRamOverflow active={active} />,
    },
    {
      num: "04",
      title: "Muro do Acesso",
      subtitle: "Sem filtro prévio no S3",
      metric: "Download inteiro",
      metricDetail: "sem lote 0 CPF / OGC",
      delay: 36,
      startSec: stepDur * 3,
      endSec: 40,
      alert: true,
      renderDiagram: (active: boolean) => <DiagramOldWaitResult active={active} />,
    },
  ];

  return (
    <AbsoluteFill
      style={{
        padding: "82px 76px 136px",
        fontFamily: FONTS.body,
        display: "flex",
        flexDirection: "column",
        justifyContent: "space-between",
        gap: 16,
      }}
    >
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
          <Eyebrow text="SLIDE A · HOJE · O GARGALO REAL DO ACESSO SELETIVO" dotColor="#B91C1C" />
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
            Hoje: dois extremos e{" "}
            <span style={{ color: "#B91C1C" }}>um gargalo no meio</span>
          </h2>
        </div>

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
            fontSize: 14,
            fontWeight: 700,
            color: "#B91C1C",
          }}
        >
          <span style={{ width: 8, height: 8, borderRadius: 99, background: "#B91C1C" }} />
          WMS 1-a-1 (WAF) ↔ Download estadual inteiro
        </div>
      </div>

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
                        fontSize: 24,
                        fontWeight: 800,
                        color: stage.alert ? "#B91C1C" : COLORS.ink,
                        letterSpacing: -0.6,
                        lineHeight: 1.08,
                      }}
                    >
                      {stage.title}
                    </div>
                    <div style={{ fontSize: 14, fontWeight: 600, color: "#64748B", marginTop: 3 }}>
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

                <div
                  style={{
                    flex: 1,
                    background: "#FDF8F8",
                    border: "1px solid rgba(185, 28, 28, 0.14)",
                    borderRadius: 12,
                    padding: "4px",
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "center",
                    minHeight: 0,
                  }}
                >
                  {stage.renderDiagram(isActive)}
                </div>

                <div
                  style={{
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "space-between",
                    gap: 8,
                    background: isActive || stage.alert ? "#FEE2E2" : "#FEF2F2",
                    border: isActive || stage.alert ? "1px solid #FCA5A5" : "1px solid rgba(185, 28, 28, 0.16)",
                    borderRadius: 10,
                    padding: "10px 14px",
                  }}
                >
                  <span
                    style={{
                      fontFamily: FONTS.mono,
                      fontSize: 15,
                      fontWeight: 700,
                      color: "#B91C1C",
                    }}
                  >
                    {stage.metric}
                  </span>
                  <span style={{ fontSize: 12.5, fontWeight: 600, color: "#334155" }}>
                    {stage.metricDetail}
                  </span>
                </div>
              </div>

              {idx < stages.length - 1 && (
                <div style={{ display: "flex", alignItems: "center", justifyContent: "center" }}>
                  <PipelineArrow red />
                </div>
              )}
            </React.Fragment>
          );
        })}
      </div>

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
        }}
      >
        <span style={{ display: "inline-flex", alignItems: "center", gap: 8 }}>
          <span style={{ width: 7, height: 7, borderRadius: 99, background: "#B91C1C" }} />
          <strong style={{ color: "#B91C1C" }}>Raiz do gargalo:</strong> sem recorte prévio no S3
        </span>
        <span style={{ color: COLORS.lineStrong }}>·</span>
        <span>sem leitura parcial por faixa de bytes (Range 206)</span>
        <span style={{ color: COLORS.lineStrong }}>·</span>
        <span>
          <strong style={{ color: COLORS.ink }}>bloqueio WAF/CAPTCHA</strong> na automação
        </span>
      </div>
    </AbsoluteFill>
  );
};

/* ============================================================================
 * P05: SLIDE B — NOSSA ARQUITETURA: 4 CAMADAS SOBRE O SEAWEEDFS S3 OFICIAL
 * ============================================================================ */
const SceneP05SlideArquitetura: React.FC<{ durationInFrames: number }> = ({ durationInFrames }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const sec = frame / fps;
  const totalSec = durationInFrames / fps;
  const stepDur = totalSec / 4;

  const enter = spring({ frame, fps, config: { damping: 22, stiffness: 100 } });
  const footerSp = spring({ frame: frame - 48, fps, config: { damping: 20, stiffness: 105 } });

  const stages = [
    {
      num: "01",
      title: "SeaweedFS S3",
      subtitle: "27 UFs · 3,40 GiB ZSTD",
      metric: "27 partições",
      metricDetail: "read-only · pula 26 UFs",
      delay: 6,
      startSec: 0,
      endSec: stepDur,
      renderDiagram: (active: boolean) => <DiagramBucketS3 active={active} />,
    },
    {
      num: "02",
      title: "GeoParquet 1.1",
      subtitle: "PyQGIS/GDAL · EPSG:4674",
      metric: "Colunar ZSTD",
      metricDetail: "lê só colunas úteis",
      delay: 16,
      startSec: stepDur,
      endSec: stepDur * 2,
      renderDiagram: (active: boolean) => <DiagramGeoParquet active={active} />,
    },
    {
      num: "03",
      title: "HTTP Range + BBOX",
      subtitle: "SeaweedFS 4.58 real",
      metric: "Só 3,31% lido",
      metricDetail: "18 GETs 206 · -99,8% AP",
      delay: 26,
      startSec: stepDur * 2,
      endSec: stepDur * 3,
      renderDiagram: (active: boolean) => <DiagramBboxRange active={active} />,
    },
    {
      num: "04",
      title: "DuckDB Pool + OGC",
      subtitle: "Cache LRU + Piloto MT",
      metric: "31,3 ms (40×)",
      metricDetail: "/ogc · HMAC · 0 CPF",
      delay: 36,
      startSec: stepDur * 3,
      endSec: 50,
      renderDiagram: (active: boolean) => <DiagramDuckDbOutput active={active} />,
    },
  ];

  return (
    <AbsoluteFill
      style={{
        padding: "82px 76px 136px",
        fontFamily: FONTS.body,
        display: "flex",
        flexDirection: "column",
        justifyContent: "space-between",
        gap: 16,
      }}
    >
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
            text="SLIDE B · NOSSA ARQUITETURA · 4 CAMADAS READ-ONLY SOBRE O SEAWEEDFS S3 OFICIAL"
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
            CAR-ZeroLoad:{" "}
            <span style={{ color: COLORS.brand }}>4 camadas sobre o S3 oficial</span>
          </h2>
        </div>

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
            fontSize: 13.8,
            fontWeight: 700,
          }}
        >
          <span style={{ color: "#B91C1C" }}>Serra do Navio/AP: 6,76 MB</span>
          <span style={{ color: "#94A3B8" }}>→</span>
          <span style={{ color: COLORS.brand }}>13,2 KB (-99,8%)</span>
        </div>
      </div>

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
                        fontSize: 24,
                        fontWeight: 800,
                        color: COLORS.ink,
                        letterSpacing: -0.6,
                        lineHeight: 1.08,
                      }}
                    >
                      {stage.title}
                    </div>
                    <div style={{ fontSize: 13.8, fontWeight: 600, color: "#64748B", marginTop: 3 }}>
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

                <div
                  style={{
                    flex: 1,
                    background: "#F7FAF7",
                    border: "1px solid #E4E9E3",
                    borderRadius: 12,
                    padding: "4px",
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "center",
                    minHeight: 0,
                  }}
                >
                  {stage.renderDiagram(isActive)}
                </div>

                <div
                  style={{
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "space-between",
                    gap: 8,
                    background: isActive ? "#DCFCE7" : "#F0F4EF",
                    border: isActive ? "1px solid #86EFAC" : "1px solid #E4E9E3",
                    borderRadius: 10,
                    padding: "10px 14px",
                  }}
                >
                  <span
                    style={{
                      fontFamily: FONTS.mono,
                      fontVariantNumeric: "tabular-nums",
                      fontSize: 15.5,
                      fontWeight: 700,
                      color: COLORS.brand,
                    }}
                  >
                    {stage.metric}
                  </span>
                  <span style={{ fontSize: 12.5, fontWeight: 600, color: "#334155" }}>
                    {stage.metricDetail}
                  </span>
                </div>
              </div>

              {idx < stages.length - 1 && (
                <div style={{ display: "flex", alignItems: "center", justifyContent: "center" }}>
                  <PipelineArrow lit={sec >= stage.startSec || frame > stage.delay + 12} />
                </div>
              )}
            </React.Fragment>
          );
        })}
      </div>

      <div
        style={{
          background: COLORS.surface,
          border: `1px solid ${COLORS.lineStrong}`,
          borderRadius: 10,
          padding: "11px 24px",
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          gap: 16,
          fontFamily: FONTS.mono,
          fontSize: 13.2,
          fontWeight: 600,
          color: COLORS.inkMid,
          opacity: footerSp,
        }}
      >
        <span style={{ display: "inline-flex", alignItems: "center", gap: 8 }}>
          <span style={{ width: 7, height: 7, borderRadius: 99, background: COLORS.brand }} />
          <strong style={{ color: COLORS.ink }}>SeaweedFS 4.58 real:</strong> 18 Range GETs 206 · 3,31% lido
        </span>
        <span style={{ color: COLORS.lineStrong }}>·</span>
        <span>
          <strong style={{ color: COLORS.brand }}>Serra do Navio/AP:</strong> mesmo CSV (SHA-256 idêntico) · 6,76 MB → 13,2 KB
        </span>
        <span style={{ color: COLORS.lineStrong }}>·</span>
        <span>Piloto IBAMA/FUNAI/ICMBio (MT)</span>
      </div>
    </AbsoluteFill>
  );
};

/* ============================================================================
 * P06: VALOR PARA TODA A CADEIA — MONTAGEM 3 TELAS REAIS
 * ============================================================================ */
const SceneP06ValorEcossistema: React.FC<{ durationInFrames: number }> = ({ durationInFrames }) => {
  const cut1 = Math.round(durationInFrames * 0.34);
  const cut2 = Math.round(durationInFrames * 0.67);
  const cut3 = Math.max(30, durationInFrames - cut2);

  return (
    <MultiClipBrowserShowcase
      segments={[
        {
          videoSrc: "captures_final/clip_pretriagem_lote.mp4",
          url: "proposal.contardi.dev  /  pre-triagem-em-lote  ·  0 CPF",
          startFrame: 0,
          durationFrames: cut1,
          startFrom: 75, // entra no clique + 5 cards A->D
          playbackRate: 1.35,
        },
        {
          videoSrc: "captures_final/clip_gargalos_velocidade.mp4",
          url: "proposal.contardi.dev  /  gargalos-do-car  ·  27 UFs",
          startFrame: cut1,
          durationFrames: cut2 - cut1,
          startFrom: 0, // KPIs 8,45M / 6,27M fila + gráficos
          playbackRate: 1.15,
        },
        {
          videoSrc: "captures_final/clip_nlp_datas_export.mp4",
          url: "proposal.contardi.dev  /  nlp-offline-5571-municipios-ibge",
          startFrame: cut2,
          durationFrames: cut3,
          startFrom: 165, // resposta Alfenas IBGE 3101607 + SQL auditável + Desde 2024
          playbackRate: 1.35,
        },
      ]}
      headline="Valor real para bancos, gestores públicos e pesquisadores"
      subline="Pré-triagem em lote (0 CPF) · Observabilidade 27 UFs · Busca offline em 5.571 municípios IBGE"
      callouts={[
        {
          label: "Bancos & Cooperativas",
          value: "Lote A→D · 0 CPF",
          sub: "Pré-triagem cadastral explicável em ms — sem substituir parecer oficial",
          tone: "brand",
          delay: 12,
        },
        {
          label: "Gestor Público · MGI / SFB",
          value: "6,27M na fila",
          sub: "7,89 anos idade média · funil estadual e municípios críticos (27 UFs)",
          tone: "default",
          delay: cut1 + 8,
        },
        {
          label: "Pesquisadores & GIS",
          value: "5.571 IBGE · SQL",
          sub: "100% offline (0 LLM) + GeoParquet 1.1 validado em PyQGIS/GDAL",
          tone: "brand",
          delay: cut2 + 8,
        },
      ]}
      steps={[
        { title: "Pré-triagem em lote: 5 casos reais (A → D · 0 CPF)", startSec: 0, endSec: cut1 / 30 },
        { title: "Gargalos do CAR: 6,27M na fila · 27 UFs", startSec: cut1 / 30, endSec: cut2 / 30 },
        { title: "Busca NLP offline (Alfenas IBGE 3101607) + SQL", startSec: cut2 / 30, endSec: 60 },
      ]}
    />
  );
};

/* ============================================================================
 * P07: ESCALA, TCO, SUSTENTABILIDADE & CTA (DARK EDITORIAL #0D1B16)
 * ============================================================================ */
const SceneP07EscalaTcoCta: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const s0 = spring({ frame, fps, config: { damping: 22, stiffness: 95 } });
  const ctaSp = spring({ frame: frame - 58, fps, config: { damping: 20, stiffness: 100 } });

  const cards = [
    {
      eyebrow: "BEM PÚBLICO DIGITAL",
      title: "100% GPL-3.0",
      desc: "Compatível com o ecossistema CAR DPG, sem vendor lock-in e read-only sobre o SeaweedFS S3 oficial.",
      delay: 12,
    },
    {
      eyebrow: "CUSTO DE REFERÊNCIA",
      title: "R$ 49,5 mil / Ano 1",
      desc: "Zero LLM pago, busca determinística offline e operação enxuta com Pool DuckDB + Cache LRU.",
      delay: 24,
    },
    {
      eyebrow: "QUALIDADE AUDITADA",
      title: "31,3 ms (40 cons.)",
      desc: "30+ testes automatizados · 100% paridade JSON · PyQGIS 4.4.1 / GDAL 3.13.3 · SeaweedFS 4.58 real.",
      delay: 36,
    },
    {
      eyebrow: "SUSTENTABILIDADE",
      title: "Núcleo Gratuito + SLA",
      desc: "Núcleo público gratuito para o governo + conectores corporativos EUDR e CMN 5.081.",
      delay: 48,
    },
  ];

  return (
    <AbsoluteFill
      style={{
        background: COLORS.darkBg,
        padding: "100px 88px 132px",
        fontFamily: FONTS.body,
        justifyContent: "space-between",
        alignItems: "center",
        textAlign: "center",
      }}
    >
      <TopographicWatermark align="center" />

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
        <Eyebrow text="100% CÓDIGO ABERTO GPL-3.0 · ZERO LOCK-IN · LGPD V2 (HMAC)" dark />
        <div style={{ display: "flex", alignItems: "center", gap: 20, marginTop: 18 }}>
          <BrandMark size={56} dark />
          <h1
            style={{
              fontFamily: FONTS.display,
              fontSize: 66,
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
            fontSize: 22,
            color: COLORS.chalkMuted,
            margin: "14px 0 0",
            maxWidth: 1220,
            lineHeight: 1.44,
          }}
        >
          Acesso seletivo, aberto e auditável aos{" "}
          <strong style={{ color: COLORS.chalk, fontWeight: 600 }}>8,45 milhões de imóveis</strong> do Brasil — pronto para escalar.
        </p>
      </div>

      {/* 4 Executive Cards */}
      <div
        style={{
          position: "relative",
          zIndex: 2,
          display: "grid",
          gridTemplateColumns: "repeat(4, 1fr)",
          gap: 22,
          width: "100%",
        }}
      >
        {cards.map((c, i) => {
          const sp = spring({
            frame: frame - c.delay,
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
                padding: "26px 24px",
                textAlign: "left",
                opacity: sp,
                transform: `translateY(${interpolate(sp, [0, 1], [16, 0])}px)`,
              }}
            >
              <Eyebrow text={c.eyebrow} dark dotColor={COLORS.sage} />
              <div
                style={{
                  fontFamily: FONTS.display,
                  fontSize: 25,
                  fontWeight: 800,
                  color: COLORS.chalk,
                  letterSpacing: -0.6,
                  marginTop: 12,
                }}
              >
                {c.title}
              </div>
              <div
                style={{
                  fontSize: 15.5,
                  color: COLORS.chalkMuted,
                  marginTop: 10,
                  lineHeight: 1.45,
                }}
              >
                {c.desc}
              </div>
            </div>
          );
        })}
      </div>

      {/* Crisp Live CTA Pill */}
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
          https://proposal.contardi.dev/
        </span>
        <span style={{ color: COLORS.lineStrong }}>|</span>
        <span style={{ color: COLORS.inkMuted, fontSize: 17 }}>
          InovaCAR · Desafio 3
        </span>
      </div>
    </AbsoluteFill>
  );
};

export interface VideoProps {
  voiceEnabled?: boolean;
}

export const CarZeroLoadPitchFinal: React.FC<VideoProps> = ({ voiceEnabled = true }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const curSec = frame / fps;

  const [fontHandle] = useState(() => delayRender("Loading editorial fonts"));
  useEffect(() => {
    let settled = false;
    const done = () => {
      if (!settled) {
        settled = true;
        continueRender(fontHandle);
      }
    };
    const timeout = setTimeout(done, 4000);
    if (typeof document !== "undefined" && document.fonts) {
      Promise.all([
        document.fonts.load('800 48px "Bricolage Grotesque"'),
        document.fonts.load('500 20px "DM Sans"'),
        document.fonts.load('600 20px "JetBrains Mono"'),
        document.fonts.ready,
      ])
        .then(() => {
          clearTimeout(timeout);
          done();
        })
        .catch(() => {
          clearTimeout(timeout);
          done();
        });
    } else {
      clearTimeout(timeout);
      done();
    }
    return () => clearTimeout(timeout);
  }, [fontHandle]);

  const activeScene =
    timeline.scenes.find(
      (s) => frame >= s.start_frame && frame < s.start_frame + s.duration_frames
    ) ||
    (frame < timeline.scenes[0].start_frame
      ? timeline.scenes[0]
      : timeline.scenes[timeline.scenes.length - 1]);

  const isDark = PITCH_DARK_SCENES.has(activeScene.id);
  const localSec = Math.max(0, curSec - activeScene.start_s);
  const activeCaption = activeScene.captions.find(
    (c) => localSec >= c.start - 0.05 && localSec <= c.end + 0.25
  );

  const fmtTime = (sec: number) => {
    const m = Math.floor(sec / 60);
    const s = Math.floor(sec % 60);
    return `${m}:${s.toString().padStart(2, "0")}`;
  };

  const renderScene = (id: string, durationInFrames: number) => {
    switch (id) {
      case "P01_abertura":
        return <SceneP01Abertura />;
      case "P02_gargalo_real":
        return <SceneP02GargaloReal />;
      case "P03_demo_relampago":
        return <SceneP03DemoRelampago durationInFrames={durationInFrames} />;
      case "P04_slide_hoje":
        return <SceneP04SlideHoje durationInFrames={durationInFrames} />;
      case "P05_slide_arquitetura":
        return <SceneP05SlideArquitetura durationInFrames={durationInFrames} />;
      case "P06_valor_ecossistema":
        return <SceneP06ValorEcossistema durationInFrames={durationInFrames} />;
      case "P07_escala_tco_cta":
        return <SceneP07EscalaTcoCta />;
      default:
        return null;
    }
  };

  return (
    <AbsoluteFill
      style={{
        background: isDark ? COLORS.darkBg : COLORS.paper,
        fontFamily: FONTS.body,
        color: isDark ? COLORS.chalk : COLORS.ink,
      }}
    >
      {!isDark && <CartographicHairlines />}

      <Audio src={staticFile(timeline.bgm_file)} volume={0.5} />

      {timeline.scenes.map((scene) => (
        <Sequence
          key={scene.id}
          from={scene.start_frame}
          durationInFrames={scene.duration_frames}
        >
          <SceneWrapper durationInFrames={scene.duration_frames}>
            {renderScene(scene.id, scene.duration_frames)}
          </SceneWrapper>
          {voiceEnabled && <Audio src={staticFile(scene.audio_file)} volume={1.0} />}
        </Sequence>
      ))}

      {/* TOP EDITORIAL HUD */}
      <div
        style={{
          position: "absolute",
          top: 20,
          left: 72,
          right: 72,
          height: 36,
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          zIndex: 20,
        }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: 11 }}>
          <BrandMark size={26} dark={isDark} />
          <span
            style={{
              fontFamily: FONTS.display,
              fontWeight: 800,
              fontSize: 17,
              letterSpacing: -0.4,
              color: isDark ? COLORS.chalk : COLORS.ink,
            }}
          >
            CAR-ZeroLoad
          </span>
          <span style={{ color: isDark ? "rgba(134,168,150,0.45)" : COLORS.lineStrong, fontSize: 14 }}>
            /
          </span>
          <span
            style={{
              color: isDark ? COLORS.sage : COLORS.inkMuted,
              fontSize: 13.5,
              fontWeight: 500,
            }}
          >
            Pitch Executivo · InovaCAR Desafio 3
          </span>
        </div>

        <div style={{ display: "flex", alignItems: "center", gap: 20 }}>
          <span
            style={{
              fontSize: 13.5,
              fontWeight: 600,
              color: isDark ? COLORS.chalkMuted : COLORS.inkMid,
            }}
          >
            {activeScene.chapter}
          </span>
          <span
            style={{
              fontFamily: FONTS.mono,
              fontVariantNumeric: "tabular-nums",
              fontSize: 13.5,
              fontWeight: 600,
              color: isDark ? COLORS.sage : COLORS.inkMuted,
            }}
          >
            {fmtTime(curSec)} / {fmtTime(timeline.total_seconds)}
          </span>
        </div>
      </div>

      {/* ACCESSIBLE CAPTIONS */}
      {activeCaption && (
        <div
          style={{
            position: "absolute",
            bottom: 26,
            left: 110,
            right: 110,
            display: "flex",
            justifyContent: "center",
            zIndex: 30,
          }}
        >
          <div
            style={{
              background: COLORS.captionBg,
              border: isDark ? `1px solid ${COLORS.darkLine}` : "none",
              color: COLORS.captionText,
              fontFamily: FONTS.body,
              fontSize: 21.5,
              fontWeight: 500,
              padding: "11px 28px",
              borderRadius: 10,
              textAlign: "center",
              lineHeight: 1.36,
              maxWidth: 1500,
              boxShadow: SHADOWS.caption,
              letterSpacing: -0.1,
            }}
          >
            {activeCaption.text}
          </div>
        </div>
      )}

      {/* 3PX PROGRESS BAR */}
      <div
        style={{
          position: "absolute",
          bottom: 11,
          left: 72,
          right: 72,
          display: "flex",
          gap: 5,
          zIndex: 25,
        }}
      >
        {timeline.scenes.map((s) => {
          const pct = interpolate(
            frame,
            [s.start_frame, s.start_frame + s.duration_frames],
            [0, 100],
            { extrapolateLeft: "clamp", extrapolateRight: "clamp" }
          );
          return (
            <div
              key={s.id}
              style={{
                flex: s.duration_frames,
                height: 3,
                background: isDark
                  ? "rgba(244, 246, 243, 0.16)"
                  : "rgba(15, 36, 28, 0.11)",
                borderRadius: 2,
                overflow: "hidden",
              }}
            >
              <div style={{ width: `${pct}%`, height: "100%", background: COLORS.brand }} />
            </div>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};

const SceneWrapper: React.FC<{
  durationInFrames: number;
  children: React.ReactNode;
}> = ({ durationInFrames, children }) => {
  const frame = useCurrentFrame();
  const fadeIn = interpolate(frame, [0, 10], [0, 1], { extrapolateRight: "clamp" });
  const fadeOut = interpolate(
    frame,
    [durationInFrames - 8, durationInFrames],
    [1, 0],
    { extrapolateLeft: "clamp" }
  );
  return <AbsoluteFill style={{ opacity: Math.min(fadeIn, fadeOut) }}>{children}</AbsoluteFill>;
};
