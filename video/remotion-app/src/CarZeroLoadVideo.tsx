import React, { useEffect, useState } from "react";
import {
  AbsoluteFill,
  Audio,
  Sequence,
  continueRender,
  delayRender,
  interpolate,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import timeline from "../public/timeline.json";
import {
  Scene01Dor,
  Scene02Diferencial,
  Scene03DemoMapa,
  Scene04DemoCredito,
  Scene05DemoGargalos,
  Scene05bHojeGargalo,
  Scene05cArquiteturaSolucao,
  Scene06Benchmarks,
  Scene07Escala,
} from "./scenes";
import {
  BrandMark,
  COLORS,
  CartographicHairlines,
  DARK_SCENE_IDS,
  FONTS,
  SHADOWS,
} from "./theme";

const SCENE_MAP: Record<string, React.FC> = {
  "01_dor": Scene01Dor,
  "02_diferencial": Scene02Diferencial,
  "03_demo_mapa": Scene03DemoMapa,
  "04_demo_credito": Scene04DemoCredito,
  "05_demo_gargalos": Scene05DemoGargalos,
  "05b_hoje_gargalo": Scene05bHojeGargalo,
  "05c_arquitetura_solucao": Scene05cArquiteturaSolucao,
  "06_benchmarks": Scene06Benchmarks,
  "07_escala": Scene07Escala,
};

export const CarZeroLoadVideo: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const curSec = frame / fps;

  // Wait for Google Fonts (Bricolage Grotesque, DM Sans, JetBrains Mono) before rendering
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

  // Active scene for adaptive HUD + captions
  const activeScene =
    timeline.scenes.find(
      (s) => frame >= s.start_frame && frame < s.start_frame + s.duration_frames
    ) ||
    (frame < timeline.scenes[0].start_frame
      ? timeline.scenes[0]
      : timeline.scenes[timeline.scenes.length - 1]);

  const isDark = DARK_SCENE_IDS.has(activeScene.id);

  const localSec = Math.max(0, curSec - activeScene.start_s);
  const activeCaption = activeScene.captions.find(
    (c) => localSec >= c.start - 0.05 && localSec <= c.end + 0.22
  );

  const fmtTime = (sec: number) => {
    const m = Math.floor(sec / 60);
    const s = Math.floor(sec % 60);
    return `${m}:${s.toString().padStart(2, "0")}`;
  };

  return (
    <AbsoluteFill
      style={{
        background: isDark ? COLORS.darkBg : COLORS.paper,
        fontFamily: FONTS.body,
        color: isDark ? COLORS.chalk : COLORS.ink,
      }}
    >
      {/* Subtle architectural hairlines on light paper scenes */}
      {!isDark && <CartographicHairlines />}

      {/* Ambient ducked background music */}
      <Audio src={staticFile(timeline.bgm_file)} volume={0.52} />

      {/* Synchronized scenes + neural narration */}
      {timeline.scenes.map((scene) => {
        const Comp = SCENE_MAP[scene.id];
        return (
          <Sequence
            key={scene.id}
            from={scene.start_frame}
            durationInFrames={scene.duration_frames}
          >
            <SceneWrapper durationInFrames={scene.duration_frames}>
              <Comp />
            </SceneWrapper>
            <Audio src={staticFile(scene.audio_file)} volume={1.0} />
          </Sequence>
        );
      })}

      {/* MINIMALIST EDITORIAL TOP HUD */}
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
        {/* Left: Monochromatic Brand Lockup */}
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
          <span
            style={{
              color: isDark ? "rgba(134,168,150,0.45)" : COLORS.lineStrong,
              fontSize: 14,
            }}
          >
            /
          </span>
          <span
            style={{
              color: isDark ? COLORS.sage : COLORS.inkMuted,
              fontSize: 13.5,
              fontWeight: 500,
              letterSpacing: 0.1,
            }}
          >
            Atlas Nacional do CAR · 27 UFs
          </span>
        </div>

        {/* Right: Discreet Chapter & Tabular Clock */}
        <div style={{ display: "flex", alignItems: "center", gap: 20 }}>
          <span
            style={{
              fontSize: 13.5,
              fontWeight: 600,
              color: isDark ? COLORS.chalkMuted : COLORS.inkMid,
              letterSpacing: 0.1,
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

      {/* REFINED ACCESSIBLE CAPTIONS */}
      {activeCaption && (
        <div
          style={{
            position: "absolute",
            bottom: 28,
            left: 120,
            right: 120,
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
              fontSize: 22,
              fontWeight: 500,
              padding: "11px 28px",
              borderRadius: 10,
              textAlign: "center",
              lineHeight: 1.36,
              maxWidth: 1480,
              boxShadow: SHADOWS.caption,
              letterSpacing: -0.1,
            }}
          >
            {activeCaption.text}
          </div>
        </div>
      )}

      {/* ULTRA-THIN 3PX SOLID FOREST GREEN PROGRESS BAR */}
      <div
        style={{
          position: "absolute",
          bottom: 12,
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
              <div
                style={{
                  width: `${pct}%`,
                  height: "100%",
                  background: COLORS.brand,
                }}
              />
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
  const fadeIn = interpolate(frame, [0, 12], [0, 1], {
    extrapolateRight: "clamp",
  });
  const fadeOut = interpolate(
    frame,
    [durationInFrames - 10, durationInFrames],
    [1, 0],
    { extrapolateLeft: "clamp" }
  );
  return (
    <AbsoluteFill style={{ opacity: Math.min(fadeIn, fadeOut) }}>
      {children}
    </AbsoluteFill>
  );
};
