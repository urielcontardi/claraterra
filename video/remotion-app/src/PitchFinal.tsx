import React, { useEffect, useState } from "react";
import {
  AbsoluteFill,
  Audio,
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
  DiagramOldRequest,
  DiagramOldWaitResult,
  DiagramOldWfsLocalFilter,
  PipelineArrow,
} from "./ArchitectureDiagrams";

const PITCH_DARK_SCENES = new Set(["P01_gancho_d20_d21", "P06_negocio_tco_cta"]);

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
      letterSpacing: 1.7,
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

/* ============================================================================
 * P01: GANCHO D-20 EUDR + D-21 CMN 5.303 (#0D1B16)
 * ============================================================================ */
const SceneP01GanchoD20D21: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const s0 = spring({ frame, fps, config: { damping: 22, stiffness: 95 } });
  const tlSp = spring({ frame: frame - 16, fps, config: { damping: 20, stiffness: 100 } });

  const imoveis = Math.min(
    8453552,
    Math.round(interpolate(frame, [10, 50], [0, 8453552], { extrapolateRight: "clamp" }))
  );
  const fila = Math.min(
    6.27,
    interpolate(frame, [18, 58], [0, 6.27], { extrapolateRight: "clamp" })
  );
  const fmtInt = (n: number) => n.toString().replace(/\B(?=(\d{3})+(?!\d))/g, ".");

  const milestones = [
    {
      badge: "MARCO 0",
      date: "10/06/2027",
      title: "Demoday InovaCAR",
      detail: "Encerramento da Aceleração Fase 2",
      tone: "neutral" as const,
    },
    {
      badge: "D+20 · EUROPA",
      date: "30/06/2027",
      title: "EUDR Micro & Pequenos",
      detail: "Reg. UE 2025/2650 · GeoJSON TRACES NT",
      tone: "warn" as const,
    },
    {
      badge: "D+21 · BRASIL",
      date: "01/07/2027",
      title: "Trava PRODES CMN 5.303",
      detail: "Crédito rural bloqueado (> 4–15 MF)",
      tone: "alert" as const,
    },
  ];

  const kpis = [
    {
      eyebrow: "BASE NACIONAL · 27 UFs",
      val: fmtInt(imoveis),
      sub: "Imóveis reais · 840,6M ha · 3,40 GiB ZSTD",
      tone: "default" as const,
      delay: 20,
    },
    {
      eyebrow: "PASSIVO EM FILA",
      val: `${fila.toFixed(2).replace(".", ",")}M`,
      sub: "Aguardando análise · média de 7,89 anos",
      tone: "alert" as const,
      delay: 30,
    },
    {
      eyebrow: "7 CAMADAS FEDERAIS",
      val: "266,41 MiB",
      sub: "27/27 UFs em EPSG:6933 · < 37 ms · OpenASV",
      tone: "default" as const,
      delay: 40,
    },
    {
      eyebrow: "DESAFIO 3 · INOVACAR",
      val: "Claraterra",
      sub: "GPL-3.0-or-later · UN DPGA Colômbia · Aberto",
      tone: "brand" as const,
      delay: 50,
    },
  ];

  return (
    <AbsoluteFill
      style={{
        background: COLORS.darkBg,
        padding: "86px 84px 128px",
        fontFamily: FONTS.body,
        justifyContent: "space-between",
      }}
    >
      <TopographicWatermark align="right" />

      {/* Top Headline */}
      <div
        style={{
          position: "relative",
          zIndex: 2,
          opacity: s0,
          transform: `translateY(${interpolate(s0, [0, 1], [16, 0])}px)`,
        }}
      >
        <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between" }}>
          <Eyebrow text="INOVACAR · CICLO 1 · FASE 1 · DESAFIO 3 · PITCH EXECUTIVO" dark dotColor="#22C55E" />
          <div
            style={{
              display: "inline-flex",
              alignItems: "center",
              gap: 12,
              background: COLORS.darkSurface,
              border: `1px solid ${COLORS.darkLineStrong}`,
              borderRadius: 999,
              padding: "7px 18px",
            }}
          >
            <BrandMark size={24} dark />
            <span style={{ fontFamily: FONTS.display, fontSize: 16, fontWeight: 800, color: COLORS.chalk }}>
              Claraterra <span style={{ color: COLORS.sage }}>· Desafio 3</span>
            </span>
          </div>
        </div>

        <h1
          style={{
            fontFamily: FONTS.display,
            fontSize: 58,
            fontWeight: 800,
            color: COLORS.chalk,
            margin: "20px 0 14px",
            lineHeight: 1.05,
            letterSpacing: -1.6,
            maxWidth: 1700,
          }}
        >
          <span style={{ color: "#FCD34D" }}>D-20 EUDR</span> &amp;{" "}
          <span style={{ color: "#FCA5A5" }}>D-21 CMN 5.303</span> —
          <br />
          o relógio regulatório sobre{" "}
          <span style={{ color: COLORS.sage }}>8,45 milhões de imóveis no CAR.</span>
        </h1>
      </div>

      {/* Animated Regulatory Convergence Timeline */}
      <div
        style={{
          position: "relative",
          zIndex: 2,
          background: "rgba(19, 37, 31, 0.84)",
          border: `1px solid ${COLORS.darkLineStrong}`,
          borderRadius: 16,
          padding: "22px 28px",
          opacity: tlSp,
          transform: `translateY(${interpolate(tlSp, [0, 1], [14, 0])}px)`,
        }}
      >
        <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 16 }}>
          <Eyebrow text="CONVERGÊNCIA REGULATÓRIA CRÍTICA PÓS-DEMODAY (2027)" dark dotColor="#FCD34D" />
          <span style={{ fontFamily: FONTS.mono, fontSize: 12.5, color: COLORS.chalkMuted }}>
            21 dias entre o Demoday e a dupla trava de crédito + exportação
          </span>
        </div>

        <div style={{ display: "grid", gridTemplateColumns: "1fr 48px 1fr 48px 1fr", alignItems: "center", gap: 10 }}>
          {milestones.map((m, idx) => {
            const borderCol =
              m.tone === "alert"
                ? "rgba(252, 165, 165, 0.45)"
                : m.tone === "warn"
                ? "rgba(252, 211, 77, 0.42)"
                : COLORS.darkLineStrong;
            const accent =
              m.tone === "alert" ? "#FCA5A5" : m.tone === "warn" ? "#FCD34D" : COLORS.sage;
            return (
              <React.Fragment key={m.date}>
                <div
                  style={{
                    background: COLORS.darkBg,
                    border: `1.5px solid ${borderCol}`,
                    borderRadius: 12,
                    padding: "16px 20px",
                  }}
                >
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                    <span
                      style={{
                        fontFamily: FONTS.mono,
                        fontSize: 11.5,
                        fontWeight: 700,
                        letterSpacing: 1.2,
                        color: accent,
                      }}
                    >
                      {m.badge}
                    </span>
                    <span
                      style={{
                        fontFamily: FONTS.mono,
                        fontSize: 18,
                        fontWeight: 800,
                        color: COLORS.chalk,
                      }}
                    >
                      {m.date}
                    </span>
                  </div>
                  <div
                    style={{
                      fontFamily: FONTS.display,
                      fontSize: 23,
                      fontWeight: 800,
                      color: COLORS.chalk,
                      marginTop: 8,
                    }}
                  >
                    {m.title}
                  </div>
                  <div style={{ fontSize: 14.5, color: COLORS.chalkMuted, marginTop: 4 }}>
                    {m.detail}
                  </div>
                </div>
                {idx < milestones.length - 1 && (
                  <div
                    style={{
                      textAlign: "center",
                      fontFamily: FONTS.mono,
                      fontSize: 24,
                      fontWeight: 700,
                      color: idx === 0 ? "#FCD34D" : "#FCA5A5",
                    }}
                  >
                    →
                  </div>
                )}
              </React.Fragment>
            );
          })}
        </div>
      </div>

      {/* Bottom 4 Real KPIs */}
      <div
        style={{
          position: "relative",
          zIndex: 2,
          display: "grid",
          gridTemplateColumns: "repeat(4, 1fr)",
          gap: 20,
        }}
      >
        {kpis.map((k, i) => {
          const sp = spring({ frame: frame - k.delay, fps, config: { damping: 20, stiffness: 100 } });
          const isBrand = k.tone === "brand";
          const isAlert = k.tone === "alert";
          return (
            <div
              key={i}
              style={{
                background: COLORS.darkSurface,
                border: isBrand
                  ? `1.5px solid ${COLORS.darkLineStrong}`
                  : isAlert
                  ? "1.5px solid rgba(252, 165, 165, 0.32)"
                  : `1px solid ${COLORS.darkLine}`,
                borderRadius: 14,
                padding: "20px 22px",
                opacity: sp,
                transform: `translateY(${interpolate(sp, [0, 1], [14, 0])}px)`,
              }}
            >
              <Eyebrow
                text={k.eyebrow}
                dark
                dotColor={isBrand ? COLORS.sage : isAlert ? "#F87171" : undefined}
              />
              <div
                style={{
                  fontFamily: isBrand ? FONTS.display : FONTS.mono,
                  fontVariantNumeric: "tabular-nums",
                  fontSize: isBrand ? 34 : 38,
                  fontWeight: 700,
                  color: isBrand ? COLORS.sage : isAlert ? "#FCA5A5" : COLORS.chalk,
                  letterSpacing: -1,
                  marginTop: 10,
                  lineHeight: 1.08,
                }}
              >
                {k.val}
              </div>
              <div style={{ fontSize: 14.5, color: COLORS.chalkMuted, marginTop: 8, lineHeight: 1.38 }}>
                {k.sub}
              </div>
            </div>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};

/* ============================================================================
 * P02: SLIDE A — HOJE · O GARGALO REAL (4 DIAGRAMAS SVG HONESTOS, SEM EXAGERO)
 * ============================================================================ */
const SceneP02SlideHoje: React.FC<{ durationInFrames: number }> = ({ durationInFrames }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const sec = frame / fps;
  const totalSec = durationInFrames / fps;
  const stepDur = totalSec / 4;

  const enter = spring({ frame, fps, config: { damping: 22, stiffness: 100 } });
  const footerSp = spring({ frame: frame - 42, fps, config: { damping: 20, stiffness: 105 } });

  const stages = [
    {
      num: "01",
      title: "O que dsp-* resolve",
      subtitle: "consulta.car.gov.br",
      metric: "WMS 1-a-1 + S3",
      metricDetail: "base oficial sólida",
      delay: 6,
      startSec: 0,
      endSec: stepDur,
      alert: false,
      renderDiagram: (active: boolean) => <DiagramOldRequest active={active} />,
    },
    {
      num: "02",
      title: "Barreira Programática",
      subtitle: "WAF/CAPTCHA + .gpkg",
      metric: "100% da UF",
      metricDetail: "download monolítico",
      delay: 15,
      startSec: stepDur,
      endSec: stepDur * 2,
      alert: false,
      renderDiagram: (active: boolean) => <DiagramOldMonolithWfs active={active} />,
    },
    {
      num: "03",
      title: "6 Órgãos Isolados",
      subtitle: "IBAMA · FUNAI · PRODES · SINAFLOR",
      metric: "Cruza na mão",
      metricDetail: "sem TRACES NT / YAML",
      delay: 24,
      startSec: stepDur * 2,
      endSec: stepDur * 3,
      alert: false,
      renderDiagram: (active: boolean) => <DiagramOldWfsLocalFilter active={active} />,
    },
    {
      num: "04",
      title: "Dilema de Sigilo",
      subtitle: "Nuvens fechadas / ticket alto",
      metric: "> 1.800 coops.",
      metricDetail: "upload carteira + CPF",
      delay: 33,
      startSec: stepDur * 3,
      endSec: 40,
      alert: true,
      renderDiagram: (active: boolean) => <DiagramOldWaitResult active={active} />,
    },
  ];

  return (
    <AbsoluteFill
      style={{
        padding: "82px 76px 134px",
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
            O portal oficial resolve 1-a-1 — mas persiste o{" "}
            <span style={{ color: "#B91C1C" }}>abismo do tudo-ou-nada</span>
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
            fontSize: 13.8,
            fontWeight: 700,
            color: "#B91C1C",
            whiteSpace: "nowrap",
          }}
        >
          <span style={{ width: 8, height: 8, borderRadius: 99, background: "#B91C1C" }} />
          Sem substituir SICAR / dsp-*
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
          const sp = spring({ frame: frame - stage.delay, fps, config: { damping: 20, stiffness: 105 } });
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
                <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 10, paddingTop: 2 }}>
                  <div>
                    <div
                      style={{
                        fontFamily: FONTS.display,
                        fontSize: 23,
                        fontWeight: 800,
                        color: stage.alert ? "#B91C1C" : COLORS.ink,
                        letterSpacing: -0.6,
                        lineHeight: 1.08,
                      }}
                    >
                      {stage.title}
                    </div>
                    <div style={{ fontSize: 13.5, fontWeight: 600, color: "#64748B", marginTop: 3 }}>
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
                  <span style={{ fontFamily: FONTS.mono, fontSize: 14.5, fontWeight: 700, color: "#B91C1C" }}>
                    {stage.metric}
                  </span>
                  <span style={{ fontSize: 12.2, fontWeight: 600, color: "#334155" }}>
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
          fontSize: 13.2,
          fontWeight: 600,
          color: COLORS.inkMid,
          opacity: footerSp,
        }}
      >
        <span style={{ display: "inline-flex", alignItems: "center", gap: 8 }}>
          <span style={{ width: 7, height: 7, borderRadius: 99, background: "#B91C1C" }} />
          <strong style={{ color: "#B91C1C" }}>Lacuna real:</strong> sem recorte HTTP 206 no S3
        </span>
        <span style={{ color: COLORS.lineStrong }}>·</span>
        <span>6 bases federais desconectadas</span>
        <span style={{ color: COLORS.lineStrong }}>·</span>
        <span>
          <strong style={{ color: COLORS.ink }}>LGPD + LC 105/2001:</strong> risco ao subir carteira/CPF em nuvem externa
        </span>
      </div>
    </AbsoluteFill>
  );
};

