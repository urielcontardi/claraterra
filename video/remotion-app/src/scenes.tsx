import React from "react";
import {
  AbsoluteFill,
  Img,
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
        padding: "8px 18px",
        borderRadius: 999,
        background: bg,
        border: `1px solid ${color}55`,
        color,
        fontSize: 20,
        fontWeight: 700,
        transform: `scale(${interpolate(s, [0, 1], [0.85, 1])})`,
        opacity: interpolate(s, [0, 1], [0, 1]),
      }}
    >
      {text}
    </div>
  );
};

const BrowserShowcase: React.FC<{
  images: string[];
  url: string;
  callouts: { label: string; value: string; accent: string; delay: number }[];
  headline: string;
  subline: string;
}> = ({ images, url, callouts, headline, subline }) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();

  const enter = spring({ frame, fps, config: { damping: 18, stiffness: 90 } });
  const zoom = interpolate(frame, [0, durationInFrames], [1.0, 1.045], {
    extrapolateRight: "clamp",
  });
  const switchFrame = Math.floor(durationInFrames * 0.48);
  const img2Opacity =
    images.length > 1
      ? interpolate(frame, [switchFrame - 12, switchFrame + 12], [0, 1], {
          extrapolateLeft: "clamp",
          extrapolateRight: "clamp",
        })
      : 0;

  return (
    <AbsoluteFill style={{ padding: "88px 64px 150px", fontFamily: FONT }}>
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "flex-end",
          marginBottom: 20,
          opacity: enter,
          transform: `translateY(${interpolate(enter, [0, 1], [24, 0])}px)`,
        }}
      >
        <div>
          <div style={{ fontSize: 38, fontWeight: 800, color: "#fff", letterSpacing: -0.6 }}>
            {headline}
          </div>
          <div style={{ fontSize: 20, color: "#94a3b8", marginTop: 4 }}>{subline}</div>
        </div>
        <div style={{ display: "flex", gap: 12 }}>
          {callouts.map((c, idx) => {
            const sp = spring({ frame: frame - c.delay, fps, config: { damping: 14 } });
            return (
              <div
                key={idx}
                style={{
                  background: "rgba(15,23,42,0.85)",
                  border: `1.5px solid ${c.accent}`,
                  borderRadius: 14,
                  padding: "10px 18px",
                  minWidth: 185,
                  opacity: sp,
                  transform: `translateY(${interpolate(sp, [0, 1], [18, 0])}px)`,
                  boxShadow: `0 8px 24px ${c.accent}22`,
                }}
              >
                <div style={{ fontSize: 13, color: "#94a3b8", textTransform: "uppercase", fontWeight: 700 }}>
                  {c.label}
                </div>
                <div style={{ fontSize: 24, color: c.accent, fontWeight: 800, marginTop: 2 }}>
                  {c.value}
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* Browser Frame with real 1080p capture */}
      <div
        style={{
          flex: 1,
          borderRadius: 18,
          overflow: "hidden",
          border: "1.5px solid rgba(148,163,184,0.3)",
          boxShadow: "0 28px 80px rgba(0,0,0,0.55)",
          background: "#0f172a",
          display: "flex",
          flexDirection: "column",
          opacity: enter,
          transform: `scale(${interpolate(enter, [0, 1], [0.96, 1])})`,
        }}
      >
        <div
          style={{
            height: 36,
            background: "#1e293b",
            display: "flex",
            alignItems: "center",
            padding: "0 16px",
            gap: 8,
            borderBottom: "1px solid rgba(148,163,184,0.2)",
          }}
        >
          <div style={{ width: 11, height: 11, borderRadius: 99, background: "#ef4444" }} />
          <div style={{ width: 11, height: 11, borderRadius: 99, background: "#f59e0b" }} />
          <div style={{ width: 11, height: 11, borderRadius: 99, background: "#22c55e" }} />
          <div
            style={{
              marginLeft: 14,
              background: "#0f172a",
              color: "#cbd5e1",
              fontSize: 14,
              padding: "3px 14px",
              borderRadius: 6,
              fontFamily: "monospace",
            }}
          >
            {url}
          </div>
          <div style={{ marginLeft: "auto", color: "#4ade80", fontSize: 13, fontWeight: 700 }}>
            ● DADOS REAIS DO SICAR AO VIVO
          </div>
        </div>
        <div style={{ position: "relative", flex: 1, overflow: "hidden" }}>
          <Img
            src={staticFile(images[0])}
            style={{
              position: "absolute",
              inset: 0,
              width: "100%",
              height: "100%",
              objectFit: "cover",
              objectPosition: "top center",
              transform: `scale(${zoom})`,
            }}
          />
          {images.length > 1 && (
            <Img
              src={staticFile(images[1])}
              style={{
                position: "absolute",
                inset: 0,
                width: "100%",
                height: "100%",
                objectFit: "cover",
                objectPosition: "top center",
                opacity: img2Opacity,
                transform: `scale(${zoom})`,
              }}
            />
          )}
        </div>
      </div>
    </AbsoluteFill>
  );
};

/* CENA 1: O PROBLEMA REAL */
export const Scene01Dor: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const s0 = spring({ frame, fps, config: { damping: 16 } });
  const pulse = 0.65 + 0.35 * Math.sin(frame / 6);
  const imoveis = Math.min(8.4, interpolate(frame, [10, 55], [0, 8.4], { extrapolateRight: "clamp" }));

  const cards = [
    { val: `+${imoveis.toFixed(1).replace(".", ",")}M`, lbl: "Imóveis no SICAR", sub: "Terabytes de polígonos", col: "#38bdf8", d: 12 },
    { val: "39,1 MB", lbl: "Download WFS Estadual", sub: "Para consultar 1 único imóvel", col: "#fb7185", d: 24 },
    { val: "33,1 seg", lbl: "Latência + Quedas", sub: "Sobrecarga no GeoServer", col: "#f59e0b", d: 36 },
  ];

  return (
    <AbsoluteFill style={{ padding: "110px 90px 160px", fontFamily: FONT, justifyContent: "space-between" }}>
      <div style={{ opacity: s0, transform: `translateY(${interpolate(s0, [0, 1], [30, 0])}px)` }}>
        <Badge text="INOVACAR CICLO 1 · DESAFIO 3 · ACESSO AOS DADOS DO CAR" color="#facc15" bg="rgba(250,204,21,0.14)" />
        <h1 style={{ fontSize: 66, fontWeight: 900, color: "#fff", margin: "20px 0 12px", lineHeight: 1.08, letterSpacing: -1.5 }}>
          Um tesouro de <span style={{ color: "#38bdf8" }}>terabytes</span> preso
          <br />
          em downloads <span style={{ color: "#fb7185" }}>estaduais inteiros.</span>
        </h1>
        <p style={{ fontSize: 26, color: "#cbd5e1", maxWidth: 1180, margin: 0 }}>
          Pesquisadores, fiscais ambientais e bancos de crédito verde enfrentam instabilidade e lentidão
          — enquanto o <strong style={{ color: "#fda4af" }}>geoserver-download</strong> do SICAR/RER-DSP sofre com tráfego excessivo.
        </p>
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: 28 }}>
        {cards.map((c, i) => {
          const sp = spring({ frame: frame - c.d, fps, config: { damping: 14 } });
          return (
            <div
              key={i}
              style={{
                background: "rgba(15,23,42,0.78)",
                border: `2px solid ${c.col}66`,
                borderRadius: 20,
                padding: "28px 32px",
                opacity: sp,
                transform: `translateY(${interpolate(sp, [0, 1], [28, 0])}px)`,
                boxShadow: i === 1 ? `0 0 40px rgba(251,113,133,${pulse * 0.28})` : "0 16px 40px rgba(0,0,0,0.35)",
              }}
            >
              <div style={{ fontSize: 56, fontWeight: 900, color: c.col }}>{c.val}</div>
              <div style={{ fontSize: 23, fontWeight: 700, color: "#fff", marginTop: 8 }}>{c.lbl}</div>
              <div style={{ fontSize: 18, color: "#94a3b8", marginTop: 4 }}>{c.sub}</div>
            </div>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};

/* CENA 2: ARQUITETURA PLUG-AND-PLAY NO RER-DSP */
export const Scene02Arquitetura: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const enter = spring({ frame, fps, config: { damping: 16 } });
  const flowX = (frame * 6) % 220;

  const nodes = [
    { title: "RER-DSP Oficial", sub: "PostGIS dsp.* + WFS", tag: "MGI / FBDS", col: "#94a3b8", d: 10 },
    { title: "SeaweedFS S3", sub: "GeoParquet 1.1 ZSTD + Morton", tag: "ZERO NOVO SERVIDOR", col: "#38bdf8", d: 24 },
    { title: "CAR-ZeroLoad", sub: "DuckDB Spatial + Cache LRU", tag: "GPL-3.0 · <40ms", col: "#22c55e", d: 38 },
    { title: "Ecossistema", sub: "QGIS (OGC) · Bancos · Fiscais", tag: "-99,98% BANDA", col: "#facc15", d: 52 },
  ];

  return (
    <AbsoluteFill style={{ padding: "105px 80px 160px", fontFamily: FONT, justifyContent: "space-between" }}>
      <div style={{ opacity: enter }}>
        <Badge text="PLUG-AND-PLAY NO RURAL-ENVIRONMENTAL-REGISTRY (DSP)" color="#4ade80" bg="rgba(34,197,94,0.16)" />
        <h2 style={{ fontSize: 56, fontWeight: 900, color: "#fff", margin: "16px 0 8px", letterSpacing: -1 }}>
          <span style={{ color: "#4ade80" }}>CAR-ZeroLoad:</span> Cloud-Native Geospatial no S3 que o MGI já tem
        </h2>
        <p style={{ fontSize: 23, color: "#cbd5e1", margin: 0 }}>
          Substitui downloads pesados no GeoServer por leitura colunar e espacial com <strong>HTTP Range Requests</strong>.
        </p>
      </div>

      {/* Animated Architecture Flow */}
      <div style={{ position: "relative", display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: 26, alignItems: "center" }}>
        <svg
          width="1760"
          height="120"
          style={{ position: "absolute", top: "50%", left: 0, transform: "translateY(-50%)", pointerEvents: "none", zIndex: 0 }}
        >
          <line x1="120" y1="60" x2="1640" y2="60" stroke="#38bdf855" strokeWidth="6" strokeDasharray="16 14" strokeDashoffset={-flowX} />
        </svg>

        {nodes.map((n, i) => {
          const sp = spring({ frame: frame - n.d, fps, config: { damping: 14 } });
          return (
            <div
              key={i}
              style={{
                zIndex: 1,
                background: "rgba(10,20,38,0.92)",
                border: `2px solid ${n.col}`,
                borderRadius: 20,
                padding: "26px 24px",
                minHeight: 210,
                display: "flex",
                flexDirection: "column",
                justifyContent: "space-between",
                opacity: sp,
                transform: `scale(${interpolate(sp, [0, 1], [0.9, 1])})`,
                boxShadow: `0 16px 40px ${n.col}22`,
              }}
            >
              <div style={{ fontSize: 13, fontWeight: 800, color: n.col, letterSpacing: 1 }}>{n.tag}</div>
              <div style={{ fontSize: 28, fontWeight: 900, color: "#fff" }}>{n.title}</div>
              <div style={{ fontSize: 18, color: "#cbd5e1" }}>{n.sub}</div>
            </div>
          );
        })}
      </div>

      <div style={{ display: "flex", gap: 16, flexWrap: "wrap" }}>
        <Badge text="🌐 Padrão Overture Maps & Source Cooperative" delay={60} />
        <Badge text="🇺🇳 ONU/FAO GeoID + Linux Foundation AgStack" color="#86efac" bg="rgba(34,197,94,0.14)" delay={70} />
        <Badge text="🇳🇴 OGC API Features (Kartverket Noruega)" color="#fde047" bg="rgba(250,204,21,0.14)" delay={80} />
      </div>
    </AbsoluteFill>
  );
};

/* CENA 3: DEMO REAL MAPA & OGC */
export const Scene03DemoMapa: React.FC = () => (
  <BrowserShowcase
    images={["captures/01_mapa_df.png", "captures/02_mapa_ap_filtrado.png"]}
    url="https://proposal.contardi.dev/  ·  OGC API: /ogc/collections/imoveis/items"
    headline="Demo Real: 38.649 Imóveis em Cerrado (DF) e Amazônia (AP)"
    subline="Filtros pré-download + exportação enxuta (GeoJSON / GeoParquet / CSV) + consumo direto no QGIS"
    callouts={[
      { label: "Área Real", value: "8,38M ha", accent: "#38bdf8", delay: 14 },
      { label: "Economia Banda", value: "-99,98%", accent: "#4ade80", delay: 26 },
      { label: "Padrão QGIS", value: "OGC API 1.0", accent: "#facc15", delay: 38 },
    ]}
  />
);

/* CENA 4: DEMO REAL GEOID, ESG & CLUSTERS */
export const Scene04DemoESG: React.FC = () => (
  <BrowserShowcase
    images={["captures/03_detalhe_geoid.png", "captures/04_esg_lote_clusters.png"]}
    url="https://proposal.contardi.dev/api/v1/esg-check/batch  ·  LGPD: 0 dados pessoais"
    headline="Passaporte GeoID, Crédito Verde em Lote e Ciência de Dados"
    subline="Sobreposição espacial real (STRtree) · Qualidade ISO 19157 (MGI) · Clusterização K-Means"
    callouts={[
      { label: "Privacidade", value: "0 CPF (LGPD)", accent: "#4ade80", delay: 14 },
      { label: "Lote 50 Imóveis", value: "20,7 ms", accent: "#38bdf8", delay: 26 },
      { label: "Agric. Familiar ESG", value: "9.113 imóveis", accent: "#facc15", delay: 38 },
    ]}
  />
);

/* CENA 5: DEMO REAL TIMELINE MGI & NL-TO-SQL */
export const Scene05DemoIntel: React.FC = () => (
  <BrowserShowcase
    images={["captures/05_timeline_mgi.png", "captures/06_nl_sql.png"]}
    url="https://proposal.contardi.dev/  ·  Observabilidade MGI/SFB + NL-to-Spatial-SQL"
    headline="Linha do Tempo de Gargalos + Busca em Linguagem Natural"
    subline="Observabilidade real para gestores públicos e tradução offline para SQL Espacial DuckDB auditável"
    callouts={[
      { label: "Agric. Familiar", value: "83,7% (≤4 MF)", accent: "#4ade80", delay: 14 },
      { label: "Fila Média", value: "6,95 anos", accent: "#f59e0b", delay: 26 },
      { label: "IA sem Custo", value: "100% Offline", accent: "#38bdf8", delay: 38 },
    ]}
  />
);

/* CENA 6: BENCHMARKS REAIS MEDIDOS */
export const Scene06Benchmarks: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const enter = spring({ frame, fps, config: { damping: 16 } });

  const rows = [
    { name: "Consulta Pontual + Histórico (DF)", oldV: "39,1 MB · 33,1 s", newV: "8,1 KB · 32,7 ms", save: "-99,98%", spd: "1.011x", d: 14 },
    { name: "Point-in-Polygon (Lat/Lon Real)", oldV: "39,1 MB · 33,1 s", newV: "8,1 KB · 42,3 ms", save: "-99,98%", spd: "782x", d: 28 },
    { name: "Exportação GeoParquet (AP ≤4 MF)", oldV: "24,7 MB · 27,8 s", newV: "65,9 KB · 27,9 ms", save: "-99,73%", spd: "994x", d: 42 },
    { name: "Lote Bancário ESG/GeoID (50 imóveis)", oldV: "39,1 MB · 33,1 s", newV: "35,7 KB · 20,7 ms", save: "-99,91%", spd: "1.602x", d: 56 },
  ];

  return (
    <AbsoluteFill style={{ padding: "98px 80px 155px", fontFamily: FONT, justifyContent: "space-between" }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-end", opacity: enter }}>
        <div>
          <Badge text="BENCHMARK REAL REPRODUZÍVEL · PYTEST 7/7 VERDE" color="#4ade80" bg="rgba(34,197,94,0.16)" />
          <h2 style={{ fontSize: 54, fontWeight: 900, color: "#fff", margin: "14px 0 0", letterSpacing: -1 }}>
            Engenharia Comprovada: <span style={{ color: "#4ade80" }}>1.000x+ mais rápido</span>
          </h2>
        </div>
        <div style={{ textAlign: "right" }}>
          <div style={{ fontSize: 16, color: "#94a3b8" }}>40 requisições simultâneas</div>
          <div style={{ fontSize: 38, fontWeight: 900, color: "#38bdf8" }}>296,3 ms totais</div>
        </div>
      </div>

      <div style={{ display: "flex", flexDirection: "column", gap: 18 }}>
        {rows.map((r, i) => {
          const sp = spring({ frame: frame - r.d, fps, config: { damping: 15 } });
          const barW = interpolate(sp, [0, 1], [0, 100]);
          return (
            <div
              key={i}
              style={{
                background: "rgba(15,23,42,0.85)",
                border: "1.5px solid rgba(56,189,248,0.28)",
                borderRadius: 16,
                padding: "18px 26px",
                display: "grid",
                gridTemplateColumns: "1.6fr 1.1fr 1.1fr 0.7fr 0.7fr",
                alignItems: "center",
                gap: 16,
                opacity: sp,
                transform: `translateX(${interpolate(sp, [0, 1], [-30, 0])}px)`,
              }}
            >
              <div style={{ fontSize: 21, fontWeight: 700, color: "#fff" }}>{r.name}</div>
              <div>
                <div style={{ fontSize: 13, color: "#fca5a5" }}>WFS Tradicional</div>
                <div style={{ fontSize: 18, color: "#fda4af", fontWeight: 700 }}>{r.oldV}</div>
                <div style={{ height: 6, width: `${barW}%`, background: "#ef444466", borderRadius: 4, marginTop: 4 }} />
              </div>
              <div>
                <div style={{ fontSize: 13, color: "#86efac" }}>CAR-ZeroLoad</div>
                <div style={{ fontSize: 20, color: "#4ade80", fontWeight: 800 }}>{r.newV}</div>
                <div style={{ height: 6, width: `${Math.max(4, barW * 0.06)}%`, background: "#22c55e", borderRadius: 4, marginTop: 4 }} />
              </div>
              <div style={{ fontSize: 26, fontWeight: 900, color: "#4ade80", textAlign: "right" }}>{r.save}</div>
              <div style={{ fontSize: 26, fontWeight: 900, color: "#facc15", textAlign: "right" }}>{r.spd}</div>
            </div>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};

/* CENA 7: ESCALA GLOBAL CAR DPG & FECHAMENTO */
export const Scene07Escala: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const s0 = spring({ frame, fps, config: { damping: 16 } });

  const steps = [
    { n: "HOJE", t: "2 UFs Reais (DF + AP)", d: "38.649 imóveis · 8,38M ha · Docker + Pytest", col: "#38bdf8", delay: 12 },
    { n: "FASE 2", t: "Piloto no dsp-core (Brasil)", d: "27 UFs · +8,4M imóveis em ~4 GB GeoParquet S3", col: "#4ade80", delay: 26 },
    { n: "CAR DPG", t: "Bem Público Digital Global", d: "Replicável para países tropicais · EUDR & OGC", col: "#facc15", delay: 40 },
  ];

  return (
    <AbsoluteFill style={{ padding: "110px 90px 160px", fontFamily: FONT, justifyContent: "space-between", alignItems: "center", textAlign: "center" }}>
      <div style={{ opacity: s0, transform: `translateY(${interpolate(s0, [0, 1], [24, 0])}px)` }}>
        <Badge text="CÓDIGO ABERTO GPL-3.0 · ZERO VENDOR LOCK-IN · VIABILIDADE B2G" color="#4ade80" bg="rgba(34,197,94,0.16)" />
        <h1 style={{ fontSize: 64, fontWeight: 900, color: "#fff", margin: "18px 0 8px", letterSpacing: -1.4 }}>
          <span style={{ color: "#38bdf8" }}>CAR-ZeroLoad</span>
        </h1>
        <p style={{ fontSize: 27, color: "#cbd5e1", margin: 0 }}>
          Acesso ágil, transparente e inteligente para o futuro do Cadastro Ambiental Rural.
        </p>
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: 26, width: "100%" }}>
        {steps.map((st, i) => {
          const sp = spring({ frame: frame - st.delay, fps, config: { damping: 14 } });
          return (
            <div
              key={i}
              style={{
                background: "rgba(15,23,42,0.85)",
                border: `2px solid ${st.col}88`,
                borderRadius: 20,
                padding: "26px 24px",
                textAlign: "left",
                opacity: sp,
                transform: `translateY(${interpolate(sp, [0, 1], [24, 0])}px)`,
              }}
            >
              <div style={{ fontSize: 14, fontWeight: 800, color: st.col, letterSpacing: 1.2 }}>{st.n}</div>
              <div style={{ fontSize: 27, fontWeight: 800, color: "#fff", marginTop: 6 }}>{st.t}</div>
              <div style={{ fontSize: 18, color: "#94a3b8", marginTop: 8 }}>{st.d}</div>
            </div>
          );
        })}
      </div>

      <div
        style={{
          background: "linear-gradient(90deg, rgba(19,81,180,0.45), rgba(22,136,33,0.45))",
          border: "1.5px solid #4ade8088",
          borderRadius: 16,
          padding: "16px 36px",
          fontSize: 24,
          color: "#fff",
          fontWeight: 700,
        }}
      >
        Protótipo ao vivo: <span style={{ color: "#fde047", fontFamily: "monospace" }}>https://proposal.contardi.dev</span> · InovaCAR Ciclo 1 (Desafio 3)
      </div>
    </AbsoluteFill>
  );
};
