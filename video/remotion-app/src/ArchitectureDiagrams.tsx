import React from "react";
import { FONTS } from "./theme";

const PALETTE = {
  ink: "#0D1B16",
  inkMid: "#334155",
  muted: "#64748B",
  slateLight: "#CBD5E1",
  neutralBg: "#E4E9E3",
  canvasBg: "#F6F8F5",
  white: "#FFFFFF",
  green: "#166534",
  greenMid: "#15803D",
  greenSoft: "#DCFCE7",
  greenBorder: "#86EFAC",
  greenPale: "#BBF7D0",
  red: "#B91C1C",
  redSoft: "#FEE2E2",
  redLine: "#FCA5A5",
  redBg: "#FEF2F2",
};

/* ============================================================================
 * SLIDE A (COMO FUNCIONA HOJE · GARGALO) — 4 LARGE BESPOKE SVG DIAGRAMS (360 x 390)
 * ============================================================================ */

/**
 * OLD STAGE 01: Pedido simples do usuário (1 fazenda / 1 filtro -> precisa de ~115 KB)
 */
export const DiagramOldRequest: React.FC<{ active?: boolean }> = ({ active = false }) => (
  <svg width="100%" height="100%" viewBox="0 0 360 390" fill="none">
    {/* Search / Query Bar at Top */}
    <rect
      x="22"
      y="16"
      width="316"
      height="44"
      rx="12"
      fill={PALETTE.white}
      stroke={active ? PALETTE.red : "#CBD5E1"}
      strokeWidth={active ? "2.2" : "1.8"}
    />
    {/* Search Magnifier Icon */}
    <circle cx="46" cy="38" r="8.5" stroke={PALETTE.ink} strokeWidth="2.2" />
    <line x1="52.5" y1="44.5" x2="58" y2="50" stroke={PALETTE.ink} strokeWidth="2.4" strokeLinecap="round" />
      <text
      x="72"
      y="42.5"
      fill={PALETTE.ink}
      fontFamily={FONTS.mono}
      fontSize="13.2"
      fontWeight="700"
    >
      Recorte filtrado · lote
    </text>

    {/* Mini User / Analyst Pill */}
    <rect x="78" y="74" width="204" height="26" rx="13" fill={PALETTE.neutralBg} />
    <text
      x="180"
      y="91"
      textAnchor="middle"
      fill={PALETTE.inkMid}
      fontFamily={FONTS.mono}
      fontSize="11.2"
      fontWeight="700"
    >
      Fiscal · Banco · Pesquisador
    </text>

    {/* Large State Map Canvas (showing huge state vs tiny requested parcel) */}
    <rect
      x="34"
      y="114"
      width="292"
      height="196"
      rx="14"
      fill="#EEF2EE"
      stroke="#CBD5E1"
      strokeWidth="1.8"
    />
    {/* Stylized State Polygon (MG-like silhouette) */}
    <path
      d="M74 176L122 138L204 134L276 164L296 220L246 286L150 294L84 256L62 214Z"
      fill={PALETTE.white}
      stroke="#94A3B8"
      strokeWidth="2"
      strokeLinejoin="round"
    />
    {/* Subtle faint grid inside state */}
    <line x1="125" y1="138" x2="125" y2="278" stroke="#E2E8F0" strokeWidth="1" strokeDasharray="3 4" />
    <line x1="185" y1="134" x2="185" y2="290" stroke="#E2E8F0" strokeWidth="1" strokeDasharray="3 4" />
    <line x1="245" y1="150" x2="245" y2="285" stroke="#E2E8F0" strokeWidth="1" strokeDasharray="3 4" />
    <line x1="70" y1="190" x2="286" y2="190" stroke="#E2E8F0" strokeWidth="1" strokeDasharray="3 4" />
    <line x1="74" y1="242" x2="278" y2="242" stroke="#E2E8F0" strokeWidth="1" strokeDasharray="3 4" />

    <text
      x="114"
      y="174"
      fill="#94A3B8"
      fontFamily={FONTS.mono}
      fontSize="12"
      fontWeight="700"
    >
      MG · 1,17M imóveis
    </text>

    {/* Tiny Requested Parcel Target (highlighted cleanly) */}
    <circle cx="196" cy="222" r="28" fill={PALETTE.greenSoft} fillOpacity="0.65" stroke={PALETTE.green} strokeWidth="1.6" strokeDasharray="4 3" />
    <polygon
      points="186,227 192,212 206,215 204,229"
      fill={PALETTE.green}
      stroke={PALETTE.white}
      strokeWidth="1.5"
      strokeLinejoin="round"
    />
    {/* Pin above parcel */}
    <path
      d="M196 190C191.6 190 188 193.6 188 198C188 204 196 212 196 212C196 212 204 204 204 198C204 193.6 200.4 190 196 190Z"
      fill={PALETTE.ink}
    />
    <circle cx="196" cy="198" r="3" fill={PALETTE.white} />

    {/* Callout Tag pointing to the tiny parcel */}
    <rect x="208" y="246" width="110" height="44" rx="8" fill={PALETTE.ink} />
    <text x="263" y="265" textAnchor="middle" fill={PALETTE.greenPale} fontFamily={FONTS.mono} fontSize="10.2" fontWeight="700">
      WMS 1-A-1 OK
    </text>
    <text x="263" y="281" textAnchor="middle" fill={PALETTE.white} fontFamily={FONTS.mono} fontSize="12" fontWeight="700">
      Lote: bloqueia
    </text>

    {/* Bottom Warning Pill */}
    <rect x="24" y="328" width="312" height="44" rx="11" fill={PALETTE.redBg} stroke={PALETTE.redLine} strokeWidth="1.5" />
    <text x="180" y="347" textAnchor="middle" fill={PALETTE.red} fontFamily={FONTS.mono} fontSize="11.2" fontWeight="700">
      WAF / CAPTCHA NA AUTOMAÇÃO
    </text>
    <text x="180" y="363" textAnchor="middle" fill={PALETTE.inkMid} fontFamily={FONTS.body} fontSize="12.2" fontWeight="600">
      Sem filtro prévio para recorte ou lote
    </text>
  </svg>
);

/**
 * OLD STAGE 02: Pacote monolítico S3 (CSV / GeoPackage 2,16 GB) + GeoServer WFS entupido
 */