/* ============================================================================
 * P03: SLIDE B — 4 CAMADAS SOBRE SEAWEEDFS S3 + ZERO-DATA-EGRESS
 * ============================================================================ */
const SceneP03SlideArquitetura: React.FC<{ durationInFrames: number }> = ({ durationInFrames }) => {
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
      subtitle: "PyQGIS 4.4.1 / GDAL 3.13.3",
      metric: "EPSG:4674",
      metricDetail: "colunar ZSTD + /ogc",
      delay: 15,
      startSec: stepDur,
      endSec: stepDur * 2,
      renderDiagram: (active: boolean) => <DiagramGeoParquet active={active} />,
    },
    {
      num: "03",
      title: "HTTP Range 206",
      subtitle: "SeaweedFS 4.58 real",
      metric: "Só 3,31% lido",
      metricDetail: "AP: 6,76 MB → 13,2 KB",
      delay: 24,
      startSec: stepDur * 2,
      endSec: stepDur * 3,
      renderDiagram: (active: boolean) => <DiagramBboxRange active={active} />,
    },
    {
      num: "04",
      title: "DuckDB + Zero-Egress",
      subtitle: "Pool LRU + CLI Local",
      metric: "36,58 ms (40×)",
      metricDetail: "0 bytes carteira · 0 CPF",
      delay: 33,
      startSec: stepDur * 3,
      endSec: 55,
      renderDiagram: (active: boolean) => <DiagramDuckDbOutput active={active} />,
    },
  ];

  return (
    <AbsoluteFill
      style={{
        padding: "82px 76px 134px",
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
            text="SLIDE B · ARQUITETURA CLARATERRA · 4 CAMADAS READ-ONLY + ZERO-DATA-EGRESS"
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
            4 camadas sobre o <span style={{ color: COLORS.brand }}>SeaweedFS S3 oficial</span>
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
            whiteSpace: "nowrap",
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
          const sp = spring({ frame: frame - stage.delay, fps, config: { damping: 20, stiffness: 105 } });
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
                <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 10, paddingTop: 2 }}>
                  <div>
                    <div
                      style={{
                        fontFamily: FONTS.display,
                        fontSize: 23,
                        fontWeight: 800,
                        color: COLORS.ink,
                        letterSpacing: -0.6,
                        lineHeight: 1.08,
                      }}
                    >
                      {stage.title}
                    </div>
                    <div style={{ fontSize: 13.4, fontWeight: 600, color: "#64748B", marginTop: 3 }}>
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
                  <span style={{ fontFamily: FONTS.mono, fontSize: 14.5, fontWeight: 700, color: COLORS.brand }}>
                    {stage.metric}
                  </span>
                  <span style={{ fontSize: 12, fontWeight: 600, color: "#334155" }}>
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

      {/* Zero-Data-Egress Moat Footer */}
      <div
        style={{
          background: COLORS.darkBg,
          border: `1px solid ${COLORS.darkLineStrong}`,
          borderRadius: 12,
          padding: "12px 24px",
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          gap: 18,
          fontFamily: FONTS.mono,
          fontSize: 13.2,
          fontWeight: 600,
          color: COLORS.chalkMuted,
          opacity: footerSp,
        }}
      >
        <span style={{ display: "inline-flex", alignItems: "center", gap: 8, color: COLORS.chalk }}>
          <span style={{ width: 8, height: 8, borderRadius: 99, background: "#22C55E" }} />
          <strong>Moat Zero-Data-Egress (claraterra_local):</strong>
        </span>
        <span>--mte-csv local + HTTP 206 Range GETs</span>
        <span style={{ color: COLORS.darkLineStrong }}>·</span>
        <span style={{ color: "#86EFAC", fontWeight: 700 }}>0 bytes de carteira e 0 CPFs na rede</span>
        <span style={{ color: COLORS.darkLineStrong }}>·</span>
        <span>LGPD + LC 105/2001</span>
      </div>
    </AbsoluteFill>
  );
};

