import React from "react";
import {
  AbsoluteFill,
  Audio,
  Sequence,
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
  Scene06Benchmarks,
  Scene07Escala,
} from "./scenes";

const SCENE_MAP: Record<string, React.FC> = {
  "01_dor": Scene01Dor,
  "02_diferencial": Scene02Diferencial,
  "03_demo_mapa": Scene03DemoMapa,
  "04_demo_credito": Scene04DemoCredito,
  "05_demo_gargalos": Scene05DemoGargalos,
  "06_benchmarks": Scene06Benchmarks,
  "07_escala": Scene07Escala,
};

export const CarZeroLoadVideo: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const curSec = frame / fps;

  // Cena ativa para HUD + Legendas
  const activeScene =
    timeline.scenes.find(
      (s) => frame >= s.start_frame && frame < s.start_frame + s.duration_frames
    ) || timeline.scenes[timeline.scenes.length - 1];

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
        background:
          "radial-gradient(circle at 18% 15%, #123363 0%, #071426 52%, #051d18 100%)",
        fontFamily: '"Inter", "Segoe UI", system-ui, sans-serif',
      }}
    >
      {/* Subtle animated geospatial grid backdrop */}
      <AbsoluteFill
        style={{
          backgroundImage:
            "linear-gradient(rgba(56,189,248,0.05) 1px, transparent 1px), linear-gradient(90deg, rgba(56,189,248,0.05) 1px, transparent 1px)",
          backgroundSize: "64px 64px",
          opacity: 0.75,
        }}
      />

      {/* Trilha sonora ambiente ducked */}
      <Audio src={staticFile(timeline.bgm_file)} volume={0.52} />

      {/* Cenas + narração neural sincronizada */}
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

      {/* TOP HUD */}
      <div
        style={{
          position: "absolute",
          top: 18,
          left: 64,
          right: 64,
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          zIndex: 20,
        }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
          <div
            style={{
              background: "#facc15",
              color: "#0c326f",
              fontWeight: 900,
              fontSize: 13,
              padding: "4px 10px",
              borderRadius: 6,
            }}
          >
            CAR DPG
          </div>
          <span style={{ color: "#fff", fontWeight: 800, fontSize: 17 }}>
            CAR-ZeroLoad
          </span>
          <span style={{ color: "#94a3b8", fontSize: 14 }}>
            · 27 UFs · 8,45M Imóveis · InovaCAR Desafio 3
          </span>
        </div>

        <div style={{ display: "flex", alignItems: "center", gap: 14 }}>
          <div
            style={{
              background: "rgba(15,23,42,0.82)",
              border: "1px solid rgba(56,189,248,0.42)",
              color: "#e0f2fe",
              padding: "5px 15px",
              borderRadius: 999,
              fontSize: 14,
              fontWeight: 700,
            }}
          >
            {activeScene.chapter}
          </div>
          <div
            style={{
              color: "#94a3b8",
              fontFamily: "monospace",
              fontSize: 14,
              fontWeight: 700,
            }}
          >
            {fmtTime(curSec)} / {fmtTime(timeline.total_seconds)}
          </div>
        </div>
      </div>

      {/* LEGENDAS ACESSÍVEIS SINCRONIZADAS */}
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
              background: "rgba(4, 10, 22, 0.88)",
              border: "1px solid rgba(148,163,184,0.3)",
              color: "#f8fafc",
              fontSize: 22,
              fontWeight: 600,
              padding: "10px 24px",
              borderRadius: 11,
              textAlign: "center",
              lineHeight: 1.32,
              maxWidth: 1520,
              boxShadow: "0 10px 28px rgba(0,0,0,0.48)",
            }}
          >
            {activeCaption.text}
          </div>
        </div>
      )}

      {/* BARRA DE PROGRESSO DE CAPÍTULOS NO RODAPÉ */}
      <div
        style={{
          position: "absolute",
          bottom: 10,
          left: 64,
          right: 64,
          display: "flex",
          gap: 6,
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
                height: 5,
                background: "rgba(148,163,184,0.25)",
                borderRadius: 4,
                overflow: "hidden",
              }}
            >
              <div
                style={{
                  width: `${pct}%`,
                  height: "100%",
                  background: "linear-gradient(90deg, #38bdf8, #4ade80)",
                }}
              />
            </div>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};

const SceneWrapper: React.FC<{ durationInFrames: number; children: React.ReactNode }> = ({
  durationInFrames,
  children,
}) => {
  const frame = useCurrentFrame();
  const fadeIn = interpolate(frame, [0, 10], [0, 1], { extrapolateRight: "clamp" });
  const fadeOut = interpolate(
    frame,
    [durationInFrames - 10, durationInFrames],
    [1, 0],
    { extrapolateLeft: "clamp" }
  );
  return <AbsoluteFill style={{ opacity: Math.min(fadeIn, fadeOut) }}>{children}</AbsoluteFill>;
};
