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
  const zoom = interpolate(frame, [0, durationInFrames], [1.0, 1.035], {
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
    <AbsoluteFill style={{ padding: "86px 64px 148px", fontFamily: FONT }}>
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "flex-end",
          marginBottom: 18,
          opacity: enter,
          transform: `translateY(${interpolate(enter, [0, 1], [22, 0])}px)`,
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
                  background: "rgba(15,23,42,0.88)",
                  border: `1.5px solid ${c.accent}`,
                  borderRadius: 14,
                  padding: "10px 18px",
                  minWidth: 185,
                  opacity: sp,
                  transform: `translateY(${interpolate(sp, [0, 1], [16, 0])}px)`,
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

      <div
        style={{
          flex: 1,
          borderRadius: 18,
          overflow: "hidden",
          border: "1.5px solid rgba(148,163,184,0.32)",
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
            ● PROTÓTIPO AO VIVO · DADOS REAIS DO CAR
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

/* CENA 1: A DOR NA VIDA REAL */
export const Scene01Dor: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const s0 = spring({ frame, fps, config: { damping: 16 } });
  const pulse = 0.65 + 0.35 * Math.sin(frame / 6);
  const imoveis = Math.min(8.4, interpolate(frame, [10, 55], [0, 8.4], { extrapolateRight: "clamp" }));

  const cards = [
    { val: `+${imoveis.toFixed(1).replace(".", ",")}M`, lbl: "Imóveis Rurais no Brasil", sub: "Base essencial para crédito e fiscalização", col: "#38bdf8", d: 12 },
    { val: "1 Estado Inteiro", lbl: "Baixado por Consulta", sub: "Mesmo quando você só precisa de 1 fazenda", col: "#fb7185", d: 26 },
    { val: "Lentidão e Quedas", lbl: "Servidores Sobrecarregados", sub: "Atrasa o crédito verde e o trabalho no campo", col: "#f59e0b", d: 40 },
  ];

  return (
    <AbsoluteFill style={{ padding: "108px 90px 158px", fontFamily: FONT, justifyContent: "space-between" }}>
      <div style={{ opacity: s0, transform: `translateY(${interpolate(s0, [0, 1], [28, 0])}px)` }}>
        <Badge text="INOVACAR · DESAFIO 3 · ACESSO SIMPLES E RÁPIDO AOS DADOS DO CAR" color="#facc15" bg="rgba(250,204,21,0.14)" />
        <h1 style={{ fontSize: 64, fontWeight: 900, color: "#fff", margin: "20px 0 12px", lineHeight: 1.08, letterSpacing: -1.4 }}>
          Para consultar <span style={{ color: "#38bdf8" }}>uma fazenda</span>, hoje
          <br />
          você precisa baixar <span style={{ color: "#fb7185" }}>um estado inteiro.</span>
        </h1>
        <p style={{ fontSize: 26, color: "#cbd5e1", maxWidth: 1220, margin: 0 }}>
          Pesquisadores, fiscais ambientais e bancos de crédito verde perdem tempo com arquivos gigantes e sistemas lentos — enquanto os servidores do governo sofrem sob sobrecarga.
        </p>
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: 28 }}>
        {cards.map((c, i) => {
          const sp = spring({ frame: frame - c.d, fps, config: { damping: 14 } });
          return (
            <div
              key={i}
              style={{
                background: "rgba(15,23,42,0.82)",
                border: `2px solid ${c.col}66`,
                borderRadius: 20,
                padding: "28px 30px",
                opacity: sp,
                transform: `translateY(${interpolate(sp, [0, 1], [26, 0])}px)`,
                boxShadow: i === 1 ? `0 0 40px rgba(251,113,133,${pulse * 0.28})` : "0 16px 40px rgba(0,0,0,0.35)",
              }}
            >
              <div style={{ fontSize: 44, fontWeight: 900, color: c.col }}>{c.val}</div>
              <div style={{ fontSize: 23, fontWeight: 700, color: "#fff", marginTop: 10 }}>{c.lbl}</div>
              <div style={{ fontSize: 18, color: "#94a3b8", marginTop: 5 }}>{c.sub}</div>
            </div>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};

/* CENA 2: A SOLUÇÃO NA PRÁTICA */
export const Scene02Arquitetura: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const enter = spring({ frame, fps, config: { damping: 16 } });
  const flowX = (frame * 6) % 220;

  const nodes = [
    { title: "Base Oficial do CAR", sub: "Conectado ao sistema que o governo já usa", tag: "SEM SISTEMA PARALELO", col: "#94a3b8", d: 10 },
    { title: "Mapa em Blocos Leves", sub: "Reorganizado por região na própria nuvem pública", tag: "ECONOMIA DE ESPAÇO", col: "#38bdf8", d: 24 },
    { title: "Motor Zero Carga", sub: "Entrega só o pedaço exato que o usuário pediu", tag: "RESPOSTA EM MILISSEGUNDOS", col: "#22c55e", d: 38 },
    { title: "Quem Usa na Ponta", sub: "Bancos · Fiscais · Pesquisadores · Gestores", tag: "-99,9% TRÁFEGO", col: "#facc15", d: 52 },
  ];

  return (
    <AbsoluteFill style={{ padding: "104px 80px 158px", fontFamily: FONT, justifyContent: "space-between" }}>
      <div style={{ opacity: enter }}>
        <Badge text="SOLUÇÃO CAR-ZEROLOAD · ZERO CARGA NO SERVIDOR DO GOVERNO" color="#4ade80" bg="rgba(34,197,94,0.16)" />
        <h2 style={{ fontSize: 54, fontWeight: 900, color: "#fff", margin: "16px 0 8px", letterSpacing: -1 }}>
          Só o dado que você precisa, <span style={{ color: "#4ade80" }}>na hora que você precisa.</span>
        </h2>
        <p style={{ fontSize: 24, color: "#cbd5e1", margin: 0 }}>
          Alivia mais de <strong>99% da carga</strong> dos servidores públicos e entrega consultas instantâneas sem precisar de novos servidores caros.
        </p>
      </div>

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
                minHeight: 215,
                display: "flex",
                flexDirection: "column",
                justifyContent: "space-between",
                opacity: sp,
                transform: `scale(${interpolate(sp, [0, 1], [0.9, 1])})`,
                boxShadow: `0 16px 40px ${n.col}22`,
              }}
            >
              <div style={{ fontSize: 13, fontWeight: 800, color: n.col, letterSpacing: 0.9 }}>{n.tag}</div>
              <div style={{ fontSize: 26, fontWeight: 900, color: "#fff" }}>{n.title}</div>
              <div style={{ fontSize: 18, color: "#cbd5e1" }}>{n.sub}</div>
            </div>
          );
        })}
      </div>

      <div style={{ display: "flex", gap: 16, flexWrap: "wrap" }}>
        <Badge text="✓ 100% Código Aberto e Gratuito" color="#86efac" bg="rgba(34,197,94,0.14)" delay={60} />
        <Badge text="✓ Integrado à Plataforma Oficial do Governo" delay={70} />
        <Badge text="✓ Privacidade Garantida pela Lei de Dados" color="#fde047" bg="rgba(250,204,21,0.14)" delay={80} />
      </div>
    </AbsoluteFill>
  );
};