/* ============================================================================
 * P04: SLIDE C — 27/27 UFs × 7/7 CAMADAS FEDERAIS + OPENASV NEUTRA + BÔNUS VERDE
 * ============================================================================ */
const SceneP04SeteCamadasBonus: React.FC<{ durationInFrames: number }> = ({ durationInFrames }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const sec = frame / fps;
  const totalSec = durationInFrames / fps;
  const enter = spring({ frame, fps, config: { damping: 22, stiffness: 100 } });
  const rightSp1 = spring({ frame: frame - 18, fps, config: { damping: 20, stiffness: 100 } });
  const rightSp2 = spring({ frame: frame - 32, fps, config: { damping: 20, stiffness: 100 } });

  const layers = [
    { idx: "01", name: "IBAMA · Termos de Embargo", count: "97.629 imóveis", pct: 18, tag: "CMN 5.193", highlight: false },
    { idx: "02", name: "FUNAI · Terras Indígenas", count: "19.867 imóveis", pct: 10, tag: "CMN 5.193", highlight: false },
    { idx: "03", name: "ICMBio · Unidades de Conservação", count: "187.845 imóveis", pct: 26, tag: "CMN 5.193", highlight: false },
    { idx: "04", name: "INCRA · Territórios Quilombolas", count: "19.979 imóveis", pct: 10, tag: "CMN 5.193", highlight: false },
    { idx: "05", name: "SFB · Florestas Públicas CNFP-B", count: "282.188 imóveis", pct: 34, tag: "CMN 5.193", highlight: false },
    { idx: "06", name: "INPE · PRODES (6 Biomas · ≥2019 / ≥2021)", count: "1,24M / 972,8k", pct: 86, tag: "CMN 5.303 / EUDR", highlight: false },
    { idx: "07", name: "IBAMA · Camada 7 OpenASV-SINAFLOR", count: "127.504 ASV publicada", pct: 82, tag: "NEUTRA · DO NO HARM", highlight: true },
  ];

  const isBonusPhase = sec > totalSec * 0.56;

  return (
    <AbsoluteFill
      style={{
        padding: "82px 76px 134px",
        fontFamily: FONTS.body,
        display: "flex",
        flexDirection: "column",
        justifyContent: "space-between",
        gap: 18,
      }}
    >
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "flex-end",
          gap: 24,
          opacity: enter,
          transform: `translateY(${interpolate(enter, [0, 1], [10, 0])}px)`,
        }}
      >
        <div>
          <Eyebrow text="SLIDE C · SIDECAR NACIONAL ASSESSMENT_V2 (27/27 UFs × 7/7 CAMADAS)" dotColor={COLORS.brand} />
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
            8,45M imóveis × <span style={{ color: COLORS.brand }}>7 camadas federais em &lt; 37 ms</span>
          </h2>
        </div>

        <div
          style={{
            background: COLORS.surface,
            border: `1.5px solid ${COLORS.brandLine}`,
            borderRadius: 999,
            padding: "9px 20px",
            fontFamily: FONTS.mono,
            fontSize: 13.5,
            fontWeight: 700,
            color: COLORS.brand,
            boxShadow: SHADOWS.card,
            whiteSpace: "nowrap",
          }}
        >
          EPSG:6933 · 266,41 MiB ZSTD · Manifesto SHA-256
        </div>
      </div>

      {/* Main 2-Column Editorial Layout */}
      <div style={{ flex: 1, display: "grid", gridTemplateColumns: "1.35fr 0.95fr", gap: 24, minHeight: 0 }}>
        {/* Left: 7 Federal Layers Matrix */}
        <div
          style={{
            background: COLORS.surface,
            border: `1px solid ${COLORS.lineStrong}`,
            borderRadius: 16,
            padding: "20px 24px",
            display: "flex",
            flexDirection: "column",
            justifyContent: "space-between",
            boxShadow: SHADOWS.card,
          }}
        >
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8 }}>
            <span style={{ fontFamily: FONTS.display, fontSize: 20, fontWeight: 800, color: COLORS.ink }}>
              Cruzamento Nacional Verificado (Pass A · 27 UFs)
            </span>
            <span style={{ fontFamily: FONTS.mono, fontSize: 12, fontWeight: 700, color: COLORS.inkMuted }}>
              100% fontes federais oficiais
            </span>
          </div>

          <div style={{ display: "flex", flexDirection: "column", gap: 9, flex: 1, justifyContent: "center" }}>
            {layers.map((l, i) => {
              const rowSp = spring({ frame: frame - (8 + i * 5), fps, config: { damping: 20, stiffness: 110 } });
              return (
                <div
                  key={l.idx}
                  style={{
                    background: l.highlight ? "#EAF4EE" : COLORS.paper,
                    border: l.highlight ? `1.5px solid ${COLORS.brand}` : `1px solid ${COLORS.line}`,
                    borderRadius: 10,
                    padding: "10px 14px",
                    opacity: rowSp,
                    transform: `translateX(${interpolate(rowSp, [0, 1], [-12, 0])}px)`,
                  }}
                >
                  <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 12 }}>
                    <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
                      <span
                        style={{
                          fontFamily: FONTS.mono,
                          fontSize: 11.5,
                          fontWeight: 700,
                          padding: "2px 7px",
                          borderRadius: 6,
                          background: l.highlight ? COLORS.brand : COLORS.surface,
                          color: l.highlight ? "#fff" : COLORS.inkMid,
                          border: l.highlight ? "none" : `1px solid ${COLORS.lineStrong}`,
                        }}
                      >
                        {l.idx}
                      </span>
                      <span style={{ fontSize: 15.5, fontWeight: l.highlight ? 700 : 600, color: COLORS.ink }}>
                        {l.name}
                      </span>
                    </div>
                    <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
                      <span
                        style={{
                          fontFamily: FONTS.mono,
                          fontSize: 11,
                          fontWeight: 700,
                          color: l.highlight ? COLORS.brand : COLORS.inkMuted,
                          background: COLORS.surface,
                          border: `1px solid ${l.highlight ? COLORS.brandLine : COLORS.line}`,
                          borderRadius: 999,
                          padding: "2px 9px",
                        }}
                      >
                        {l.tag}
                      </span>
                      <span
                        style={{
                          fontFamily: FONTS.mono,
                          fontSize: 14.5,
                          fontWeight: 700,
                          color: l.highlight ? COLORS.brand : COLORS.ink,
                          minWidth: 168,
                          textAlign: "right",
                        }}
                      >
                        {l.count}
                      </span>
                    </div>
                  </div>
                  <div
                    style={{
                      marginTop: 7,
                      height: 5,
                      borderRadius: 99,
                      background: "rgba(15, 36, 28, 0.08)",
                      overflow: "hidden",
                    }}
                  >
                    <div
                      style={{
                        width: `${l.pct * rowSp}%`,
                        height: "100%",
                        background: l.highlight ? COLORS.brand : "#475569",
                        borderRadius: 99,
                      }}
                    />
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        {/* Right: Do No Harm OpenASV + Modo Bônus Verde -> Serpro AB+S */}
        <div style={{ display: "flex", flexDirection: "column", gap: 18 }}>
          <div
            style={{
              flex: 1,
              background: COLORS.surface,
              border: !isBonusPhase ? `2px solid ${COLORS.brand}` : `1px solid ${COLORS.lineStrong}`,
              borderRadius: 16,
              padding: "22px 24px",
              boxShadow: !isBonusPhase ? SHADOWS.cardElevated : SHADOWS.card,
              display: "flex",
              flexDirection: "column",
              justifyContent: "space-between",
              opacity: rightSp1,
              transform: `translateY(${interpolate(rightSp1, [0, 1], [14, 0])}px)`,
            }}
          >
            <div>
              <Eyebrow text="RECONCILIAÇÃO NEUTRA · DO NO HARM" dotColor={COLORS.brand} />
              <div
                style={{
                  fontFamily: FONTS.display,
                  fontSize: 25,
                  fontWeight: 800,
                  color: COLORS.ink,
                  marginTop: 8,
                  lineHeight: 1.15,
                }}
              >
                127,5 mil imóveis com <span style={{ color: COLORS.brand }}>asv_federal_publicada</span>
              </div>
              <p style={{ fontSize: 15.2, color: COLORS.inkMid, margin: "10px 0 0", lineHeight: 1.42 }}>
                Sem rótulos acusatórios: separa <strong>autorização federal publicada</strong> (SINAFLOR) de casos que pedem conferência estadual/OEMA ou TCA/PRA.
              </p>
            </div>
            <div style={{ display: "flex", flexWrap: "wrap", gap: 8, marginTop: 12 }}>
              {["CMN 5.193", "CMN 5.267 (>300 ha)", "CMN 5.303", "EUDR TRACES NT", "Sliver < 0,5 ha e < 1%"].map((p) => (
                <span
                  key={p}
                  style={{
                    fontFamily: FONTS.mono,
                    fontSize: 12,
                    fontWeight: 700,
                    color: COLORS.ink,
                    background: COLORS.paper,
                    border: `1px solid ${COLORS.lineStrong}`,
                    borderRadius: 999,
                    padding: "4px 11px",
                  }}
                >
                  {p}
                </span>
              ))}
            </div>
          </div>

          <div
            style={{
              flex: 1,
              background: isBonusPhase ? "#EAF4EE" : COLORS.surface,
              border: isBonusPhase ? `2px solid ${COLORS.brand}` : `1px solid ${COLORS.lineStrong}`,
              borderRadius: 16,
              padding: "22px 24px",
              boxShadow: isBonusPhase ? SHADOWS.cardElevated : SHADOWS.card,
              display: "flex",
              flexDirection: "column",
              justifyContent: "space-between",
              opacity: rightSp2,
              transform: `translateY(${interpolate(rightSp2, [0, 1], [14, 0])}px)`,
            }}
          >
            <div>
              <Eyebrow text="AGRICULTURA FAMILIAR · ≤ 4 MÓDULOS FISCAIS" dotColor="#16A34A" />
              <div
                style={{
                  fontFamily: FONTS.display,
                  fontSize: 25,
                  fontWeight: 800,
                  color: COLORS.brand,
                  marginTop: 8,
                  lineHeight: 1.15,
                }}
              >
                Modo Bônus Verde → Serpro AB+S
              </div>
              <p style={{ fontSize: 15.2, color: COLORS.inkMid, margin: "10px 0 0", lineHeight: 1.42 }}>
                <strong>Triagem Nível 1</strong> que filtra <em>border-slivers</em> e encaminha produtores limpos para o{" "}
                <strong>Agro Brasil + Sustentável (MAPA/Serpro)</strong>, PRONAF e PSA.
              </p>
            </div>
            <div
              style={{
                background: COLORS.surface,
                border: `1px solid ${COLORS.brandLine}`,
                borderRadius: 10,
                padding: "9px 14px",
                fontFamily: FONTS.mono,
                fontSize: 12.2,
                fontWeight: 600,
                color: COLORS.inkMid,
              }}
            >
              Complementar: não substitui validação estadual de APP/RL 5 m
            </div>
          </div>
        </div>
      </div>
    </AbsoluteFill>
  );
};