export const DiagramOldMonolithWfs: React.FC<{ active?: boolean }> = ({ active = false }) => (
  <svg width="100%" height="100%" viewBox="0 0 360 390" fill="none">
    {/* Top Monolithic File Block (MG · 2,16 GB) */}
    <rect
      x="30"
      y="14"
      width="300"
      height="118"
      rx="14"
      fill={PALETTE.white}
      stroke={PALETTE.red}
      strokeWidth={active ? "2.6" : "2.1"}
    />
    {/* Top Header Bar inside monolithic file */}
    <path
      d="M30 28C30 20.3 36.3 14 44 14H316C323.7 14 330 20.3 330 28V48H30V28Z"
      fill={PALETTE.red}
    />
    <text x="48" y="36" fill={PALETTE.white} fontFamily={FONTS.mono} fontSize="11.8" fontWeight="700">
      S3 · PACOTE ESTADUAL
    </text>
    <text x="314" y="36" textAnchor="end" fill={PALETTE.redSoft} fontFamily={FONTS.mono} fontSize="11.5" fontWeight="700">
      MONOLÍTICO
    </text>

    {/* Dense Packed Rows (No spatial partition, no columns) */}
    {[60, 77, 94, 111].map((y, idx) => (
      <g key={y}>
        <rect x="44" y={y} width="272" height="11" rx="3.5" fill={idx % 2 === 0 ? "#E2E8F0" : "#CBD5E1"} />
        <rect x="44" y={y} width={idx === 1 ? 180 : 120} height="11" rx="3.5" fill={PALETTE.redSoft} />
      </g>
    ))}
    {/* Overlay Tag */}
    <rect x="86" y="72" width="188" height="32" rx="8" fill={PALETTE.ink} fillOpacity="0.92" />
    <text x="180" y="92.5" textAnchor="middle" fill={PALETTE.white} fontFamily={FONTS.mono} fontSize="12.2" fontWeight="700">
      UF.gpkg / CSV inteiro
    </text>

    {/* Heavy Arrows Pushing Down into GeoServer WFS Funnel */}
    <path d="M120 136V158M180 136V158M240 136V158" stroke={PALETTE.red} strokeWidth="2.6" strokeLinecap="round" />
    <path d="M114 152L120 160L126 152M174 152L180 160L186 152M234 152L240 160L246 152" stroke={PALETTE.red} strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" />

    {/* Clogged GeoServer WFS Funnel */}
    <path
      d="M52 170H308L216 266V318L144 336V266L52 170Z"
      fill={PALETTE.white}
      stroke={PALETTE.ink}
      strokeWidth="2.4"
      strokeLinejoin="round"
    />
    {/* Jammed Query Tags Piling Inside Funnel Mouth */}
    <rect x="84" y="182" width="114" height="24" rx="6" fill={PALETTE.redSoft} stroke={PALETTE.red} strokeWidth="1.5" />
    <text x="141" y="198" textAnchor="middle" fill={PALETTE.red} fontFamily={FONTS.mono} fontSize="11.2" fontWeight="700">
      countFeatures
    </text>
    <rect x="206" y="182" width="76" height="24" rx="6" fill={PALETTE.red} />
    <text x="244" y="198" textAnchor="middle" fill={PALETTE.white} fontFamily={FONTS.mono} fontSize="11" fontWeight="700">
      WFS XML
    </text>
    <rect x="118" y="213" width="124" height="24" rx="6" fill={PALETTE.redSoft} stroke={PALETTE.red} strokeWidth="1.5" />
    <text x="180" y="229" textAnchor="middle" fill={PALETTE.red} fontFamily={FONTS.mono} fontSize="11.2" fontWeight="700">
      Filtro full scan
    </text>

    {/* Jammed Red Plug in Funnel Neck */}
    <rect x="158" y="256" width="44" height="44" rx="9" fill={PALETTE.red} />
    <path d="M170 268L190 288M190 268L170 288" stroke={PALETTE.white} strokeWidth="3.4" strokeLinecap="round" />

    {/* Label beside funnel */}
    <text x="322" y="274" textAnchor="end" fill={PALETTE.ink} fontFamily={FONTS.display} fontSize="15" fontWeight="800">
      GeoServer
    </text>
    <text x="322" y="292" textAnchor="end" fill={PALETTE.red} fontFamily={FONTS.mono} fontSize="12" fontWeight="700">
      WFS ENTUPIDO
    </text>

    {/* Bottom Caption Pill */}
    <rect x="28" y="346" width="304" height="30" rx="15" fill={PALETTE.redBg} stroke={PALETTE.redLine} strokeWidth="1.2" />
    <text x="180" y="365" textAnchor="middle" fill={PALETTE.red} fontFamily={FONTS.mono} fontSize="11.2" fontWeight="700">
      Sem índice espacial · Sem colunas
    </text>
  </svg>
);

/**
 * OLD STAGE 03 (HONEST & GROUNDED): Filtro local pós-download / GeoServer WFS sem corte prévio
 * Sem citar "RAM byte[]" ou alegações sem lastro.
 */
export const DiagramOldWfsLocalFilter: React.FC<{ active?: boolean }> = ({ active = false }) => (
  <svg width="100%" height="100%" viewBox="0 0 360 390" fill="none">
    {/* Local GIS / Pipeline Workstation Frame */}
    <rect
      x="26"
      y="18"
      width="308"
      height="252"
      rx="16"
      fill={PALETTE.white}
      stroke={active ? PALETTE.red : PALETTE.ink}
      strokeWidth={active ? "2.6" : "2.1"}
    />

    {/* Top Title Bar */}
    <path
      d="M26 34C26 25.2 33.2 18 42 18H318C326.8 18 334 25.2 334 34V60H26V34Z"
      fill={PALETTE.ink}
    />
    <circle cx="48" cy="39" r="5" fill={PALETTE.red} />
    <circle cx="65" cy="39" r="5" fill="#F59E0B" />
    <circle cx="82" cy="39" r="5" fill="#94A3B8" />
    <text x="316" y="43.5" textAnchor="end" fill={PALETTE.white} fontFamily={FONTS.mono} fontSize="11.4" fontWeight="700">
      FILTRO LOCAL · GIS / WFS
    </text>

    {/* Huge Payload Downloaded vs Tiny Useful Subset */}
    <text x="46" y="86" fill={PALETTE.ink} fontFamily={FONTS.mono} fontSize="10.8" fontWeight="700">
      PACOTE DA UF INTEIRA
    </text>
    <text x="314" y="86" textAnchor="end" fill={PALETTE.red} fontFamily={FONTS.mono} fontSize="11.2" fontWeight="800">
      100% BAIXADO
    </text>

    {/* Full Red Bar representing 100% state downloaded */}
    <rect x="46" y="96" width="268" height="36" rx="8" fill={PALETTE.redSoft} stroke={PALETTE.red} strokeWidth="1.8" />
    <rect x="50" y="100" width="260" height="28" rx="5" fill={PALETTE.red} />
    {[76, 108, 140, 172, 204, 236, 268].map((x) => (
      <line
        key={x}
        x1={x}
        y1="100"
        x2={x - 12}
        y2="128"
        stroke={PALETTE.white}
        strokeOpacity="0.18"
        strokeWidth="5"
      />
    ))}
    <text x="180" y="119" textAnchor="middle" fill={PALETTE.white} fontFamily={FONTS.mono} fontSize="12.5" fontWeight="800">
      Milhões de registros excedentes
    </text>

    {/* Downward filter arrow */}
    <path d="M180 138V162" stroke={PALETTE.inkMid} strokeWidth="2.4" strokeLinecap="round" />
    <path d="M174 156L180 164L186 156" stroke={PALETTE.inkMid} strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" />

    {/* Tiny useful slice extracted after manual/local filtering */}
    <text x="46" y="182" fill={PALETTE.inkMid} fontFamily={FONTS.mono} fontSize="11.2" fontWeight="700">
      RECORTE REALMENTE DESEJADO
    </text>
    <text x="314" y="182" textAnchor="end" fill={PALETTE.green} fontFamily={FONTS.mono} fontSize="11.8" fontWeight="700">
      &lt; 1% ÚTIL
    </text>
    <rect x="46" y="191" width="268" height="24" rx="6" fill="#F1F5F9" stroke="#CBD5E1" strokeWidth="1.4" />
    <rect x="50" y="195" width="22" height="16" rx="3.5" fill={PALETTE.green} />
    <text x="186" y="207" textAnchor="middle" fill={PALETTE.muted} fontFamily={FONTS.mono} fontSize="10.8" fontWeight="600">
      &gt; 99% descartado após o download
    </text>

    {/* Mini Process Chips */}
    <rect x="46" y="229" width="128" height="26" rx="7" fill={PALETTE.redBg} stroke={PALETTE.redLine} strokeWidth="1.2" />
    <text x="110" y="246" textAnchor="middle" fill={PALETTE.red} fontFamily={FONTS.mono} fontSize="10.5" fontWeight="700">
      Descompacta UF
    </text>
    <rect x="186" y="229" width="128" height="26" rx="7" fill={PALETTE.redBg} stroke={PALETTE.redLine} strokeWidth="1.2" />
    <text x="250" y="246" textAnchor="middle" fill={PALETTE.red} fontFamily={FONTS.mono} fontSize="10.5" fontWeight="700">
      Filtra na ponta
    </text>

    {/* Bottom Summary Box */}
    <rect x="26" y="294" width="308" height="78" rx="12" fill={PALETTE.redBg} stroke={PALETTE.redLine} strokeWidth="1.5" />
    <text x="180" y="321" textAnchor="middle" fill={PALETTE.red} fontFamily={FONTS.mono} fontSize="12.5" fontWeight="700">
      SEM PRÉ-FILTRAGEM NO SERVIDOR
    </text>
    <text x="180" y="343" textAnchor="middle" fill={PALETTE.inkMid} fontFamily={FONTS.body} fontSize="13.2" fontWeight="600">
      Egress alto no S3 e retrabalho manual
    </text>
    <text x="180" y="361" textAnchor="middle" fill={PALETTE.muted} fontFamily={FONTS.mono} fontSize="10.8" fontWeight="600">
      Exemplo AP: 6,76 MB transferidos p/ 41 imóveis
    </text>
  </svg>
);

/**
 * OLD STAGE 03 (LEGACY — kept exported for legacy scenes.tsx compatibility)
 */
