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

const PITCH_DARK_SCENES = new Set(["P01_gancho", "P06_tco_escala_cta"]);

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

/* ============================================================================
 * P01: GANCHO DE IMPACTO (#0D1B16) — ESCALA REAL + FILA DE 6,27M + CAR-ZEROLOAD
 * ============================================================================ */
const SceneP01Gancho: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const s0 = spring({ frame, fps, config: { damping: 22, stiffness: 95 } });
  const imoveis = Math.min(
    8453552,
    Math.round(interpolate(frame, [8, 48], [0, 8453552], { extrapolateRight: "clamp" }))
  );
  const hectares = Math.min(
    840.6,
    interpolate(frame, [14, 56], [0, 840.6], { extrapolateRight: "clamp" })
  );
  const fila = Math.min(
    6.27,
    interpolate(frame, [20, 62], [0, 6.27], { extrapolateRight: "clamp" })
  );

  const fmtInt = (n: number) => n.toString().replace(/\B(?=(\d{3})+(?!\d))/g, ".");

  const metrics = [
    {
      eyebrow: "BASE NACIONAL · 27 ESTADOS",
      val: fmtInt(imoveis),
      lbl: "Imóveis rurais reais integrados",
      sub: "Snapshot SICAR das 27 UFs em 3,40 GiB GeoParquet ZSTD",
      tone: "default" as const,
      delay: 10,
    },
    {
      eyebrow: "TERRITÓRIO CADASTRADO",
      val: `${hectares.toFixed(1).replace(".", ",")}M ha`,
      lbl: "Hectares em todo o Brasil",
      sub: "Organizados para consulta seletiva e espacial em ms",
      tone: "default" as const,
      delay: 22,
    },
    {
      eyebrow: "PASSIVO EM FILA · GARGALO",
      val: `${fila.toFixed(2).replace(".", ",")}M`,
      lbl: "Cadastros aguardando análise",
      sub: "Idade média de 7,9 anos (7,89 anos no snapshot nacional)",
      tone: "alert" as const,
      delay: 34,
    },
    {
      eyebrow: "INOVACAR · DESAFIO 3",
      val: "CAR-ZeroLoad",
      lbl: "Consulta seletiva e aberta",
      sub: "GPL-3.0 · read-only sobre o SeaweedFS S3 oficial",
      tone: "brand" as const,
      delay: 46,
    },
  ];

  return (
    <AbsoluteFill
      style={{
        background: COLORS.darkBg,
        padding: "106px 88px 134px",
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
        <Eyebrow text="INOVACAR · CICLO 1 · FASE 1 · DESAFIO 3 · PITCH EXECUTIVO" dark />
        <div style={{ display: "flex", alignItems: "center", gap: 18, marginTop: 22 }}>
          <BrandMark size={54} dark />
          <span
            style={{
              fontFamily: FONTS.display,
              fontSize: 36,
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
            fontSize: 60,
            fontWeight: 800,
            color: COLORS.chalk,
            margin: "18px 0 20px",
            lineHeight: 1.07,
            letterSpacing: -1.6,
            maxWidth: 1680,
          }}
        >
          8.453.552 imóveis reais em 27 estados —
          <br />
          acesso <span style={{ color: COLORS.sage }}>seletivo, aberto e em milissegundos.</span>
        </h1>

        <p
          style={{
            fontSize: 22.5,
            color: COLORS.chalkMuted,
            maxWidth: 1420,
            margin: 0,
            lineHeight: 1.48,
          }}
        >
          São <strong style={{ color: COLORS.chalk, fontWeight: 600 }}>840,6 milhões de hectares</strong> cadastrados e{" "}
          <strong style={{ color: "#FCA5A5", fontWeight: 600 }}>6,27 milhões de imóveis na fila</strong> (média de 7,9 anos).
          O <strong style={{ color: COLORS.chalk, fontWeight: 600 }}>CAR-ZeroLoad</strong> destrava consultas seletivas sobre o próprio SeaweedFS S3 oficial.
        </p>
      </div>

      <div
        style={{
          position: "relative",
          zIndex: 2,
          borderTop: `1px solid ${COLORS.darkLineStrong}`,
          paddingTop: 30,
          display: "grid",
          gridTemplateColumns: "repeat(4, 1fr)",
          gap: 22,
        }}
      >
        {metrics.map((m, i) => {
          const sp = spring({
            frame: frame - m.delay,
            fps,
            config: { damping: 20, stiffness: 100 },
          });
          const isBrand = m.tone === "brand";
          const isAlert = m.tone === "alert";
          return (
            <div
              key={i}
              style={{
                background: COLORS.darkSurface,
                border: isBrand
                  ? `1.5px solid ${COLORS.darkLineStrong}`
                  : isAlert
                  ? "1.5px solid rgba(252, 165, 165, 0.30)"
                  : `1px solid ${COLORS.darkLine}`,
                borderRadius: 14,
                padding: "24px 24px",
                opacity: sp,
                transform: `translateY(${interpolate(sp, [0, 1], [18, 0])}px)`,
              }}
            >
              <Eyebrow
                text={m.eyebrow}
                dark
                dotColor={isBrand ? COLORS.sage : isAlert ? "#F87171" : undefined}
              />
              <div
                style={{
                  fontFamily: isBrand ? FONTS.display : FONTS.mono,
                  fontVariantNumeric: "tabular-nums",
                  fontSize: isBrand ? 36 : 42,
                  fontWeight: 700,
                  color: isBrand ? COLORS.sage : isAlert ? "#FCA5A5" : COLORS.chalk,
                  letterSpacing: -1.1,
                  marginTop: 14,
                  lineHeight: 1.08,
                }}
              >
                {m.val}
              </div>
              <div
                style={{
                  fontSize: 18.5,
                  fontWeight: 600,
                  color: COLORS.chalk,
                  marginTop: 11,
                }}
              >
                {m.lbl}
              </div>
              <div
                style={{
                  fontSize: 14.8,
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
 * P02: A DOR REAL — POR QUE O PROBLEMA AINDA EXISTE (ABISMO DO TUDO-OU-NADA)
 * ============================================================================ */
const SceneP02DorReal: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const enter = spring({ frame, fps, config: { damping: 22, stiffness: 100 } });
  const c1 = spring({ frame: frame - 12, fps, config: { damping: 20, stiffness: 105 } });
  const c2 = spring({ frame: frame - 82, fps, config: { damping: 20, stiffness: 105 } });
  const c3 = spring({ frame: frame - 165, fps, config: { damping: 18, stiffness: 100 } });

  const columns = [
    {
      sp: c1,
      eyebrow: "O QUE JÁ FUNCIONA HOJE",
      title: "consulta.car.gov.br (dsp-*)",
      subtitle: "Resolve bem a consulta humana individual",
      tone: "neutral" as const,
      points: [
        "Mapa amarelo WMS 1-a-1 para conferência manual de imóveis",
        "Pacotes estaduais completos publicados no SeaweedFS S3",
        "Código aberto (Rural-Environmental-Registry · GPL-3.0)",
        "Base institucional sólida que NÃO precisa ser substituída",
      ],
    },
    {
      sp: c2,
      eyebrow: "O ABISMO DO TUDO-OU-NADA",
      title: "Onde o Ecossistema Trava",
      subtitle: "Sem caminho intermediário para uso analítico",
      tone: "problem" as const,
      points: [
        "WAF / CAPTCHA bloqueia rotinas técnicas e acesso programático",
        "Recorte por município, data ou área exige baixar o estado inteiro",
        "Sem análise em lote (0 CPF) para bancos, cooperativas e OEMAs",
        "Sem GeoParquet 1.1 colunar nem OGC API Features (/ogc)",
      ],
    },
    {
      sp: c3,
      eyebrow: "PONTE · CAR-ZEROLOAD",
      title: "Acesso Seletivo Read-Only",
      subtitle: "Acoplado ao SeaweedFS S3 oficial sem sistema paralelo",
      tone: "brand" as const,
      points: [
        "Recortes multi-atributo e espaciais filtrados no servidor em ms",
        "HTTP Range 206 lendo só 3,31% em SeaweedFS 4.58 real",
        "Pré-triagem em lote com GeoID (0 CPF) + auditoria HMAC-SHA256",
        "GeoParquet 1.1 (PyQGIS/GDAL · EPSG:4674) + OGC + Piloto MT",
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
        <Eyebrow text="DIAGNÓSTICO HONESTO · POR QUE O GARGALO DO DESAFIO 3 AINDA EXISTE" />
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
          Do mapa <span style={{ color: COLORS.inkMuted }}>1-a-1</span> ao{" "}
          <span style={{ color: "#B91C1C" }}>abismo do tudo-ou-nada</span>
        </h2>
        <p style={{ fontSize: 19.5, color: COLORS.inkMuted, margin: 0, maxWidth: 1620, lineHeight: 1.42 }}>
          Reconhecemos o mérito do <strong style={{ color: COLORS.ink }}>consulta.car.gov.br (dsp-*)</strong> e resolvemos a lacuna exata: recortes filtrados, lotes sem CPF, QGIS/OGC e acesso programático.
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
          "Sem substituir o SICAR / dsp-*",
          "Read-only no SeaweedFS S3 oficial",
          "GPL-3.0 · LGPD v2 (HMAC-SHA256)",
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
 * P03: SLIDE A — HOJE · O GARGALO REAL (4 DIAGRAMAS SVG LIMPOS, SEM EXAGEROS)
 * ============================================================================ */
const SceneP03SlideHoje: React.FC<{ durationInFrames: number }> = ({ durationInFrames }) => {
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
      title: "WMS 1-a-1 vs. Lote",
      subtitle: "consulta.car.gov.br",
      metric: "WAF / CAPTCHA",
      metricDetail: "trava automação",
      delay: 6,
      startSec: 0,
      endSec: stepDur,
      alert: false,
      renderDiagram: (active: boolean) => <DiagramOldRequest active={active} />,
    },
    {
      num: "02",
      title: "Pacote Estadual S3",
      subtitle: ".gpkg / .csv + GeoServer",
      metric: "100% da UF",
      metricDetail: "sem índice colunar",
      delay: 16,
      startSec: stepDur,
      endSec: stepDur * 2,
      alert: false,
      renderDiagram: (active: boolean) => <DiagramOldMonolithWfs active={active} />,
    },
    {
      num: "03",
      title: "Filtro na Ponta",
      subtitle: "Download integral → GIS",
      metric: "> 99% excedente",
      metricDetail: "sem pré-filtragem",
      delay: 26,
      startSec: stepDur * 2,
      endSec: stepDur * 3,
      alert: false,
      renderDiagram: (active: boolean) => <DiagramOldWfsLocalFilter active={active} />,
    },
    {
      num: "04",
      title: "Tudo-ou-Nada",
      subtitle: "Sem meio-termo aberto",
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
            <span style={{ color: "#B91C1C" }}>nenhum meio-termo seletivo</span>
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
          <strong style={{ color: COLORS.ink }}>barreira WAF/CAPTCHA</strong> na automação
        </span>
      </div>
    </AbsoluteFill>
  );
};

/* ============================================================================
 * P04: SLIDE B — NOSSA ARQUITETURA: 4 CAMADAS SOBRE O SEAWEEDFS S3 OFICIAL
 * Números 100% sincronizados com data/benchmarks/benchmark_results.json (20/12 15:22 UTC)
 * ============================================================================ */
const SceneP04SlideArquitetura: React.FC<{ durationInFrames: number }> = ({ durationInFrames }) => {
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
      title: "HTTP Range 206 + BBOX",
      subtitle: "SeaweedFS 4.58 real",
      metric: "Só 3,31% lido",
      metricDetail: "6,76 MB → 13,2 KB AP",
      delay: 26,
      startSec: stepDur * 2,
      endSec: stepDur * 3,
      renderDiagram: (active: boolean) => <DiagramBboxRange active={active} />,
    },
    {
      num: "04",
      title: "DuckDB Pool + Cache LRU",
      subtitle: "OGC (/ogc) + Piloto MT",
      metric: "36,58 ms (40×)",
      metricDetail: "0,72 ms/req · IBAMA/FUNAI",
      delay: 36,
      startSec: stepDur * 3,
      endSec: 55,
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
                        fontSize: 23,
                        fontWeight: 800,
                        color: COLORS.ink,
                        letterSpacing: -0.6,
                        lineHeight: 1.08,
                      }}
                    >
                      {stage.title}
                    </div>
                    <div style={{ fontSize: 13.6, fontWeight: 600, color: "#64748B", marginTop: 3 }}>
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
                      fontSize: 15,
                      fontWeight: 700,
                      color: COLORS.brand,
                    }}
                  >
                    {stage.metric}
                  </span>
                  <span style={{ fontSize: 12.2, fontWeight: 600, color: "#334155" }}>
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
          padding: "11px 22px",
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          gap: 16,
          fontFamily: FONTS.mono,
          fontSize: 13,
          fontWeight: 600,
          color: COLORS.inkMid,
          opacity: footerSp,
        }}
      >
        <span style={{ display: "inline-flex", alignItems: "center", gap: 8 }}>
          <span style={{ width: 7, height: 7, borderRadius: 99, background: COLORS.brand }} />
          <strong style={{ color: COLORS.ink }}>SeaweedFS 4.58 real:</strong> 18 GETs 206 · 3,31% lido
        </span>
        <span style={{ color: COLORS.lineStrong }}>·</span>
        <span>
          <strong style={{ color: COLORS.brand }}>Benchmark 20/12:</strong> MG 104,53 ms · MT 38,75 ms · Lote 374,27 ms
        </span>
        <span style={{ color: COLORS.lineStrong }}>·</span>
        <span>
          <strong style={{ color: COLORS.ink }}>40 cons.:</strong> 1.035,54 ms → 36,58 ms (0,72 ms/req)
        </span>
      </div>
    </AbsoluteFill>
  );
};

/* ============================================================================
 * P05: IMPACTO NOS 3 PÚBLICOS (SLIDE EDITORIAL PURO — ZERO CLIPES DE TELA!)
 * ============================================================================ */
const AudienceGlyph: React.FC<{ kind: "gov" | "gis" | "bank" }> = ({ kind }) => {
  if (kind === "gov") {
    return (
      <svg width="44" height="44" viewBox="0 0 44 44" fill="none">
        <rect width="44" height="44" rx="11" fill={COLORS.brandTint} />
        <path d="M22 10L34 16H10L22 10Z" stroke={COLORS.brand} strokeWidth="2.1" strokeLinejoin="round" />
        <path d="M13 19V29M19 19V29M25 19V29M31 19V29" stroke={COLORS.brand} strokeWidth="2.1" strokeLinecap="round" />
        <path d="M10 32H34" stroke={COLORS.brand} strokeWidth="2.3" strokeLinecap="round" />
      </svg>
    );
  }
  if (kind === "gis") {
    return (
      <svg width="44" height="44" viewBox="0 0 44 44" fill="none">
        <rect width="44" height="44" rx="11" fill={COLORS.brandTint} />
        <polygon points="22,11 34,17 22,23 10,17" fill="#DCFCE7" stroke={COLORS.brand} strokeWidth="2" strokeLinejoin="round" />
        <path d="M10 23L22 29L34 23" stroke={COLORS.brand} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
        <path d="M10 28.5L22 34.5L34 28.5" stroke={COLORS.brand} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
    );
  }
  return (
    <svg width="44" height="44" viewBox="0 0 44 44" fill="none">
      <rect width="44" height="44" rx="11" fill={COLORS.brandTint} />
      <path
        d="M22 10L33 15V23.5C33 29.8 28.1 33.8 22 36C15.9 33.8 11 29.8 11 23.5V15L22 10Z"
        fill="#DCFCE7"
        stroke={COLORS.brand}
        strokeWidth="2"
        strokeLinejoin="round"
      />
      <path d="M17.5 23L20.5 26L27 19.5" stroke={COLORS.brand} strokeWidth="2.3" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
};

const SceneP05ImpactoEcossistema: React.FC<{ durationInFrames: number }> = ({ durationInFrames }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const sec = frame / fps;
  const totalSec = durationInFrames / fps;
  const third = totalSec / 3;

  const enter = spring({ frame, fps, config: { damping: 22, stiffness: 100 } });
  const footerSp = spring({ frame: frame - 48, fps, config: { damping: 20, stiffness: 105 } });

  const audiences = [
    {
      kind: "gov" as const,
      eyebrow: "SETOR PÚBLICO · GESTÃO & CONTROLE",
      title: "Governo (MGI / SFB / OEMAs)",
      kpi: "9.943 imóveis",
      kpiSub: "Piloto ambiental MT · EPSG:6933",
      pills: ["IBAMA 989", "FUNAI 29", "ICMBio 72"],
      flowLabel: "COBERTURA VERIFICADA NO PILOTO MT",
      flowSteps: ["SeaweedFS S3 (3,31%)", "EPSG:6933", "SHA-256"],
      points: [
        "Menos egress e carga no SeaweedFS S3 oficial (leitura parcial HTTP 206)",
        "Painel Gargalos do CAR nas 27 UFs (6,27M na fila · média 7,89 anos)",
        "Cruzamento auditável IBAMA/FUNAI/ICMBio sem substituir a análise oficial",
      ],
      delay: 10,
      startSec: 0,
      endSec: third,
    },
    {
      kind: "gis" as const,
      eyebrow: "CIÊNCIA DE DADOS & GEOPROCESSAMENTO",
      title: "Pesquisa & GIS",
      kpi: "5.571 IBGE",
      kpiSub: "NLP determinístico offline · 0 LLM pago",
      pills: ["PyQGIS 4.4.1", "GDAL 3.13.3", "EPSG:4674"],
      flowLabel: "FLUXO ANALÍTICO ABERTO E AUDITÁVEL",
      flowSteps: ["PT-BR Offline", "SQL Auditável", "GeoParquet / OGC"],
      points: [
        "Exportação seletiva em GeoParquet 1.1, GeoJSON e CSV + OGC (/ogc)",
        "Busca determinística nos 5.571 municípios IBGE com SQL visível na tela",
        "Benchmark 20/12: recorte MG em 104,53 ms e consulta espacial MT em 38,75 ms",
      ],
      delay: 24,
      startSec: third,
      endSec: third * 2,
    },
    {
      kind: "bank" as const,
      eyebrow: "CRÉDITO RURAL & RASTREABILIDADE",
      title: "Bancos, Cooperativas & Cadeias",
      kpi: "0 CPF · 374,27 ms",
      kpiSub: "Lote cadastral de 50 imóveis / 3 UFs",
      pills: ["LGPD v2 HMAC", "CMN 5.081", "EUDR"],
      flowLabel: "PRÉ-TRIAGEM EM LOTE COM PRIVACIDADE",
      flowSteps: ["50 CARs / 3 UFs", "GeoID (0 CPF)", "Log HMAC"],
      points: [
        "Pré-triagem cadastral em lote com GeoID geométrico e zero CPF na resposta",
        "Trilha de auditoria LGPD v2 com pseudonimização HMAC-SHA256 rotacionável",
        "Base aberta pronta para conectores corporativos CMN nº 5.081 e EUDR",
      ],
      delay: 38,
      startSec: third * 2,
      endSec: 60,
    },
  ];

  return (
    <AbsoluteFill
      style={{
        padding: "84px 72px 132px",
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
          transform: `translateY(${interpolate(enter, [0, 1], [12, 0])}px)`,
        }}
      >
        <div>
          <Eyebrow text="IMPACTO COMPROVADO NOS 3 PÚBLICOS DO DESAFIO 3" dotColor={COLORS.brand} />
          <h2
            style={{
              fontFamily: FONTS.display,
              fontSize: 47,
              fontWeight: 800,
              color: COLORS.ink,
              margin: "10px 0 6px",
              letterSpacing: -1.35,
              lineHeight: 1.07,
            }}
          >
            Valor mensurável para{" "}
            <span style={{ color: COLORS.brand }}>governo, ciência e crédito rural</span>
          </h2>
        </div>

        <div
          style={{
            background: COLORS.surface,
            border: `1px solid ${COLORS.brandLine}`,
            borderRadius: 999,
            padding: "9px 20px",
            fontFamily: FONTS.mono,
            fontSize: 13.2,
            fontWeight: 700,
            color: COLORS.brand,
            boxShadow: SHADOWS.card,
            whiteSpace: "nowrap",
          }}
        >
          34 testes (32 nativos + 2 opt-in) · Paridade 100%
        </div>
      </div>

      {/* 3 Editorial Audience Cards */}
      <div
        style={{
          flex: 1,
          display: "grid",
          gridTemplateColumns: "repeat(3, 1fr)",
          gap: 24,
          alignItems: "stretch",
          minHeight: 0,
        }}
      >
        {audiences.map((aud, idx) => {
          const sp = spring({
            frame: frame - aud.delay,
            fps,
            config: { damping: 20, stiffness: 105 },
          });
          const isActive = sec >= aud.startSec && sec < aud.endSec;
          return (
            <div
              key={idx}
              style={{
                position: "relative",
                overflow: "hidden",
                background: COLORS.surface,
                border: isActive
                  ? `2px solid ${COLORS.brand}`
                  : `1px solid ${COLORS.lineStrong}`,
                borderRadius: 16,
                padding: "26px 26px 22px",
                display: "flex",
                flexDirection: "column",
                justifyContent: "space-between",
                boxShadow: isActive ? SHADOWS.cardElevated : SHADOWS.card,
                opacity: sp,
                transform: `translateY(${interpolate(sp, [0, 1], [16, 0]) + (isActive ? -3 : 0)}px)`,
              }}
            >
              <div
                style={{
                  position: "absolute",
                  top: 0,
                  left: 0,
                  right: 0,
                  height: isActive ? 5 : 3,
                  background: isActive ? COLORS.brand : "#BBF7D0",
                }}
              />

              <div>
                <div style={{ display: "flex", alignItems: "center", gap: 14 }}>
                  <AudienceGlyph kind={aud.kind} />
                  <div>
                    <Eyebrow text={aud.eyebrow} />
                    <div
                      style={{
                        fontFamily: FONTS.display,
                        fontSize: 25,
                        fontWeight: 800,
                        color: COLORS.ink,
                        letterSpacing: -0.6,
                        marginTop: 4,
                        lineHeight: 1.12,
                      }}
                    >
                      {aud.title}
                    </div>
                  </div>
                </div>

                {/* Big KPI Plate */}
                <div
                  style={{
                    marginTop: 20,
                    background: isActive ? COLORS.brandTint : COLORS.surfaceTint,
                    border: `1px solid ${isActive ? COLORS.brandLine : COLORS.line}`,
                    borderRadius: 12,
                    padding: "16px 18px",
                  }}
                >
                  <div
                    style={{
                      fontFamily: FONTS.mono,
                      fontVariantNumeric: "tabular-nums",
                      fontSize: 32,
                      fontWeight: 800,
                      color: COLORS.brand,
                      letterSpacing: -0.9,
                      lineHeight: 1.1,
                    }}
                  >
                    {aud.kpi}
                  </div>
                  <div
                    style={{
                      fontSize: 14,
                      fontWeight: 600,
                      color: COLORS.inkMid,
                      marginTop: 5,
                    }}
                  >
                    {aud.kpiSub}
                  </div>
                </div>

                {/* Evidence Pills */}
                <div style={{ display: "flex", flexWrap: "wrap", gap: 8, marginTop: 14 }}>
                  {aud.pills.map((pill) => (
                    <span
                      key={pill}
                      style={{
                        fontFamily: FONTS.mono,
                        fontSize: 12.5,
                        fontWeight: 700,
                        color: COLORS.ink,
                        background: COLORS.paper,
                        border: `1px solid ${COLORS.lineStrong}`,
                        borderRadius: 999,
                        padding: "5px 13px",
                      }}
                    >
                      {pill}
                    </span>
                  ))}
                </div>

                {/* Mini Architecture / Value Flow Strip */}
                <div
                  style={{
                    marginTop: 18,
                    background: COLORS.paper,
                    border: `1px solid ${COLORS.line}`,
                    borderRadius: 11,
                    padding: "13px 14px",
                  }}
                >
                  <div
                    style={{
                      fontFamily: FONTS.mono,
                      fontSize: 10.5,
                      fontWeight: 700,
                      letterSpacing: 1.2,
                      color: COLORS.inkMuted,
                      marginBottom: 9,
                    }}
                  >
                    {aud.flowLabel}
                  </div>
                  <div
                    style={{
                      display: "flex",
                      alignItems: "center",
                      justifyContent: "space-between",
                      gap: 6,
                    }}
                  >
                    {aud.flowSteps.map((step, sIdx) => (
                      <React.Fragment key={step}>
                        <span
                          style={{
                            flex: 1,
                            textAlign: "center",
                            background: sIdx === aud.flowSteps.length - 1 ? COLORS.brand : COLORS.surface,
                            color: sIdx === aud.flowSteps.length - 1 ? COLORS.surface : COLORS.ink,
                            border: sIdx === aud.flowSteps.length - 1 ? "none" : `1px solid ${COLORS.lineStrong}`,
                            borderRadius: 7,
                            padding: "7px 6px",
                            fontFamily: FONTS.mono,
                            fontSize: 11.2,
                            fontWeight: 700,
                            whiteSpace: "nowrap",
                          }}
                        >
                          {step}
                        </span>
                        {sIdx < aud.flowSteps.length - 1 && (
                          <span style={{ fontFamily: FONTS.mono, fontSize: 13, fontWeight: 700, color: COLORS.brand }}>
                            →
                          </span>
                        )}
                      </React.Fragment>
                    ))}
                  </div>
                </div>
              </div>

              {/* Verified Bullet List */}
              <div
                style={{
                  display: "flex",
                  flexDirection: "column",
                  marginTop: 18,
                  borderTop: `1px solid ${COLORS.line}`,
                }}
              >
                {aud.points.map((pt, pIdx) => (
                  <div
                    key={pIdx}
                    style={{
                      display: "flex",
                      alignItems: "flex-start",
                      gap: 10,
                      padding: "14px 0",
                      borderBottom: pIdx < aud.points.length - 1 ? `1px solid ${COLORS.line}` : "none",
                    }}
                  >
                    <span
                      style={{
                        fontFamily: FONTS.mono,
                        fontSize: 14.5,
                        fontWeight: 700,
                        color: COLORS.brand,
                        marginTop: 2,
                        flexShrink: 0,
                      }}
                    >
                      ✓
                    </span>
                    <span
                      style={{
                        fontSize: 16.5,
                        color: COLORS.inkMid,
                        fontWeight: 500,
                        lineHeight: 1.4,
                      }}
                    >
                      {pt}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          );
        })}
      </div>

      {/* Bottom Transparency Strip */}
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
          fontSize: 13.2,
          fontWeight: 600,
          color: COLORS.inkMid,
          opacity: footerSp,
        }}
      >
        <span style={{ display: "inline-flex", alignItems: "center", gap: 8 }}>
          <span style={{ width: 7, height: 7, borderRadius: 99, background: COLORS.brand }} />
          <strong style={{ color: COLORS.ink }}>Transparência:</strong> rótulos de pré-triagem explicáveis
        </span>
        <span style={{ color: COLORS.lineStrong }}>·</span>
        <span>GeoID geométrico auxiliar (0 CPF na API)</span>
        <span style={{ color: COLORS.lineStrong }}>·</span>
        <span>
          <strong style={{ color: COLORS.brand }}>Sem substituir</strong> o SICAR nem pareceres oficiais
        </span>
      </div>
    </AbsoluteFill>
  );
};

/* ============================================================================
 * P06: TCO, MODELO DE NEGÓCIO, FASE 2 (12 SEM.) & PONTE PARA O PROTÓTIPO (#0D1B16)
 * ============================================================================ */
const SceneP06TcoEscalaCta: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const s0 = spring({ frame, fps, config: { damping: 22, stiffness: 95 } });
  const roadSp = spring({ frame: frame - 46, fps, config: { damping: 20, stiffness: 100 } });
  const ctaSp = spring({ frame: frame - 64, fps, config: { damping: 20, stiffness: 100 } });

  const topCards = [
    {
      eyebrow: "LICENÇA & TCO ANO 1 (REF.)",
      title: "GPL-3.0 · R$ 49,5 mil",
      desc: "Mesma licença do Rural-Environmental-Registry. Zero vendor lock-in, zero API paga de IA e R$ 37,8 mil/ano recorrente.",
      delay: 10,
    },
    {
      eyebrow: "MODELO DE SUSTENTABILIDADE",
      title: "Núcleo Gratuito + SLA",
      desc: "Núcleo 100% público e gratuito para MGI, SFB e OEMAs; sustentabilidade via conectores corporativos (CMN 5.081 / EUDR) e SLA.",
      delay: 22,
    },
    {
      eyebrow: "ENGENHARIA AUDITADA",
      title: "34 Testes · 36,58 ms",
      desc: "32 testes nativos + 2 opt-in (SeaweedFS 4.58 + PyQGIS 4.4.1). 40 consultas em 36,58 ms (0,72 ms/req no cache LRU).",
      delay: 34,
    },
  ];

  const roadmap = [
    {
      weeks: "SEMANAS 1–4",
      title: "Piloto no S3 Oficial",
      detail: "Acoplamento read-only no ambiente autorizado (dsp-* / SeaweedFS) + paridade de egress.",
    },
    {
      weeks: "SEMANAS 5–8",
      title: "Docker & Certificação OGC",
      detail: "Build oficial com extensões assinadas + suíte OGC TEAM Engine / CITE e QGIS HTTP.",
    },
    {
      weeks: "SEMANAS 9–12",
      title: "Escala Socioambiental",
      detail: "Expansão do sidecar EPSG:6933 (IBAMA/FUNAI/ICMBio) + governança conjunta MGI/SFB.",
    },
  ];

  return (
    <AbsoluteFill
      style={{
        background: COLORS.darkBg,
        padding: "86px 84px 128px",
        fontFamily: FONTS.body,
        justifyContent: "space-between",
        alignItems: "center",
        textAlign: "center",
      }}
    >
      <TopographicWatermark align="center" />

      {/* Header */}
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
        <Eyebrow text="BEM PÚBLICO DIGITAL · VIABILIDADE FINANCEIRA · ROTEIRO DE ACELERAÇÃO" dark />
        <div style={{ display: "flex", alignItems: "center", gap: 18, marginTop: 14 }}>
          <BrandMark size={50} dark />
          <h1
            style={{
              fontFamily: FONTS.display,
              fontSize: 58,
              fontWeight: 800,
              color: COLORS.chalk,
              margin: 0,
              letterSpacing: -1.6,
              lineHeight: 1.04,
            }}
          >
            CAR-ZeroLoad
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
              <div
                style={{
                  fontSize: 15.2,
                  color: COLORS.chalkMuted,
                  marginTop: 8,
                  lineHeight: 1.44,
                }}
              >
                {c.desc}
              </div>
            </div>
          );
        })}
      </div>

      {/* 12-Week Phase 2 Roadmap Strip */}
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
        <div
          style={{
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            marginBottom: 14,
          }}
        >
          <Eyebrow text="ROTEIRO FASE 2 (ACELERAÇÃO · 12 SEMANAS)" dark dotColor="#22C55E" />
          <span
            style={{
              fontFamily: FONTS.mono,
              fontSize: 12,
              fontWeight: 600,
              color: COLORS.chalkMuted,
            }}
          >
            Implantação incremental sem risco ao SICAR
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
                <div
                  style={{
                    fontFamily: FONTS.mono,
                    fontSize: 11.5,
                    fontWeight: 700,
                    color: COLORS.sage,
                    letterSpacing: 1.2,
                  }}
                >
                  {step.weeks}
                </div>
                <div
                  style={{
                    fontFamily: FONTS.display,
                    fontSize: 19,
                    fontWeight: 800,
                    color: COLORS.chalk,
                    marginTop: 4,
                  }}
                >
                  {step.title}
                </div>
                <div
                  style={{
                    fontSize: 13.8,
                    color: COLORS.chalkMuted,
                    marginTop: 5,
                    lineHeight: 1.38,
                  }}
                >
                  {step.detail}
                </div>
              </div>
              {idx < roadmap.length - 1 && (
                <div
                  style={{
                    textAlign: "center",
                    fontFamily: FONTS.mono,
                    fontSize: 20,
                    fontWeight: 700,
                    color: COLORS.sage,
                  }}
                >
                  →
                </div>
              )}
            </React.Fragment>
          ))}
        </div>
      </div>

      {/* CTA + Bridge to Video 2 (Prototype) */}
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
          <span>No vídeo do Protótipo, veja tudo funcionando ao vivo na tela →</span>
        </div>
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
      case "P01_gancho":
        return <SceneP01Gancho />;
      case "P02_dor_real":
        return <SceneP02DorReal />;
      case "P03_slide_hoje":
        return <SceneP03SlideHoje durationInFrames={durationInFrames} />;
      case "P04_slide_arquitetura":
        return <SceneP04SlideArquitetura durationInFrames={durationInFrames} />;
      case "P05_impacto_ecossistema":
        return <SceneP05ImpactoEcossistema durationInFrames={durationInFrames} />;
      case "P06_tco_escala_cta":
        return <SceneP06TcoEscalaCta />;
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