/* ============================================================================
 * P05: SLIDE D — PROVA REAL UN DPGA · COLÔMBIA (0 LINHAS ALTERADAS NO MOTOR)
 * ============================================================================ */
const SceneP05DpgGlobalColombia: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const enter = spring({ frame, fps, config: { damping: 22, stiffness: 100 } });
  const leftSp = spring({ frame: frame - 10, fps, config: { damping: 20, stiffness: 100 } });
  const rightSp = spring({ frame: frame - 20, fps, config: { damping: 20, stiffness: 100 } });

  const indicators = [
    { id: "01", name: "Relevância aos ODS", ev: "ODS 13 & 15 · Florestas e clima" },
    { id: "02", name: "Licença Aberta Aprovada", ev: "GPL-3.0-or-later (OSI)" },
    { id: "03", name: "Propriedade Clara", ev: "Código e governança abertos" },
    { id: "04", name: "Independência de Plataforma", ev: "DuckDB + GeoParquet 1.1 + Linux" },
    { id: "05", name: "Documentação Completa", ev: "OpenAPI, YAML, guias e testes" },
    { id: "06", name: "Extração de Dados Abertos", ev: "CSV, GeoJSON, GeoParquet, OGC" },
    { id: "07", name: "Privacidade & Leis Aplicáveis", ev: "Zero-Data-Egress · 0 CPF · HMAC" },
    { id: "08", name: "Aderência a Padrões Abertos", ev: "OGC API, RFC 7946, EPSG:6933" },
    { id: "09", name: "Do No Harm por Design", ev: "OpenASV neutra + filtro Sliver" },
  ];

  const stats = [
    { lbl: "PARCELAS UAF (ANT)", val: "9.260", sub: "24,08M ha · 25 departamentos" },
    { lbl: "ÁREAS CRUZADAS", val: "1.941 + 989", sub: "RUNAP (PNN) + Resguardos (ANT)" },
    { lbl: "CRUZAMENTO NACIONAL", val: "4,15 s", sub: "52,54 MiB (CC BY-SA 4.0) · 75,7 ms/parcela" },
    { lbl: "SLIVERS SALVOS", val: "518", sub: "6.551 elegíveis · proteção de borda" },
  ];

  return (
    <AbsoluteFill
      style={{
        padding: "82px 76px 134px",
        fontFamily: FONTS.body,
        display: "flex",
        flexDirection: "column",
        justifyContent: "space-between",
        gap: 18,
      }}
    >
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "flex-end",
          gap: 24,
          opacity: enter,
          transform: `translateY(${interpolate(enter, [0, 1], [10, 0])}px)`,
        }}
      >
        <div>
          <Eyebrow text="SLIDE D · BEM PÚBLICO DIGITAL GLOBAL · PROVA REAL COLÔMBIA" dotColor={COLORS.brand} />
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
            Prova Real UN DPGA — <span style={{ color: COLORS.brand }}>Brasil &amp; Colômbia no mesmo motor</span>
          </h2>
        </div>

        <div
          style={{
            background: COLORS.brand,
            color: "#FFFFFF",
            borderRadius: 999,
            padding: "10px 24px",
            fontFamily: FONTS.mono,
            fontSize: 14.5,
            fontWeight: 700,
            boxShadow: SHADOWS.cardElevated,
            whiteSpace: "nowrap",
          }}
        >
          0 LINHAS DE CÓDIGO ALTERADAS
        </div>
      </div>

      <div style={{ flex: 1, display: "grid", gridTemplateColumns: "1.08fr 1fr", gap: 24, minHeight: 0 }}>
        {/* Left: Colombia Proof + Stylized Engine Diagram */}
        <div
          style={{
            background: COLORS.surface,
            border: `1.5px solid ${COLORS.brandLine}`,
            borderRadius: 16,
            padding: "24px 26px",
            display: "flex",
            flexDirection: "column",
            justifyContent: "space-between",
            boxShadow: SHADOWS.card,
            opacity: leftSp,
            transform: `translateY(${interpolate(leftSp, [0, 1], [14, 0])}px)`,
          }}
        >
          {/* SVG Diagram: Same Engine BR -> CO */}
          <div
            style={{
              background: COLORS.darkBg,
              borderRadius: 12,
              padding: "18px 22px",
              display: "flex",
              alignItems: "center",
              justifyContent: "space-between",
              gap: 14,
            }}
          >
            <div style={{ flex: 1 }}>
              <div style={{ fontFamily: FONTS.mono, fontSize: 11.5, color: COLORS.sage, fontWeight: 700 }}>BRASIL · CAR</div>
              <div style={{ fontFamily: FONTS.display, fontSize: 22, fontWeight: 800, color: COLORS.chalk, marginTop: 2 }}>
                8,45M × 7 Camadas
              </div>
              <div style={{ fontFamily: FONTS.mono, fontSize: 12, color: COLORS.chalkMuted, marginTop: 2 }}>
                5 YAMLs · EPSG:6933
              </div>
            </div>

            <div
              style={{
                background: COLORS.brand,
                color: "#fff",
                borderRadius: 10,
                padding: "10px 16px",
                textAlign: "center",
                fontFamily: FONTS.mono,
                fontSize: 12.5,
                fontWeight: 700,
              }}
            >
              DuckDBPool
              <div style={{ fontSize: 11, color: "#BBF7D0", marginTop: 2 }}>0 linhas alteradas</div>
            </div>

            <div style={{ flex: 1, textAlign: "right" }}>
              <div style={{ fontFamily: FONTS.mono, fontSize: 11.5, color: "#FCD34D", fontWeight: 700 }}>COLÔMBIA · ANT/PNN</div>
              <div style={{ fontFamily: FONTS.display, fontSize: 22, fontWeight: 800, color: COLORS.chalk, marginTop: 2 }}>
                9.260 UAFs · 4,15 s
              </div>
              <div style={{ fontFamily: FONTS.mono, fontSize: 12, color: COLORS.chalkMuted, marginTop: 2 }}>
                1 YAML · CC BY-SA 4.0
              </div>
            </div>
          </div>

          {/* 4 Verified Colombia Cards */}
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 14, marginTop: 16 }}>
            {stats.map((st, idx) => (
              <div
                key={idx}
                style={{
                  background: COLORS.paper,
                  border: `1px solid ${COLORS.line}`,
                  borderRadius: 12,
                  padding: "16px 18px",
                }}
              >
                <div style={{ fontFamily: FONTS.mono, fontSize: 11.5, fontWeight: 700, color: COLORS.inkMuted }}>
                  {st.lbl}
                </div>
                <div
                  style={{
                    fontFamily: FONTS.mono,
                    fontSize: 30,
                    fontWeight: 800,
                    color: COLORS.brand,
                    marginTop: 6,
                    letterSpacing: -0.8,
                  }}
                >
                  {st.val}
                </div>
                <div style={{ fontSize: 13.8, color: COLORS.inkMid, marginTop: 5, fontWeight: 500 }}>
                  {st.sub}
                </div>
              </div>
            ))}
          </div>

          <div
            style={{
              marginTop: 14,
              background: "#EAF4EE",
              border: `1px solid ${COLORS.brandLine}`,
              borderRadius: 10,
              padding: "10px 16px",
              fontFamily: FONTS.mono,
              fontSize: 12.6,
              fontWeight: 600,
              color: COLORS.ink,
            }}
          >
            Regra: <strong>rules/international_eudr_demo.yaml</strong> · SHA-256 verificável · Leticia p50: <strong>75,7 ms</strong>
          </div>
        </div>

        {/* Right: 9 UN DPGA Indicators Matrix */}
        <div
          style={{
            background: COLORS.surface,
            border: `1px solid ${COLORS.lineStrong}`,
            borderRadius: 16,
            padding: "22px 24px",
            display: "flex",
            flexDirection: "column",
            justifyContent: "space-between",
            boxShadow: SHADOWS.card,
            opacity: rightSp,
            transform: `translateY(${interpolate(rightSp, [0, 1], [14, 0])}px)`,
          }}
        >
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8 }}>
            <span style={{ fontFamily: FONTS.display, fontSize: 22, fontWeight: 800, color: COLORS.ink }}>
              9 Indicadores UN DPGA
            </span>
            <span
              style={{
                fontFamily: FONTS.mono,
                fontSize: 12,
                fontWeight: 700,
                color: COLORS.brand,
                background: "#EAF4EE",
                padding: "4px 12px",
                borderRadius: 999,
              }}
            >
              9 / 9 ATENDIDOS
            </span>
          </div>

          <div style={{ display: "grid", gridTemplateColumns: "1fr", gap: 7, flex: 1, justifyContent: "center" }}>
            {indicators.map((ind) => (
              <div
                key={ind.id}
                style={{
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "space-between",
                  gap: 12,
                  background: COLORS.paper,
                  border: `1px solid ${COLORS.line}`,
                  borderRadius: 9,
                  padding: "8px 14px",
                }}
              >
                <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
                  <span style={{ fontFamily: FONTS.mono, fontSize: 12.5, fontWeight: 800, color: COLORS.brand }}>
                    ✓ {ind.id}
                  </span>
                  <span style={{ fontSize: 14.5, fontWeight: 700, color: COLORS.ink }}>{ind.name}</span>
                </div>
                <span style={{ fontFamily: FONTS.mono, fontSize: 12, color: COLORS.inkMuted }}>
                  {ind.ev}
                </span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </AbsoluteFill>
  );
};

/* ============================================================================
 * P06: TCO, MODELO RED HAT, 57 TESTES & PONTE PARA O PROTÓTIPO (#0D1B16)
 * ============================================================================ */
const SceneP06NegocioTcoCta: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const s0 = spring({ frame, fps, config: { damping: 22, stiffness: 95 } });
  const roadSp = spring({ frame: frame - 38, fps, config: { damping: 20, stiffness: 100 } });
  const ctaSp = spring({ frame: frame - 54, fps, config: { damping: 20, stiffness: 100 } });

  const topCards = [
    {
      eyebrow: "LICENÇA & TCO PILOTO GOVERNO",
      title: "GPL-3.0 · R$ 49,5 mil",
      desc: "GPL-3.0-or-later aderente à Cláusula 12 (§§12.1 e 12.5) e ao Briefing Oficial. Zero GPU, zero LLM pago, compatível com dsp-*.",
      delay: 10,
    },
    {
      eyebrow: "MODELO RED HAT · CAUDA LONGA",
      title: "PIX R$ 149–199 + Coops.",
      desc: "Núcleo 100% gratuito. Dossiê Expresso PIX (R$ 149–199) + Managed Service Cooperativas (R$ 1,5k–6k/mês) · breakeven 14 clientes · margem op. 55–65%.",
      delay: 20,
    },
    {
      eyebrow: "ENGENHARIA AUDITADA",
      title: "57 Testes · 36,58 ms",
      desc: "55 testes nativos verdes + 2 opt-in (SeaweedFS 4.58 + PyQGIS 4.4.1). 40 consultas em 36,58 ms e prova forense Zero-Data-Egress.",
      delay: 30,
    },
  ];

  const roadmap = [
    {
      weeks: "DIAS 1–30",
      title: "Pilotos Cooperativas + S3",
      detail: "3–5 cooperativas (Zero-Data-Egress + Bônus Verde) e paridade read-only no SeaweedFS oficial.",
    },
    {
      weeks: "DIAS 31–60",
      title: "ACT OEMA & OGC TEAM Engine",
      detail: "1 ACT com OEMA para integrar ASVs estaduais + Docker assinado, DuckDB-WASM e suíte OGC.",
    },
    {
      weeks: "DIAS 61–90",
      title: "Escala & UN DPGA Registry",
      detail: "Registro formal no UN DPGA Registry e consolidação comercial antes do D-20 EUDR / D-21 CMN 5.303.",
    },
  ];

  return (
    <AbsoluteFill
      style={{
        background: COLORS.darkBg,
        padding: "84px 84px 128px",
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
        <Eyebrow text="BEM PÚBLICO DIGITAL · MODELO RED HAT · SUSTENTABILIDADE & FASE 2" dark dotColor="#22C55E" />
        <div style={{ display: "flex", alignItems: "center", gap: 18, marginTop: 14 }}>
          <BrandMark size={50} dark />
          <h1
            style={{
              fontFamily: FONTS.display,
              fontSize: 56,
              fontWeight: 800,
              color: COLORS.chalk,
              margin: 0,
              letterSpacing: -1.6,
              lineHeight: 1.04,
            }}
          >
            Claraterra <span style={{ color: COLORS.sage }}>· InovaCAR</span>
          </h1>
        </div>
      </div>

      {/* 3 Executive Business / TCO Cards */}
      <div
        style={{
          position: "relative",
          zIndex: 2,
          display: "grid",
          gridTemplateColumns: "repeat(3, 1fr)",
          gap: 22,
          width: "100%",
        }}
      >
        {topCards.map((c, i) => {
          const sp = spring({ frame: frame - c.delay, fps, config: { damping: 20, stiffness: 105 } });
          return (
            <div
              key={i}
              style={{
                background: COLORS.darkSurface,
                border: `1px solid ${COLORS.darkLineStrong}`,
                borderRadius: 14,
                padding: "22px 24px",
                textAlign: "left",
                opacity: sp,
                transform: `translateY(${interpolate(sp, [0, 1], [14, 0])}px)`,
              }}
            >
              <Eyebrow text={c.eyebrow} dark dotColor={COLORS.sage} />
              <div
                style={{
                  fontFamily: FONTS.display,
                  fontSize: 27,
                  fontWeight: 800,
                  color: COLORS.chalk,
                  letterSpacing: -0.6,
                  marginTop: 10,
                }}
              >
                {c.title}
              </div>
              <div style={{ fontSize: 15.2, color: COLORS.chalkMuted, marginTop: 8, lineHeight: 1.44 }}>
                {c.desc}
              </div>
            </div>
          );
        })}
      </div>

      {/* 90-Day Phase 2 Roadmap */}
      <div
        style={{
          position: "relative",
          zIndex: 2,
          width: "100%",
          background: "rgba(19, 37, 31, 0.78)",
          border: `1px solid ${COLORS.darkLineStrong}`,
          borderRadius: 14,
          padding: "18px 24px",
          opacity: roadSp,
          transform: `translateY(${interpolate(roadSp, [0, 1], [12, 0])}px)`,
        }}
      >
        <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 14 }}>
          <Eyebrow text="PLANO DE ACELERAÇÃO FASE 2 (90 DIAS · MAR–JUN 2027)" dark dotColor="#22C55E" />
          <span style={{ fontFamily: FONTS.mono, fontSize: 12, fontWeight: 600, color: COLORS.chalkMuted }}>
            Breakeven 14 clientes · Margem op. 55–65% · ACT/CPSI OEMAs
          </span>
        </div>

        <div
          style={{
            display: "grid",
            gridTemplateColumns: "1fr 24px 1fr 24px 1fr",
            alignItems: "center",
            gap: 10,
            textAlign: "left",
          }}
        >
          {roadmap.map((step, idx) => (
            <React.Fragment key={step.weeks}>
              <div
                style={{
                  background: "rgba(13, 27, 22, 0.72)",
                  border: `1px solid ${COLORS.darkLine}`,
                  borderRadius: 10,
                  padding: "14px 16px",
                }}
              >
                <div style={{ fontFamily: FONTS.mono, fontSize: 11.5, fontWeight: 700, color: COLORS.sage, letterSpacing: 1.2 }}>
                  {step.weeks}
                </div>
                <div style={{ fontFamily: FONTS.display, fontSize: 19, fontWeight: 800, color: COLORS.chalk, marginTop: 4 }}>
                  {step.title}
                </div>
                <div style={{ fontSize: 13.8, color: COLORS.chalkMuted, marginTop: 5, lineHeight: 1.38 }}>
                  {step.detail}
                </div>
              </div>
              {idx < roadmap.length - 1 && (
                <div style={{ textAlign: "center", fontFamily: FONTS.mono, fontSize: 20, fontWeight: 700, color: COLORS.sage }}>
                  →
                </div>
              )}
            </React.Fragment>
          ))}
        </div>
      </div>

      {/* CTA + Bridge to Video 2 */}
      <div
        style={{
          position: "relative",
          zIndex: 2,
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          gap: 10,
          opacity: ctaSp,
          transform: `translateY(${interpolate(ctaSp, [0, 1], [12, 0])}px)`,
        }}
      >
        <div
          style={{
            display: "inline-flex",
            alignItems: "center",
            gap: 18,
            background: COLORS.chalk,
            color: COLORS.ink,
            borderRadius: 999,
            padding: "14px 36px",
            fontSize: 19.5,
            fontWeight: 700,
          }}
        >
          <span style={{ fontFamily: FONTS.mono, color: COLORS.brand }}>
            https://proposal.contardi.dev/
          </span>
          <span style={{ color: COLORS.lineStrong }}>|</span>
          <span style={{ fontFamily: FONTS.mono, fontSize: 17, color: COLORS.inkMid }}>
            github.com/urielcontardi/claraterra
          </span>
          <span style={{ color: COLORS.lineStrong }}>|</span>
          <span>Vídeo 2: Protótipo ao vivo →</span>
        </div>
      </div>
    </AbsoluteFill>
  );
};

export interface VideoProps {
  voiceEnabled?: boolean;
}

export const ClaraterraPitchFinal: React.FC<VideoProps> = ({ voiceEnabled = true }) => {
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
      case "P01_gancho_d20_d21":
        return <SceneP01GanchoD20D21 />;
      case "P02_slide_hoje":
        return <SceneP02SlideHoje durationInFrames={durationInFrames} />;
      case "P03_slide_arquitetura_claraterra":
        return <SceneP03SlideArquitetura durationInFrames={durationInFrames} />;
      case "P04_sete_camadas_e_bonus":
        return <SceneP04SeteCamadasBonus durationInFrames={durationInFrames} />;
      case "P05_dpg_global_colombia":
        return <SceneP05DpgGlobalColombia />;
      case "P06_negocio_tco_cta":
        return <SceneP06NegocioTcoCta />;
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
            Claraterra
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
              fontSize: 21,
              fontWeight: 500,
              padding: "11px 28px",
              borderRadius: 10,
              textAlign: "center",
              lineHeight: 1.36,
              maxWidth: 1540,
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