export const DiagramOldRamOverflow: React.FC<{ active?: boolean }> = ({ active = false }) => (
  <svg width="100%" height="100%" viewBox="0 0 360 390" fill="none">
    {/* Server Chassis Outer Frame */}
    <rect
      x="34"
      y="20"
      width="292"
      height="252"
      rx="16"
      fill={PALETTE.white}
      stroke={active ? PALETTE.red : PALETTE.ink}
      strokeWidth={active ? "2.6" : "2.2"}
    />

    {/* Server Top Status Strip */}
    <path
      d="M34 36C34 27.2 41.2 20 50 20H310C318.8 20 326 27.2 326 36V62H34V36Z"
      fill={PALETTE.ink}
    />
    <circle cx="56" cy="41" r="5.5" fill={PALETTE.red} />
    <circle cx="74" cy="41" r="5.5" fill={PALETTE.red} />
    <circle cx="92" cy="41" r="5.5" fill="#F59E0B" />
    <text x="272" y="45.5" textAnchor="end" fill={PALETTE.white} fontFamily={FONTS.mono} fontSize="12" fontWeight="700">
      SERVIDOR · JVM HEAP
    </text>

    {/* Giant Critical Memory Meter (99%) */}
    <text x="54" y="88" fill={PALETTE.ink} fontFamily={FONTS.mono} fontSize="12.5" fontWeight="700">
      MEMÓRIA RAM (byte[])
    </text>
    <text x="306" y="88" textAnchor="end" fill={PALETTE.red} fontFamily={FONTS.mono} fontSize="14" fontWeight="800">
      99% CHEIA
    </text>

    <rect x="52" y="100" width="256" height="54" rx="10" fill={PALETTE.redSoft} stroke={PALETTE.red} strokeWidth="2" />
    <rect x="56" y="104" width="244" height="46" rx="7" fill={PALETTE.red} />
    {/* Diagonal Warning Stripes */}
    {[76, 108, 140, 172, 204, 236, 268].map((x) => (
      <line
        key={x}
        x1={x}
        y1="104"
        x2={x - 16}
        y2="150"
        stroke={PALETTE.white}
        strokeOpacity="0.18"
        strokeWidth="6"
      />
    ))}
    <text
      x="178"
      y="132"
      textAnchor="middle"
      fill={PALETTE.white}
      fontFamily={FONTS.mono}
      fontSize="14.5"
      fontWeight="800"
    >
      byte[] · 100% na RAM
    </text>

    {/* Stacked Memory Slabs Showing Entire State Loaded Just to Filter 1 Parcel */}
    {[0, 1, 2].map((row) => {
      const y = 170 + row * 28;
      return (
        <g key={row}>
          <rect x="52" y={y} width="256" height="20" rx="5" fill={PALETTE.redBg} stroke={PALETTE.redLine} strokeWidth="1.2" />
          <rect x="58" y={y + 4.5} width={220 - row * 12} height="11" rx="3" fill={PALETTE.red} opacity={0.78 - row * 0.14} />
        </g>
      );
    })}

    {/* Floating Overflow Alert Triangle Badge */}
    <g>
      <path
        d="M312 6L344 58H280L312 6Z"
        fill={PALETTE.red}
        stroke={PALETTE.white}
        strokeWidth="3.5"
        strokeLinejoin="round"
      />
      <rect x="309.5" y="24" width="5" height="16" rx="2.5" fill={PALETTE.white} />
      <circle cx="312" cy="48" r="3" fill={PALETTE.white} />
    </g>

    {/* Bottom Connector Pins of RAM Module Visual */}
    {[74, 104, 134, 164, 194, 224, 254, 284].map((x) => (
      <rect key={x} x={x} y="272" width="12" height="14" rx="2" fill="#94A3B8" />
    ))}

    {/* Bottom Explanation Box */}
    <rect x="28" y="306" width="304" height="66" rx="12" fill={PALETTE.redBg} stroke={PALETTE.redLine} strokeWidth="1.5" />
    <text x="180" y="331" textAnchor="middle" fill={PALETTE.red} fontFamily={FONTS.mono} fontSize="13" fontWeight="700">
      CARREGA 100% EM MEMÓRIA
    </text>
    <text x="180" y="354" textAnchor="middle" fill={PALETTE.inkMid} fontFamily={FONTS.body} fontSize="13.5" fontWeight="600">
      Concorrência trava o servidor inteiro
    </text>
  </svg>
);

/**
 * OLD STAGE 04: Resultado na ponta — 2,16 GB trafegados · ~30 min de espera
 */
export const DiagramOldWaitResult: React.FC<{ active?: boolean }> = ({ active = false }) => (
  <svg width="100%" height="100%" viewBox="0 0 360 390" fill="none">
    {/* Large Dramatic Clock (30 min red elapsed half-circle) */}
    <circle
      cx="180"
      cy="126"
      r="94"
      fill={PALETTE.white}
      stroke={PALETTE.red}
      strokeWidth={active ? "4" : "3.2"}
    />
    {/* 30-min Red Elapsed Half Wedge */}
    <path d="M180 126V44A82 82 0 0 1 180 208Z" fill={PALETTE.redSoft} />
    <path
      d="M180 44A82 82 0 0 1 180 208"
      stroke={PALETTE.red}
      strokeWidth="8"
      strokeLinecap="round"
    />
    {/* Clock Ticks */}
    {[0, 30, 60, 90, 120, 150, 180, 210, 240, 270, 300, 330].map((deg) => {
      const rad = (deg * Math.PI) / 180;
      const isMajor = deg % 90 === 0;
      const r1 = isMajor ? 74 : 79;
      const r2 = 86;
      return (
        <line
          key={deg}
          x1={180 + r1 * Math.sin(rad)}
          y1={126 - r1 * Math.cos(rad)}
          x2={180 + r2 * Math.sin(rad)}
          y2={126 - r2 * Math.cos(rad)}
          stroke={isMajor ? PALETTE.ink : "#94A3B8"}
          strokeWidth={isMajor ? "3" : "1.6"}
          strokeLinecap="round"
        />
      );
    })}
    {/* Clock Hands (12 to 6 -> 30 min) */}
    <line x1="180" y1="126" x2="180" y2="68" stroke={PALETTE.ink} strokeWidth="5" strokeLinecap="round" />
    <line x1="180" y1="126" x2="180" y2="188" stroke={PALETTE.red} strokeWidth="5" strokeLinecap="round" />
    <circle cx="180" cy="126" r="7" fill={PALETTE.ink} />

    {/* Badge on right of clock */}
    <rect x="224" y="108" width="90" height="34" rx="17" fill={PALETTE.red} />
    <text x="269" y="130" textAnchor="middle" fill={PALETTE.white} fontFamily={FONTS.mono} fontSize="12.5" fontWeight="800">
      BLOQUEIO
    </text>

    {/* Two High-Contrast Output Metric Plates */}
    <rect x="24" y="242" width="150" height="84" rx="12" fill={PALETTE.white} stroke={PALETTE.redLine} strokeWidth="1.8" />
    <text x="99" y="268" textAnchor="middle" fill={PALETTE.muted} fontFamily={FONTS.mono} fontSize="10.2" fontWeight="700">
      ACESSO ROBÔ
    </text>
    <text x="99" y="302" textAnchor="middle" fill={PALETTE.red} fontFamily={FONTS.mono} fontSize="17" fontWeight="800">
      WAF/CAPTCHA
    </text>

    <rect x="186" y="242" width="150" height="84" rx="12" fill={PALETTE.red} />
    <text x="261" y="268" textAnchor="middle" fill={PALETTE.redSoft} fontFamily={FONTS.mono} fontSize="10.2" fontWeight="700">
      DOWNLOAD UF
    </text>
    <text x="261" y="302" textAnchor="middle" fill={PALETTE.white} fontFamily={FONTS.mono} fontSize="17" fontWeight="800">
      100% INTEIRO
    </text>

    {/* Bottom Summary Tag */}
    <rect x="24" y="340" width="312" height="34" rx="10" fill={PALETTE.ink} />
    <text x="180" y="362" textAnchor="middle" fill={PALETTE.white} fontFamily={FONTS.mono} fontSize="11.5" fontWeight="700">
      Sem lote 0 CPF · sem GeoParquet / OGC
    </text>
  </svg>
);

/* ============================================================================
 * TOP STRIP (LEGACY SMALL ICONS — kept exported for backwards compatibility)
 * ============================================================================ */