/* CENA 3: DEMO REAL MAPA */
export const Scene03DemoMapa: React.FC = () => (
  <BrowserShowcase
    images={["captures/01_mapa_df.png", "captures/02_mapa_ap_filtrado.png"]}
    url="https://proposal.contardi.dev/"
    headline="Funcionando Agora: 38.649 Imóveis Reais no Mapa"
    subline="Distrito Federal (Cerrado) e Amapá (Amazônia Legal) · Filtre antes de baixar e exporte só o que precisa"
    callouts={[
      { label: "Área Real", value: "8,38M ha", accent: "#38bdf8", delay: 14 },
      { label: "Menos Tráfego", value: "-99,98%", accent: "#4ade80", delay: 26 },
      { label: "Tempo Médio", value: "32 ms", accent: "#facc15", delay: 38 },
    ]}
  />
);

/* CENA 4: CRÉDITO VERDE & PRIVACIDADE */
export const Scene04DemoESG: React.FC = () => (
  <BrowserShowcase
    images={["captures/03_detalhe_geoid.png", "captures/04_esg_lote_clusters.png"]}
    url="https://proposal.contardi.dev/  ·  Verificador de Crédito Verde"
    headline="Crédito Verde em Milissegundos — Sem Expor Nenhum CPF"
    subline="Código anônimo de privacidade · Detecção automática de sobreposições · Separação por perfil territorial"
    callouts={[
      { label: "Dados Pessoais", value: "0 CPFs", accent: "#4ade80", delay: 14 },
      { label: "Lote 50 Fazendas", value: "20 ms", accent: "#38bdf8", delay: 26 },
      { label: "Prontas p/ Crédito", value: "9.113 fam.", accent: "#facc15", delay: 38 },
    ]}
  />
);

/* CENA 5: GESTÃO PÚBLICA & PERGUNTAS EM PORTUGUÊS */
export const Scene05DemoIntel: React.FC = () => (
  <BrowserShowcase
    images={["captures/05_timeline_mgi.png", "captures/06_nl_sql.png"]}
    url="https://proposal.contardi.dev/  ·  Painel de Gargalos e Busca em Português"
    headline="Gestão Pública Clara + Perguntas em Português Simples"
    subline="Mostra onde a fila do CAR trava e permite consultar os dados como numa conversa — sem pagar IA externa"
    callouts={[
      { label: "Agric. Familiar", value: "83,7%", accent: "#4ade80", delay: 14 },
      { label: "Espera Média", value: "6,95 anos", accent: "#f59e0b", delay: 26 },
      { label: "Custo de IA", value: "R$ 0,00", accent: "#38bdf8", delay: 38 },
    ]}
  />
);

