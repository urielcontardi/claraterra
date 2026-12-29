import React from "react";

export const COLORS = {
  // Light Editorial Palette (Cartographic Atlas)
  paper: "#F6F8F5",
  surface: "#FFFFFF",
  surfaceTint: "#F0F4EF",
  line: "#DDE4DD",
  lineStrong: "#C8D4C9",
  ink: "#0F241C",
  inkMid: "#3A4F46",
  inkMuted: "#5A6D64",

  // Dark Editorial Bookend Palette (Monochromatic Deep Matte Forest)
  darkBg: "#0D1B16",
  darkSurface: "#13251F",
  darkLine: "rgba(244, 246, 243, 0.12)",
  darkLineStrong: "rgba(134, 168, 150, 0.28)",
  chalk: "#F4F6F3",
  chalkMuted: "#B8C7BF",
  sage: "#86A896",

  // Single Brand Accent
  brand: "#166534",
  brandTint: "#EAF4EE",
  brandLine: "rgba(22, 101, 52, 0.28)",

  // Restrained Problem Signal (small indicators only)
  problem: "#A63232",
  problemTint: "#FAF1F1",
  problemLine: "rgba(166, 50, 50, 0.24)",

  // Captions
  captionBg: "rgba(15, 36, 28, 0.90)",
  captionText: "#F8FAF8",
} as const;

export const FONTS = {
  display: '"Bricolage Grotesque", "DM Sans", system-ui, sans-serif',
  body: '"DM Sans", system-ui, -apple-system, sans-serif',
  mono: '"JetBrains Mono", ui-monospace, SFMono-Regular, monospace',
} as const;

export const SHADOWS = {
  card: "0 8px 24px rgba(15, 36, 28, 0.055)",
  cardElevated: "0 16px 40px rgba(15, 36, 28, 0.08)",
  browser: "0 20px 52px rgba(15, 36, 28, 0.095)",
  caption: "0 8px 24px rgba(15, 36, 28, 0.22)",
} as const;

export const DARK_SCENE_IDS = new Set(["01_dor", "07_escala"]);

export const BrandMark: React.FC<{ size?: number; dark?: boolean }> = ({
  size = 28,
  dark = false,
}) => (
  <div
    style={{
      width: size,
      height: size,
      borderRadius: Math.round(size * 0.27),
      background: dark ? COLORS.chalk : COLORS.ink,
      color: dark ? COLORS.darkBg : COLORS.chalk,
      display: "flex",
      alignItems: "center",
      justifyContent: "center",
      flexShrink: 0,
    }}
  >
    <svg
      width={Math.round(size * 0.64)}
      height={Math.round(size * 0.64)}
      viewBox="0 0 24 24"
      fill="none"
    >
      <path
        d="M12 2.5L20.5 7.3V16.7L12 21.5L3.5 16.7V7.3L12 2.5Z"
        stroke="currentColor"
        strokeWidth="1.95"
        strokeLinejoin="round"
      />
      <path
        d="M6.5 15.2C8.9 11.8 15.1 11.8 17.5 15.2"
        stroke="currentColor"
        strokeWidth="1.95"
        strokeLinecap="round"
      />
      <circle cx="12" cy="8.8" r="2.1" fill="currentColor" />
    </svg>
  </div>
);

/**
 * Subtle topographic contour watermark for dark editorial bookends (zero neon, pure hairline).
 */
export const TopographicWatermark: React.FC<{ align?: "right" | "center" }> = ({
  align = "right",
}) => (
  <svg
    width="1920"
    height="1080"
    viewBox="0 0 1920 1080"
    fill="none"
    style={{
      position: "absolute",
      inset: 0,
      pointerEvents: "none",
      opacity: 0.075,
    }}
  >
    <g
      stroke={COLORS.sage}
      strokeWidth="1"
      transform={align === "right" ? "translate(420, -60)" : "translate(0, 0)"}
    >
      <ellipse cx="960" cy="540" rx="760" ry="440" />
      <ellipse cx="960" cy="540" rx="640" ry="360" />
      <ellipse cx="960" cy="540" rx="520" ry="285" />
      <ellipse cx="960" cy="540" rx="400" ry="215" />
      <ellipse cx="960" cy="540" rx="285" ry="150" />
      <ellipse cx="960" cy="540" rx="175" ry="92" />
      <line x1="120" y1="540" x2="1800" y2="540" strokeDasharray="4 8" />
      <line x1="960" y1="60" x2="960" y2="1020" strokeDasharray="4 8" />
    </g>
  </svg>
);

/**
 * Subtle cartographic corner registration ticks on light paper scenes.
 */
export const CartographicHairlines: React.FC = () => (
  <svg
    width="1920"
    height="1080"
    viewBox="0 0 1920 1080"
    fill="none"
    style={{
      position: "absolute",
      inset: 0,
      pointerEvents: "none",
    }}
  >
    {/* Subtle top/bottom editorial margin hairlines */}
    <line x1="72" y1="66" x2="1848" y2="66" stroke={COLORS.line} strokeWidth="1" />
    {/* Minimal corner crosshairs */}
    <g stroke={COLORS.lineStrong} strokeWidth="1">
      <line x1="66" y1="66" x2="78" y2="66" />
      <line x1="72" y1="60" x2="72" y2="72" />
      <line x1="1842" y1="66" x2="1854" y2="66" />
      <line x1="1848" y1="60" x2="1848" y2="72" />
    </g>
  </svg>
);