/** 1. Giant single file: MG inteiro 2,16 GB */
export const IconGiantFile: React.FC = () => (
  <svg width="90" height="72" viewBox="0 0 90 72" fill="none">
    {/* Heavy stacked depth shadow */}
    <rect x="14" y="8" width="48" height="58" rx="6" fill={PALETTE.redSoft} />
    {/* Main monolithic file slab */}
    <path
      d="M11 6C11 4.34 12.34 3 14 3H45L59 17V60C59 61.66 57.66 63 56 63H14C12.34 63 11 61.66 11 60V6Z"
      fill={PALETTE.white}
      stroke={PALETTE.red}
      strokeWidth="2.2"
    />
    {/* Folded corner */}
    <path
      d="M45 3V14C45 15.66 46.34 17 48 17H59"
      fill={PALETTE.redSoft}
      stroke={PALETTE.red}
      strokeWidth="2"
      strokeLinejoin="round"
    />
    {/* Dense monolithic rows packed inside */}
    <rect x="18" y="22" width="34" height="5" rx="2" fill="#E2E8F0" />
    <rect x="18" y="30" width="34" height="5" rx="2" fill="#CBD5E1" />
    <rect x="18" y="38" width="34" height="5" rx="2" fill="#E2E8F0" />
    <rect x="18" y="46" width="34" height="5" rx="2" fill="#CBD5E1" />
    {/* Heavy red size stamp */}
    <rect x="30" y="45" width="56" height="22" rx="6" fill={PALETTE.red} />
    <text
      x="58"
      y="59.5"
      textAnchor="middle"
      fill={PALETTE.white}
      fontFamily={FONTS.mono}
      fontSize="11"
      fontWeight="700"
    >
      2,16 GB
    </text>
  </svg>
);

/** 2. Clogged funnel: GeoServer WFS */
export const IconCloggedFunnel: React.FC = () => (
  <svg width="86" height="72" viewBox="0 0 86 72" fill="none">
    {/* Jammed blocks piling at top mouth */}
    <rect
      x="18"
      y="4"
      width="15"
      height="10"
      rx="2.5"
      fill={PALETTE.red}
      transform="rotate(-9 18 4)"
    />
    <rect
      x="35"
      y="2"
      width="17"
      height="11"
      rx="2.5"
      fill={PALETTE.redLine}
      stroke={PALETTE.red}
      strokeWidth="1.4"
    />
    <rect
      x="54"
      y="5"
      width="14"
      height="10"
      rx="2.5"
      fill={PALETTE.red}
      transform="rotate(9 54 5)"
    />
    <rect
      x="26"
      y="14"
      width="16"
      height="10"
      rx="2"
      fill={PALETTE.redSoft}
      stroke={PALETTE.red}
      strokeWidth="1.4"
    />
    <rect x="45" y="15" width="15" height="10" rx="2" fill={PALETTE.red} />
    {/* Funnel body */}
    <path
      d="M11 19H75L51 44V62L35 67V44L11 19Z"
      fill={PALETTE.white}
      fillOpacity="0.92"
      stroke={PALETTE.ink}
      strokeWidth="2.2"
      strokeLinejoin="round"
    />
    {/* Jammed red plug in neck */}
    <rect x="36.5" y="42" width="13" height="13" rx="2.5" fill={PALETTE.red} />
    <path
      d="M39.5 45.5L46.5 52.5M46.5 45.5L39.5 52.5"
      stroke={PALETTE.white}
      strokeWidth="1.9"
      strokeLinecap="round"
    />
    {/* Tiny slow drop escaping */}
    <circle cx="43" cy="69.5" r="2.2" fill={PALETTE.red} opacity="0.65" />
  </svg>
);

/** 3. Overflowing RAM bar */
export const IconRamOverflow: React.FC = () => (
  <svg width="86" height="72" viewBox="0 0 86 72" fill="none">
    {/* RAM module board */}
    <rect
      x="6"
      y="16"
      width="74"
      height="36"
      rx="7"
      fill={PALETTE.white}
      stroke={PALETTE.ink}
      strokeWidth="2.2"
    />
    {/* Bottom connector pins */}
    {[16, 25, 34, 43, 52, 61, 70].map((x) => (
      <rect key={x} x={x} y="52" width="4" height="8" rx="1" fill={PALETTE.muted} />
    ))}
    {/* Meter track */}
    <rect x="13" y="24" width="60" height="20" rx="4" fill={PALETTE.redSoft} />
    {/* 99% Critical Red Fill */}
    <rect x="13" y="24" width="58" height="20" rx="4" fill={PALETTE.red} />
    {/* Diagonal warning stripes */}
    <path
      d="M22 24L16 44M34 24L28 44M46 24L40 44M58 24L52 44"
      stroke={PALETTE.white}
      strokeOpacity="0.2"
      strokeWidth="3"
    />
    <text
      x="42"
      y="37.5"
      textAnchor="middle"
      fill={PALETTE.white}
      fontFamily={FONTS.mono}
      fontSize="10.8"
      fontWeight="700"
    >
      RAM 99%
    </text>
    {/* Overflow alert triangle badge */}
    <path
      d="M68 4L80 22H56L68 4Z"
      fill={PALETTE.red}
      stroke={PALETTE.white}
      strokeWidth="2"
      strokeLinejoin="round"
    />
    <rect x="67" y="10" width="2" height="5.5" rx="1" fill={PALETTE.white} />
    <circle cx="68" cy="18.2" r="1.2" fill={PALETTE.white} />
  </svg>
);

/** 4. Slow clock (~30 min) */
export const IconSlowClock: React.FC = () => (
  <svg width="74" height="72" viewBox="0 0 74 72" fill="none">
    <circle
      cx="37"
      cy="37"
      r="29"
      fill={PALETTE.white}
      stroke={PALETTE.red}
      strokeWidth="2.4"
    />
    {/* 30-min red elapsed half wedge */}
    <path d="M37 37V12A25 25 0 0 1 37 62Z" fill={PALETTE.redSoft} />
    <path
      d="M37 12A25 25 0 0 1 37 62"
      stroke={PALETTE.red}
      strokeWidth="3.6"
      strokeLinecap="round"
    />
    {/* Tick marks */}
    <line x1="37" y1="11" x2="37" y2="15" stroke={PALETTE.ink} strokeWidth="2" strokeLinecap="round" />
    <line x1="63" y1="37" x2="59" y2="37" stroke={PALETTE.ink} strokeWidth="2" strokeLinecap="round" />
    <line x1="37" y1="63" x2="37" y2="59" stroke={PALETTE.ink} strokeWidth="2" strokeLinecap="round" />
    <line x1="11" y1="37" x2="15" y2="37" stroke={PALETTE.ink} strokeWidth="2" strokeLinecap="round" />
    {/* Clock hands */}
    <line x1="37" y1="37" x2="37" y2="21" stroke={PALETTE.ink} strokeWidth="2.6" strokeLinecap="round" />
    <line x1="37" y1="37" x2="37" y2="54" stroke={PALETTE.red} strokeWidth="2.6" strokeLinecap="round" />
    <circle cx="37" cy="37" r="3.2" fill={PALETTE.ink} />
  </svg>
);

/* ============================================================================
 * MAIN STAGE — 4 LARGE BESPOKE ARCHITECTURAL SVG DIAGRAMS (360 x 370)
 * Designed to fill the tall card canvas cleanly with zero dead vertical space!
 * ============================================================================ */

/**
 * STAGE 01: Bucket S3 (SeaweedFS S3) with 27 state partitions & MG highlighted
 */