/* CENA 6: RESULTADOS COMPROVADOS */
export const Scene06Benchmarks: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const enter = spring({ frame, fps, config: { damping: 16 } });

  const rows = [
    { name: "Consultar 1 imóvel completo", oldV: "39,1 MB · 33,1 s", newV: "8,1 KB · 32,7 ms", save: "-99,98%", spd: "1.011x", d: 14 },
    { name: "Buscar por ponto no mapa", oldV: "39,1 MB · 33,1 s", newV: "8,1 KB · 42,3 ms", save: "-99,98%", spd: "782x", d: 28 },
    { name: "Baixar recorte filtrado (Amazônia)", oldV: "24,7 MB · 27,8 s", newV: "65,9 KB · 27,9 ms", save: "-99,73%", spd: "994x", d: 42 },
    { name: "Checar 50 imóveis p/ Crédito Verde", oldV: "39,1 MB · 33,1 s", newV: "35,7 KB · 20,7 ms", save: "-99,91%", spd: "1.602x", d: 56 },
  ];

  return (
    <AbsoluteFill style={{ padding: "98px 80px 155px", fontFamily: FONT, justifyContent: "space-between" }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-end", opacity: enter }}>
        <div>
          <Badge text="TESTES REAIS MEDIDOS SOBRE 38.649 IMÓVEIS DO CAR" color="#4ade80" bg="rgba(34,197,94,0.16)" />
          <h2 style={{ fontSize: 54, fontWeight: 900, color: "#fff", margin: "14px 0 0", letterSpacing: -1 }}>
            Resultado Real: <span style={{ color: "#4ade80" }}>1.000x+ mais rápido</span>
          </h2>
        </div>
        <div style={{ textAlign: "right" }}>
          <div style={{ fontSize: 16, color: "#94a3b8" }}>40 acessos ao mesmo tempo</div>
          <div style={{ fontSize: 38, fontWeight: 900, color: "#38bdf8" }}>296 ms totais</div>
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
                background: "rgba(15,23,42,0.86)",
                border: "1.5px solid rgba(56,189,248,0.28)",
                borderRadius: 16,
                padding: "18px 26px",
                display: "grid",
                gridTemplateColumns: "1.6fr 1.1fr 1.1fr 0.7fr 0.7fr",
                alignItems: "center",
                gap: 16,
                opacity: sp,
                transform: `translateX(${interpolate(sp, [0, 1], [-28, 0])}px)`,
              }}
            >
              <div style={{ fontSize: 21, fontWeight: 700, color: "#fff" }}>{r.name}</div>
              <div>
                <div style={{ fontSize: 13, color: "#fca5a5" }}>Como é hoje</div>
                <div style={{ fontSize: 18, color: "#fda4af", fontWeight: 700 }}>{r.oldV}</div>
                <div style={{ height: 6, width: `${barW}%`, background: "#ef444466", borderRadius: 4, marginTop: 4 }} />
              </div>
              <div>
                <div style={{ fontSize: 13, color: "#86efac" }}>Com nossa solução</div>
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

/* CENA 7: ESCALA E FECHAMENTO */
export const Scene07Escala: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const s0 = spring({ frame, fps, config: { damping: 16 } });

  const steps = [
    { n: "HOJE", t: "2 Estados Reais no Ar", d: "38.649 imóveis · DF e Amapá · Testado e pronto", col: "#38bdf8", delay: 12 },
    { n: "BRASIL", t: "Todos os 27 Estados", d: "+8 milhões de imóveis sem sobrecarregar o governo", col: "#4ade80", delay: 26 },
    { n: "MUNDO", t: "Bem Público Digital", d: "Código aberto pronto para outros países tropicais", col: "#facc15", delay: 40 },
  ];

  return (
    <AbsoluteFill style={{ padding: "110px 90px 160px", fontFamily: FONT, justifyContent: "space-between", alignItems: "center", textAlign: "center" }}>
      <div style={{ opacity: s0, transform: `translateY(${interpolate(s0, [0, 1], [24, 0])}px)` }}>
        <Badge text="100% CÓDIGO ABERTO · GRATUITO · SEM DEPENDÊNCIA DE FORNECEDOR" color="#4ade80" bg="rgba(34,197,94,0.16)" />
        <h1 style={{ fontSize: 64, fontWeight: 900, color: "#fff", margin: "18px 0 8px", letterSpacing: -1.4 }}>
          <span style={{ color: "#38bdf8" }}>CAR-ZeroLoad</span>
        </h1>
        <p style={{ fontSize: 27, color: "#cbd5e1", margin: 0 }}>
          Dados do Cadastro Ambiental Rural com velocidade, transparência e privacidade.
        </p>
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: 26, width: "100%" }}>
        {steps.map((st, i) => {
          const sp = spring({ frame: frame - st.delay, fps, config: { damping: 14 } });
          return (
            <div
              key={i}
              style={{
                background: "rgba(15,23,42,0.86)",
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
        Teste ao vivo agora: <span style={{ color: "#fde047", fontFamily: "monospace" }}>https://proposal.contardi.dev</span> · InovaCAR Desafio 3
      </div>
    </AbsoluteFill>
  );
};