export const DiagramBucketS3: React.FC<{ active?: boolean }> = ({ active = false }) => {
  const rows = [
    ["AC", "AL", "AM", "BA"],
    ["CE", "DF", "GO", "MA"],
    ["MT", "PA", "PR"], // 4th slot is MG sliding out!
    ["RJ", "RS", "SC", "SP"],
  ];

  return (
    <svg width="100%" height="100%" viewBox="0 0 360 370" fill="none">
      <defs>
        <linearGradient id="bucketBodyGradV2" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#FFFFFF" />
          <stop offset="100%" stopColor="#E9EFE9" />
        </linearGradient>
        <filter id="mgShadowV2" x="-15%" y="-15%" width="145%" height="145%">
          <feDropShadow dx="0" dy="8" stdDeviation="7" floodColor="#166534" floodOpacity="0.24" />
        </filter>
      </defs>

      {/* Top Path Pill */}
      <rect x="44" y="10" width="272" height="26" rx="13" fill={PALETTE.white} stroke="#DDE4DD" strokeWidth="1.2" />
      <text
        x="180"
        y="27"
        textAnchor="middle"
        fill={PALETTE.muted}
        fontFamily={FONTS.mono}
        fontSize="11.5"
        fontWeight="600"
      >
        s3://car-nacional/
        <tspan fill={PALETTE.green} fontWeight="700">
          uf=MG/
        </tspan>
      </text>

      {/* Cylinder Drop Shadow */}
      <ellipse cx="152" cy="306" rx="118" ry="18" fill="#0D1B16" fillOpacity="0.065" />

      {/* 3D S3 Bucket Body */}
      <path
        d="M34 78V290C34 305 87 317 152 317C217 317 270 305 270 290V78"
        fill="url(#bucketBodyGradV2)"
        stroke="#94A3B8"
        strokeWidth="2.1"
      />

      {/* Bucket Top Rim */}
      <ellipse
        cx="152"
        cy="78"
        rx="118"
        ry="25"
        fill={PALETTE.white}
        stroke={PALETTE.green}
        strokeWidth={active ? "2.6" : "2.1"}
      />
      <ellipse
        cx="152"
        cy="78"
        rx="103"
        ry="18"
        fill={PALETTE.greenSoft}
        stroke={PALETTE.greenBorder}
        strokeWidth="1.3"
      />
      <text
        x="152"
        y="83"
        textAnchor="middle"
        fill={PALETTE.green}
        fontFamily={FONTS.mono}
        fontSize="14.5"
        fontWeight="700"
        letterSpacing="0.4"
      >
        SeaweedFS S3
      </text>

      {/* Subtle Shelf Dividers */}
      {[157, 203, 249].map((y) => (
        <line
          key={y}
          x1="48"
          y1={y}
          x2="256"
          y2={y}
          stroke="#DCE3DC"
          strokeWidth="1"
          strokeDasharray="3 4"
        />
      ))}

      {/* 4 Rows of Partition Folders inside Bucket */}
      {rows.map((row, rIdx) => {
        const y = 116 + rIdx * 46;
        return row.map((uf, cIdx) => {
          const x = 52 + cIdx * 51;
          return (
            <g key={uf} opacity="0.76">
              <path
                d={`M${x} ${y + 3}C${x} ${y + 1.3} ${x + 1.3} ${y} ${x + 3} ${y}H${x + 16}L${x + 20} ${y + 4}H${x + 41}C${x + 42.7} ${y + 4} ${x + 44} ${y + 5.3} ${x + 44} ${y + 7}V${y + 30}C${x + 44} ${y + 31.7} ${x + 42.7} ${y + 33} ${x + 41} ${y + 33}H${x + 3}C${x + 1.3} ${y + 33} ${x} ${y + 31.7} ${x} ${y + 30}V${y + 3}Z`}
                fill={PALETTE.white}
                stroke="#CBD5E1"
                strokeWidth="1.4"
              />
              <text
                x={x + 22}
                y={y + 23}
                textAnchor="middle"
                fill={PALETTE.muted}
                fontFamily={FONTS.mono}
                fontSize="12"
                fontWeight="600"
              >
                {uf}
              </text>
            </g>
          );
        });
      })}

      {/* Dashed Slot in Row 3 Col 4 where MG slides out */}
      <rect
        x="205"
        y="211"
        width="44"
        height="30"
        rx="5"
        fill={PALETTE.greenSoft}
        fillOpacity="0.8"
        stroke={PALETTE.green}
        strokeWidth="1.5"
        strokeDasharray="3 3"
      />

      {/* Clean Extraction Arrow from Slot to Highlighted MG Card */}
      <path
        d="M227 226H256"
        stroke={PALETTE.green}
        strokeWidth="2.4"
        strokeLinecap="round"
      />
      <path
        d="M251 220L258 226L251 232"
        stroke={PALETTE.green}
        strokeWidth="2.4"
        strokeLinecap="round"
        strokeLinejoin="round"
      />

      {/* Extracted Highlighted MG Partition Folder */}
      <g filter="url(#mgShadowV2)">
        <path
          d="M260 176C260 172.7 262.7 170 266 170H300L309 179H344C347.3 179 350 181.7 350 185V264C350 267.3 347.3 270 344 270H266C262.7 270 260 267.3 260 264V176Z"
          fill={PALETTE.green}
        />
        <text
          x="305"
          y="216"
          textAnchor="middle"
          fill={PALETTE.white}
          fontFamily={FONTS.display}
          fontSize="28"
          fontWeight="800"
        >
          MG/
        </text>
        <rect x="270" y="229" width="70" height="24" rx="6" fill="rgba(255,255,255,0.16)" />
        <text
          x="305"
          y="245"
          textAnchor="middle"
          fill={PALETTE.greenPale}
          fontFamily={FONTS.mono}
          fontSize="11.5"
          fontWeight="700"
        >
          .parquet
        </text>
      </g>

      {/* Bottom Visual Legend: Muted vs Active Partition */}
      <g>
        <rect x="26" y="332" width="152" height="26" rx="13" fill={PALETTE.neutralBg} />
        <rect x="38" y="340" width="10" height="10" rx="2.5" fill={PALETTE.white} stroke="#94A3B8" strokeWidth="1.2" />
        <text
          x="108"
          y="349"
          textAnchor="middle"
          fill={PALETTE.muted}
          fontFamily={FONTS.mono}
          fontSize="11.2"
          fontWeight="700"
        >
          26 UFs puladas
        </text>

        <rect x="190" y="332" width="144" height="26" rx="13" fill={PALETTE.greenSoft} stroke={PALETTE.greenBorder} strokeWidth="1.2" />
        <rect x="202" y="340" width="10" height="10" rx="2.5" fill={PALETTE.green} />
        <text
          x="270"
          y="349"
          textAnchor="middle"
          fill={PALETTE.green}
          fontFamily={FONTS.mono}
          fontSize="11.2"
          fontWeight="700"
        >
          1 UF ativa (MG)
        </text>
      </g>
    </svg>
  );
};

/**
 * STAGE 02: GeoParquet Columnar table (5 rows) + Proportional ZSTD Compression (14,6 GB -> 3,4 GB)
 */
export const DiagramGeoParquet: React.FC<{ active?: boolean }> = ({ active = false }) => {
  const activeCols = [
    { x: 18, w: 74, label: "geom", kind: "poly" as const },
    { x: 100, w: 62, label: "área", kind: "bars" as const },
    { x: 170, w: 62, label: "status", kind: "dots" as const },
  ];
  const skippedCols = [
    { x: 244, w: 46, label: "meta" },
    { x: 296, w: 46, label: "hist" },
  ];

  return (
    <svg width="100%" height="100%" viewBox="0 0 360 370" fill="none">
      {/* Top brackets */}
      <path d="M20 28V21H230V28" stroke={PALETTE.green} strokeWidth="2" strokeLinecap="round" />
      <text
        x="125"
        y="15"
        textAnchor="middle"
        fill={PALETTE.green}
        fontFamily={FONTS.mono}
        fontSize="11.5"
        fontWeight="700"
      >
        COLUNAS LIDAS (3)
      </text>

      <path d="M246 28V21H340V28" stroke="#94A3B8" strokeWidth="1.6" strokeLinecap="round" strokeDasharray="3 3" />
      <text
        x="293"
        y="15"
        textAnchor="middle"
        fill={PALETTE.muted}
        fontFamily={FONTS.mono}
        fontSize="11"
        fontWeight="600"
      >
        PULADAS
      </text>

      {/* Active Vertical Columns (Forest Green, 5 rows) */}
      {activeCols.map((col) => (
        <g key={col.label}>
          <rect
            x={col.x}
            y="34"
            width={col.w}
            height="196"
            rx="9"
            fill={PALETTE.greenSoft}
            stroke={PALETTE.green}
            strokeWidth={active ? "2.2" : "1.8"}
          />
          <path
            d={`M${col.x} 43C${col.x} 38 ${col.x + 4} 34 ${col.x + 9} 34H${col.x + col.w - 9}C${col.x + col.w - 4} 34 ${col.x + col.w} 38 ${col.x + col.w} 43V65H${col.x}V43Z`}
            fill={PALETTE.green}
          />
          <text
            x={col.x + col.w / 2}
            y="54"
            textAnchor="middle"
            fill={PALETTE.white}
            fontFamily={FONTS.mono}
            fontSize="12.5"
            fontWeight="700"
          >
            {col.label}
          </text>

          {/* 5 Row Cells inside each column */}
          {[0, 1, 2, 3, 4].map((row) => {
            const cy = 73 + row * 30;
            return (
              <g key={row}>
                <rect
                  x={col.x + 6}
                  y={cy}
                  width={col.w - 12}
                  height="24"
                  rx="5"
                  fill={PALETTE.white}
                  stroke={PALETTE.greenBorder}
                  strokeWidth="1"
                />
                {col.kind === "poly" && (
                  <polygon
                    points={`${col.x + 17 + (row % 3) * 2},${cy + 18} ${col.x + 25},${cy + 5} ${col.x + 48 - (row % 2) * 4},${cy + 7} ${col.x + 54},${cy + 17} ${col.x + 34},${cy + 20}`}
                    fill={PALETTE.greenSoft}
                    stroke={PALETTE.green}
                    strokeWidth="1.6"
                    strokeLinejoin="round"
                  />
                )}
                {col.kind === "bars" && (
                  <rect
                    x={col.x + 12}
                    y={cy + 8.5}
                    width={16 + ((row * 11 + 9) % 24)}
                    height="7"
                    rx="3.5"
                    fill={PALETTE.green}
                    opacity="0.8"
                  />
                )}
                {col.kind === "dots" && (
                  <g>
                    <circle cx={col.x + 20} cy={cy + 12} r="4.2" fill={PALETTE.green} />
                    <rect x={col.x + 29} y={cy + 9.5} width="19" height="5" rx="2.5" fill={PALETTE.greenBorder} />
                  </g>
                )}
              </g>
            );
          })}
        </g>
      ))}

      {/* Skipped Vertical Columns (Muted Grey, Dashed) */}
      {skippedCols.map((col) => (
        <g key={col.label} opacity="0.56">
          <rect
            x={col.x}
            y="34"
            width={col.w}
            height="196"
            rx="9"
            fill="#F1F5F9"
            stroke="#94A3B8"
            strokeWidth="1.5"
            strokeDasharray="4 3"
          />
          <path
            d={`M${col.x} 43C${col.x} 38 ${col.x + 4} 34 ${col.x + 9} 34H${col.x + col.w - 9}C${col.x + col.w - 4} 34 ${col.x + col.w} 38 ${col.x + col.w} 43V65H${col.x}V43Z`}
            fill="#E2E8F0"
          />
          <text
            x={col.x + col.w / 2}
            y="54"
            textAnchor="middle"
            fill={PALETTE.muted}
            fontFamily={FONTS.mono}
            fontSize="11"
            fontWeight="600"
          >
            {col.label}
          </text>
          {[0, 1, 2, 3, 4].map((row) => (
            <rect
              key={row}
              x={col.x + 8}
              y={80 + row * 30}
              width={col.w - 16}
              height="9"
              rx="3"
              fill="#CBD5E1"
            />
          ))}
        </g>
      ))}

      {/* Divider */}
      <line x1="18" y1="248" x2="342" y2="248" stroke="#E4E9E3" strokeWidth="1.3" />

      {/* Bottom: Proportional ZSTD Compression Visual (Big 14,6 GB -> Compact 3,4 GB) */}
      <g>
        {/* Big Raw Box (visibly larger height & width!) */}
        <rect
          x="18"
          y="264"
          width="148"
          height="90"
          rx="11"
          fill={PALETTE.white}
          stroke="#94A3B8"
          strokeWidth="1.8"
          strokeDasharray="5 4"
        />
        <text
          x="92"
          y="303"
          textAnchor="middle"
          fill={PALETTE.inkMid}
          fontFamily={FONTS.mono}
          fontSize="18"
          fontWeight="700"
        >
          EPSG:4674
        </text>
        <text
          x="92"
          y="328"
          textAnchor="middle"
          fill={PALETTE.muted}
          fontFamily={FONTS.mono}
          fontSize="10.5"
          fontWeight="600"
        >
          PyQGIS · GDAL
        </text>

        {/* Compression Press Chevrons + ZSTD tag */}
        <rect x="176" y="274" width="52" height="22" rx="11" fill={PALETTE.greenSoft} stroke={PALETTE.greenBorder} strokeWidth="1" />
        <text
          x="202"
          y="289"
          textAnchor="middle"
          fill={PALETTE.green}
          fontFamily={FONTS.mono}
          fontSize="11"
          fontWeight="700"
        >
          ZSTD
        </text>
        <path
          d="M182 326L192 316L182 306M197 326L207 316L197 306M212 326L222 316L212 306"
          stroke={PALETTE.green}
          strokeWidth="2.6"
          strokeLinecap="round"
          strokeLinejoin="round"
        />

        {/* Compact Solid Green Block (visibly smaller -> shows -77% visually!) */}
        <rect
          x="238"
          y="279"
          width="104"
          height="64"
          rx="11"
          fill={PALETTE.green}
        />
        <text
          x="290"
          y="308"
          textAnchor="middle"
          fill={PALETTE.white}
          fontFamily={FONTS.mono}
          fontSize="18.5"
          fontWeight="700"
        >
          3,40 GiB
        </text>
        <text
          x="290"
          y="329"
          textAnchor="middle"
          fill={PALETTE.greenPale}
          fontFamily={FONTS.mono}
          fontSize="10.8"
          fontWeight="700"
        >
          27 UFs · ZSTD
        </text>
      </g>
    </svg>
  );
};

/**
 * STAGE 03: BBOX + HTTP Range — Hierarchical Double-Zoom Grid (State 4x4 -> Sub-Quadrant 3x3 -> Granular Box -> 115 KB)
 */
export const DiagramBboxRange: React.FC<{ active?: boolean }> = ({ active = false }) => {
  // Level 1: State Grid (4x4) on top-left
  const g1X = 16;
  const g1Y = 36;
  const c1 = 36;
  const t1Col = 2;
  const t1Row = 1;
  const t1X = g1X + t1Col * c1;
  const t1Y = g1Y + t1Row * c1;

  // Level 2: Sub-Quadrant Grid (3x3) on top-right
  const g2X = 206;
  const g2Y = 36;
  const c2 = 44;
  const t2Col = 1;
  const t2Row = 1;
  const t2X = g2X + t2Col * c2;
  const t2Y = g2Y + t2Row * c2;

  return (
    <svg width="100%" height="100%" viewBox="0 0 360 370" fill="none">
      {/* Level 1 Caption */}
      <text
        x={g1X + c1 * 2}
        y="22"
        textAnchor="middle"
        fill={PALETTE.muted}
        fontFamily={FONTS.mono}
        fontSize="10.8"
        fontWeight="700"
        letterSpacing="0.4"
      >
        1. GRADE DO ESTADO
      </text>

      {/* Level 2 Caption */}
      <text
        x={g2X + c2 * 1.5}
        y="22"
        textAnchor="middle"
        fill={PALETTE.green}
        fontFamily={FONTS.mono}
        fontSize="10.8"
        fontWeight="700"
        letterSpacing="0.4"
      >
        2. SUB-QUADRANTE
      </text>

      {/* LEVEL 1: 4x4 State Grid */}
      <rect
        x={g1X}
        y={g1Y}
        width={c1 * 4}
        height={c1 * 4}
        rx="9"
        fill="#E9EFE9"
        stroke="#CBD5E1"
        strokeWidth="1.6"
      />
      {[0, 1, 2, 3].map((r) =>
        [0, 1, 2, 3].map((c) => {
          const isTarget = r === t1Row && c === t1Col;
          if (isTarget) return null;
          const x = g1X + c * c1;
          const y = g1Y + r * c1;
          return (
            <rect
              key={`l1-${r}-${c}`}
              x={x + 2}
              y={y + 2}
              width={c1 - 4}
              height={c1 - 4}
              rx="4"
              fill={PALETTE.white}
              fillOpacity="0.68"
              stroke="#CBD5E1"
              strokeWidth="1"
            />
          );
        })
      )}

      {/* Projection Beam 1: State Cell -> Sub-Quadrant 3x3 */}
      <polygon
        points={`${t1X + c1 - 1},${t1Y + 2} ${g2X},${g2Y + 4} ${g2X},${g2Y + c2 * 3 - 4} ${t1X + c1 - 1},${t1Y + c1 - 2}`}
        fill={PALETTE.greenSoft}
        fillOpacity="0.58"
      />
      <line x1={t1X + c1 - 1} y1={t1Y + 2} x2={g2X} y2={g2Y + 4} stroke={PALETTE.green} strokeWidth="1.5" strokeDasharray="3.5 2.5" />
      <line x1={t1X + c1 - 1} y1={t1Y + c1 - 2} x2={g2X} y2={g2Y + c2 * 3 - 4} stroke={PALETTE.green} strokeWidth="1.5" strokeDasharray="3.5 2.5" />

      {/* Active Cell in Level 1 */}
      <rect
        x={t1X + 1}
        y={t1Y + 1}
        width={c1 - 2}
        height={c1 - 2}
        rx="5"
        fill={PALETTE.greenSoft}
        stroke={PALETTE.green}
        strokeWidth="2.4"
      />
      <rect x={t1X + 8} y={t1Y + 8} width={c1 - 16} height={c1 - 16} rx="2.5" fill={PALETTE.green} fillOpacity="0.85" />

      {/* LEVEL 2: 3x3 Sub-Quadrant Grid */}
      <rect
        x={g2X}
        y={g2Y}
        width={c2 * 3}
        height={c2 * 3}
        rx="9"
        fill={PALETTE.white}
        stroke={PALETTE.green}
        strokeWidth="1.8"
      />
      {[0, 1, 2].map((r) =>
        [0, 1, 2].map((c) => {
          const isTarget = r === t2Row && c === t2Col;
          if (isTarget) return null;
          const x = g2X + c * c2;
          const y = g2Y + r * c2;
          return (
            <g key={`l2-${r}-${c}`}>
              <rect
                x={x + 2.5}
                y={y + 2.5}
                width={c2 - 5}
                height={c2 - 5}
                rx="4.5"
                fill="#F8FAF8"
                stroke="#CBD5E1"
                strokeWidth="1.1"
              />
              <polygon
                points={`${x + 10},${y + 28} ${x + 16},${y + 12} ${x + 31},${y + 15} ${x + 29},${y + 31}`}
                fill="#E2E8F0"
                opacity="0.85"
              />
            </g>
          );
        })
      )}

      {/* Active Granular Box inside Level 2 */}
      <rect
        x={t2X + 1.5}
        y={t2Y + 1.5}
        width={c2 - 3}
        height={c2 - 3}
        rx="5"
        fill={PALETTE.greenSoft}
        stroke={PALETTE.green}
        strokeWidth={active ? "3" : "2.4"}
      />
      <polygon
        points={`${t2X + 9},${t2Y + 25} ${t2X + 16},${t2Y + 10} ${t2X + 33},${t2Y + 14} ${t2X + 30},${t2Y + 31}`}
        fill={PALETTE.green}
      />
      {/* Corner Targeting Brackets on Sub-Quadrant Target */}
      <path
        d={`M${t2X - 3} ${t2Y + 7}V${t2Y - 3}H${t2X + 7} M${t2X + c2 - 7} ${t2Y - 3}H${t2X + c2 + 3}V${t2Y + 7} M${t2X - 3} ${t2Y + c2 - 7}V${t2Y + c2 + 3}H${t2X + 7} M${t2X + c2 - 7} ${t2Y + c2 + 3}H${t2X + c2 + 3}V${t2Y + c2 - 7}`}
        stroke={PALETTE.green}
        strokeWidth="2"
        strokeLinecap="round"
      />

      {/* Projection Beam 2 (Double Zoom): Sub-Quadrant Target -> Precision Granular Box (cleanly clear of label) */}
      <polygon
        points={`${t2X + 4},${t2Y + c2 - 1} ${t2X + c2 - 4},${t2Y + c2 - 1} 170,214 128,214`}
        fill={PALETTE.greenSoft}
        fillOpacity="0.52"
      />
      <line x1={t2X + 4} y1={t2Y + c2} x2="128" y2="214" stroke={PALETTE.green} strokeWidth="1.5" strokeDasharray="3.5 2.5" />
      <line x1={t2X + c2 - 4} y1={t2Y + c2} x2="170" y2="214" stroke={PALETTE.green} strokeWidth="1.5" strokeDasharray="3.5 2.5" />

      {/* LEVEL 3: Granular Property Zoom Box (bottom-left) */}
      <text
        x="20"
        y="204"
        textAnchor="start"
        fill={PALETTE.green}
        fontFamily={FONTS.mono}
        fontSize="10.4"
        fontWeight="700"
      >
        3. BOX GRANULAR
      </text>
      <rect
        x="18"
        y="214"
        width="156"
        height="102"
        rx="13"
        fill="#ECFDF5"
        stroke={PALETTE.green}
        strokeWidth={active ? "2.8" : "2.2"}
      />
      {/* Neighboring crisp polygons inside granular zoom box */}
      <polygon
        points="28,286 44,232 82,240 72,296"
        fill={PALETTE.greenPale}
        stroke={PALETTE.green}
        strokeWidth="1.4"
        strokeLinejoin="round"
      />
      <polygon
        points="76,294 86,230 132,238 122,298 94,304"
        fill={PALETTE.green}
        fillOpacity="0.88"
        stroke={PALETTE.white}
        strokeWidth="1.8"
        strokeLinejoin="round"
      />
      <polygon
        points="126,294 135,244 164,250 158,298"
        fill={PALETTE.greenMid}
        fillOpacity="0.52"
        stroke={PALETTE.green}
        strokeWidth="1.3"
        strokeLinejoin="round"
      />
      {/* River curve crossing parcel boundary */}
      <path d="M24 270C64 256 112 280 168 262" stroke="#FFFFFF" strokeWidth="1.8" strokeOpacity="0.85" fill="none" />
      <rect x="86" y="256" width="38" height="17" rx="4" fill={PALETTE.ink} fillOpacity="0.85" />
      <text x="105" y="268" textAnchor="middle" fill={PALETTE.white} fontFamily={FONTS.mono} fontSize="9.5" fontWeight="700">
        CAR
      </text>

      {/* Surgical Horizontal Arrow from Granular Box to HTTP Range Card */}
      <path d="M178 265H204" stroke={PALETTE.green} strokeWidth="2.6" strokeLinecap="round" />
      <path d="M198 258L207 265L198 272" stroke={PALETTE.green} strokeWidth="2.6" strokeLinecap="round" strokeLinejoin="round" />

      {/* HTTP Range Byte Packet Card (bottom-right) */}
      <rect x="210" y="216" width="136" height="98" rx="13" fill={PALETTE.ink} />
      <text
        x="278"
        y="239"
        textAnchor="middle"
        fill={PALETTE.greenPale}
        fontFamily={FONTS.mono}
        fontSize="10.5"
        fontWeight="700"
        letterSpacing="0.5"
      >
        HTTP RANGE 206
      </text>
      <text
        x="278"
        y="271"
        textAnchor="middle"
        fill={PALETTE.white}
        fontFamily={FONTS.mono}
        fontSize="18.5"
        fontWeight="800"
      >
        3,31% lido
      </text>
      <rect x="224" y="284" width="108" height="20" rx="10" fill="rgba(134, 239, 172, 0.16)" />
      <text
        x="278"
        y="298"
        textAnchor="middle"
        fill={PALETTE.greenPale}
        fontFamily={FONTS.mono}
        fontSize="9.8"
        fontWeight="700"
      >
        SeaweedFS real
      </text>

      {/* Bottom Byte-Offset Bar */}
      <g>
        <rect x="18" y="332" width="326" height="24" rx="12" fill={PALETTE.neutralBg} />
        <rect x="170" y="336" width="16" height="16" rx="4" fill={PALETTE.green} />
        <text x="94" y="348" textAnchor="middle" fill={PALETTE.muted} fontFamily={FONTS.mono} fontSize="10" fontWeight="600">
          96,7% pulado (18 GETs)
        </text>
        <text x="266" y="348" textAnchor="middle" fill={PALETTE.green} fontFamily={FONTS.mono} fontSize="10" fontWeight="700">
          6,76 MB → 13,2 KB
        </text>
      </g>
    </svg>
  );
};

/**
 * STAGE 04: DuckDB Vectorized Engine + Cache LRU Lightning Ring -> 3 Output Destinations
 */
export const DiagramDuckDbOutput: React.FC<{ active?: boolean }> = ({ active = false }) => (
  <svg width="100%" height="100%" viewBox="0 0 360 370" fill="none">
    {/* Top Floating Badges (clear of orbital ring!) */}
    <rect x="18" y="14" width="122" height="30" rx="15" fill={PALETTE.green} />
    <text
      x="79"
      y="33.5"
      textAnchor="middle"
      fill={PALETTE.white}
      fontFamily={FONTS.mono}
      fontSize="13.5"
      fontWeight="700"
    >
      36,58 ms
    </text>

    <rect
      x="194"
      y="14"
      width="148"
      height="30"
      rx="15"
      fill={PALETTE.white}
      stroke={PALETTE.green}
      strokeWidth="1.8"
    />
    {/* Crisp Lightning Bolt Icon */}
    <path d="M214 20.5L207 30H213L211 38L220 28H213.5L214 20.5Z" fill={PALETTE.green} />
    <text
      x="278"
      y="33.5"
      textAnchor="middle"
      fill={PALETTE.green}
      fontFamily={FONTS.mono}
      fontSize="11.5"
      fontWeight="700"
    >
      0,72 ms/req
    </text>

    {/* Outer Cache LRU Orbital Ring */}
    <ellipse
      cx="180"
      cy="128"
      rx="142"
      ry="66"
      fill={PALETTE.greenSoft}
      fillOpacity="0.44"
      stroke={PALETTE.green}
      strokeWidth={active ? "2.4" : "1.9"}
      strokeDasharray="7 5"
    />
    {/* Orbital directional arrowheads */}
    <path d="M42 120L38 131L48 128" stroke={PALETTE.green} strokeWidth="2.3" strokeLinecap="round" strokeLinejoin="round" />
    <path d="M318 136L322 125L312 128" stroke={PALETTE.green} strokeWidth="2.3" strokeLinecap="round" strokeLinejoin="round" />

    {/* Center Vectorized Engine Core (DuckDB Spatial) — generous width so chevrons never touch text! */}
    <rect
      x="70"
      y="84"
      width="220"
      height="88"
      rx="16"
      fill={PALETTE.ink}
      stroke={PALETTE.green}
      strokeWidth="2.6"
    />
    {/* Vectorized parallel chevrons left */}
    <g stroke={PALETTE.greenPale} strokeWidth="2.3" strokeLinecap="round" strokeLinejoin="round">
      <path d="M86 108L93 113.5L86 119" />
      <path d="M86 123L93 128.5L86 134" />
      <path d="M86 138L93 143.5L86 149" />
    </g>
    {/* Vectorized parallel chevrons right */}
    <g stroke={PALETTE.greenPale} strokeWidth="2.3" strokeLinecap="round" strokeLinejoin="round">
      <path d="M267 108L274 113.5L267 119" />
      <path d="M267 123L274 128.5L267 134" />
      <path d="M267 138L274 143.5L267 149" />
    </g>
    <text
      x="180"
      y="124"
      textAnchor="middle"
      fill={PALETTE.white}
      fontFamily={FONTS.display}
      fontSize="26"
      fontWeight="800"
      letterSpacing="-0.5"
    >
      DuckDB
    </text>
    <text
      x="180"
      y="148"
      textAnchor="middle"
      fill={PALETTE.greenPale}
      fontFamily={FONTS.mono}
      fontSize="11"
      fontWeight="700"
      letterSpacing="0.7"
    >
      POOL 4×2 · SPATIAL
    </text>

    {/* Clean 3-Way Branching Output Arrows (starting cleanly from bottom of engine core) */}
    <path d="M180 172V220" stroke={PALETTE.green} strokeWidth="2.5" />
    <path d="M64 220H296" stroke={PALETTE.green} strokeWidth="2.5" strokeLinecap="round" />
    <path d="M64 220V248" stroke={PALETTE.green} strokeWidth="2.5" />
    <path d="M180 220V248" stroke={PALETTE.green} strokeWidth="2.5" />
    <path d="M296 220V248" stroke={PALETTE.green} strokeWidth="2.5" />
    {/* Arrowheads */}
    <path d="M58 242L64 250L70 242" stroke={PALETTE.green} strokeWidth="2.3" strokeLinecap="round" strokeLinejoin="round" />
    <path d="M174 242L180 250L186 242" stroke={PALETTE.green} strokeWidth="2.3" strokeLinecap="round" strokeLinejoin="round" />
    <path d="M290 242L296 250L302 242" stroke={PALETTE.green} strokeWidth="2.3" strokeLinecap="round" strokeLinejoin="round" />

    {/* Destination 1: Mapa */}
    <g>
      <rect x="14" y="256" width="100" height="98" rx="12" fill={PALETTE.white} stroke="#CBD5E1" strokeWidth="1.6" />
      <polygon
        points="45,301 56,274 82,280 77,304"
        fill={PALETTE.greenSoft}
        stroke={PALETTE.green}
        strokeWidth="2"
        strokeLinejoin="round"
      />
      <circle cx="64" cy="288" r="4" fill={PALETTE.green} />
      <text x="64" y="328" textAnchor="middle" fill={PALETTE.ink} fontFamily={FONTS.display} fontSize="14.5" fontWeight="800">
        7 Camadas
      </text>
      <text x="64" y="344" textAnchor="middle" fill={PALETTE.muted} fontFamily={FONTS.mono} fontSize="9.6" fontWeight="600">
        27 UFs·OpenASV
      </text>
    </g>

    {/* Destination 2: QGIS / OGC */}
    <g>
      <rect x="130" y="256" width="100" height="98" rx="12" fill={PALETTE.white} stroke="#CBD5E1" strokeWidth="1.6" />
      <polygon
        points="180,270 202,281 180,292 158,281"
        fill={PALETTE.greenSoft}
        stroke={PALETTE.green}
        strokeWidth="2"
        strokeLinejoin="round"
      />
      <path d="M158 291L180 302L202 291" stroke={PALETTE.green} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
      <path d="M158 299L180 310L202 299" stroke={PALETTE.green} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
      <text x="180" y="328" textAnchor="middle" fill={PALETTE.ink} fontFamily={FONTS.display} fontSize="14.5" fontWeight="800">
        PyQGIS / OGC
      </text>
      <text x="180" y="344" textAnchor="middle" fill={PALETTE.muted} fontFamily={FONTS.mono} fontSize="9.8" fontWeight="600">
        EPSG:4674
      </text>
    </g>

    {/* Destination 3: Bancos · 0 CPF */}
    <g>
      <rect x="246" y="256" width="100" height="98" rx="12" fill={PALETTE.white} stroke={PALETTE.greenBorder} strokeWidth="1.8" />
      <path
        d="M296 269L312 276V289C312 299 304.5 306 296 310C287.5 306 280 299 280 289V276L296 269Z"
        fill={PALETTE.greenSoft}
        stroke={PALETTE.green}
        strokeWidth="2"
        strokeLinejoin="round"
      />
      <path d="M289.5 289.5L294 294L303.5 284.5" stroke={PALETTE.green} strokeWidth="2.3" strokeLinecap="round" strokeLinejoin="round" />
      <text x="296" y="328" textAnchor="middle" fill={PALETTE.ink} fontFamily={FONTS.display} fontSize="14.5" fontWeight="800">
        Pré-triagem
      </text>
      <rect x="267" y="333" width="58" height="16" rx="8" fill={PALETTE.greenSoft} />
      <text x="296" y="344.5" textAnchor="middle" fill={PALETTE.green} fontFamily={FONTS.mono} fontSize="10.2" fontWeight="700">
        0 CPF
      </text>
    </g>
  </svg>
);

/** Clean Directional Connector Arrow between cards */
export const PipelineArrow: React.FC<{ lit?: boolean; red?: boolean }> = ({
  lit = true,
  red = false,
}) => (
  <svg width="28" height="28" viewBox="0 0 28 28" fill="none">
    <path
      d="M4 14H22"
      stroke={red ? PALETTE.red : lit ? PALETTE.green : "#94A3B8"}
      strokeWidth={red ? "3.2" : "2.6"}
      strokeLinecap="round"
    />
    <path
      d="M16 8L23 14L16 20"
      stroke={red ? PALETTE.red : lit ? PALETTE.green : "#94A3B8"}
      strokeWidth={red ? "3.2" : "2.6"}
      strokeLinecap="round"
      strokeLinejoin="round"
    />
  </svg>
);
