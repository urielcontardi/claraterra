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
import timeline from "../public/timeline_prototipo.json";
import {
  BrandMark,
  COLORS,
  FONTS,
  SHADOWS,
  TopographicWatermark,
} from "./theme";
import type { VideoProps } from "./PitchFinal";

const BOOKEND_IDS = new Set(["D01_abertura", "D07_encerramento"]);

const OpeningCard: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const s0 = spring({ frame, fps, config: { damping: 22, stiffness: 100 } });
  const s1 = spring({ frame: frame - 18, fps, config: { damping: 20, stiffness: 100 } });

  return (
    <AbsoluteFill
      style={{
        background: COLORS.darkBg,
        fontFamily: FONTS.body,
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
        justifyContent: "center",
        padding: "80px 100px 130px",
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
          transform: `translateY(${interpolate(s0, [0, 1], [18, 0])}px)`,
        }}
      >
        <div
          style={{
            display: "inline-flex",
            alignItems: "center",
            gap: 10,
            fontFamily: FONTS.mono,
            fontSize: 13.5,
            fontWeight: 700,
            letterSpacing: 2,
            textTransform: "uppercase",
            color: COLORS.sage,
          }}
        >
          <span style={{ width: 8, height: 8, borderRadius: 99, background: "#22C55E" }} />
          INOVACAR · DESAFIO 3 · DEMONSTRAÇÃO TÉCNICA AO VIVO
        </div>

        <div style={{ display: "flex", alignItems: "center", gap: 22, marginTop: 28 }}>
          <BrandMark size={66} dark />
          <h1
            style={{
              margin: 0,
              fontFamily: FONTS.display,
              fontSize: 78,
              fontWeight: 800,
              color: COLORS.chalk,
              letterSpacing: -2.2,
              lineHeight: 1.02,
            }}
          >
            CAR-ZeroLoad
          </h1>
        </div>

        <p
          style={{
            margin: "22px 0 0",
            fontSize: 26,
            color: COLORS.chalkMuted,
            maxWidth: 1120,
            lineHeight: 1.4,
          }}
        >
          Protótipo em produção nos{" "}
          <strong style={{ color: COLORS.chalk }}>27 estados · 8,45 milhões de imóveis</strong>
        </p>
      </div>

      <div
        style={{
          position: "relative",
          zIndex: 2,
          marginTop: 42,
          display: "inline-flex",
          alignItems: "center",
          gap: 18,
          background: COLORS.darkSurface,
          border: `1px solid ${COLORS.darkLineStrong}`,
          borderRadius: 999,
          padding: "13px 32px",
          fontFamily: FONTS.mono,
          fontSize: 16.5,
          fontWeight: 600,
          color: COLORS.chalk,
          opacity: s1,
          transform: `translateY(${interpolate(s1, [0, 1], [12, 0])}px)`,
        }}
      >
        <span style={{ color: COLORS.sage }}>https://proposal.contardi.dev/</span>
        <span style={{ color: COLORS.darkLineStrong }}>·</span>
        <span>GPL-3.0</span>
        <span style={{ color: COLORS.darkLineStrong }}>·</span>
        <span>Tela Real 1080p</span>
      </div>
    </AbsoluteFill>
  );
};

const ClosingCard: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const s0 = spring({ frame, fps, config: { damping: 22, stiffness: 100 } });
  const s1 = spring({ frame: frame - 18, fps, config: { damping: 20, stiffness: 100 } });

  return (
    <AbsoluteFill
      style={{
        background: COLORS.darkBg,
        fontFamily: FONTS.body,
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
        justifyContent: "center",
        padding: "80px 100px 130px",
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
        <div
          style={{
            fontFamily: FONTS.mono,
            fontSize: 13.5,
            fontWeight: 700,
            letterSpacing: 2,
            textTransform: "uppercase",
            color: COLORS.sage,
          }}
        >
          100% CÓDIGO ABERTO GPL-3.0 · BEM PÚBLICO DIGITAL · ZERO LOCK-IN
        </div>

        <div style={{ display: "flex", alignItems: "center", gap: 22, marginTop: 26 }}>
          <BrandMark size={64} dark />
          <h1
            style={{
              margin: 0,
              fontFamily: FONTS.display,
              fontSize: 76,
              fontWeight: 800,
              color: COLORS.chalk,
              letterSpacing: -2.0,
              lineHeight: 1.02,
            }}
          >
            CAR-ZeroLoad
          </h1>
        </div>

        <p
          style={{
            margin: "20px 0 0",
            fontSize: 24,
            color: COLORS.chalkMuted,
            maxWidth: 1180,
            lineHeight: 1.42,
          }}
        >
          GeoParquet 1.1 · HTTP Range 206 · DuckDB Pool · Piloto IBAMA/FUNAI/ICMBio · LGPD v2
        </p>
      </div>

      <div
        style={{
          position: "relative",
          zIndex: 2,
          marginTop: 42,
          display: "inline-flex",
          alignItems: "center",
          gap: 18,
          background: COLORS.chalk,
          color: COLORS.ink,
          borderRadius: 999,
          padding: "16px 40px",
          fontSize: 21,
          fontWeight: 700,
          opacity: s1,
          transform: `translateY(${interpolate(s1, [0, 1], [12, 0])}px)`,
        }}
      >
        <span>Teste ao vivo</span>
        <span style={{ color: COLORS.lineStrong }}>|</span>
        <span style={{ fontFamily: FONTS.mono, color: COLORS.brand }}>
          https://proposal.contardi.dev/
        </span>
        <span style={{ color: COLORS.lineStrong }}>|</span>
        <span style={{ color: COLORS.inkMuted, fontSize: 18, fontWeight: 600 }}>
          InovaCAR · Desafio 3
        </span>
      </div>
    </AbsoluteFill>
  );
};

const FullScreenClip: React.FC<{
  videoSrc: string;
  startFrom?: number;
  playbackRate?: number;
}> = ({ videoSrc, startFrom = 0, playbackRate = 1 }) => (
  <AbsoluteFill style={{ background: COLORS.darkBg }}>
    <OffthreadVideo
      src={staticFile(videoSrc)}
      startFrom={startFrom}
      playbackRate={playbackRate}
      muted
      style={{
        width: "100%",
        height: "100%",
        objectFit: "cover",
      }}
    />
  </AbsoluteFill>
);

const SceneD05ExportOgcLote: React.FC<{ durationInFrames: number }> = ({ durationInFrames }) => {
  const part1Frames = Math.round(durationInFrames * 0.36);
  const part2Frames = Math.max(30, durationInFrames - part1Frames);
  return (
    <AbsoluteFill>
      <Sequence from={0} durationInFrames={part1Frames}>
        <FullScreenClip
          videoSrc="captures_final/clip_nlp_datas_export.mp4"
          startFrom={570} // 19.0s -> 26.0s (GeoParquet export + /ogc)
          playbackRate={7.0 / (part1Frames / 30)}
        />
      </Sequence>
      <Sequence from={part1Frames} durationInFrames={part2Frames}>
        <FullScreenClip
          videoSrc="captures_final/clip_pretriagem_lote.mp4"
          startFrom={0}
          playbackRate={22.4 / (part2Frames / 30)}
        />
      </Sequence>
    </AbsoluteFill>
  );
};

export const CarZeroLoadPrototipoFinal: React.FC<VideoProps> = ({ voiceEnabled = true }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const curSec = frame / fps;
  const liveDotOpacity = 0.45 + 0.55 * (0.5 + 0.5 * Math.sin(frame / 10));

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

  const isBookend = BOOKEND_IDS.has(activeScene.id);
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
    const durSec = durationInFrames / fps;
    switch (id) {
      case "D01_abertura":
        return <OpeningCard />;
      case "D02_mapa_satelite":
        return (
          <FullScreenClip
            videoSrc="captures_final/clip_mapa_satelite_vermelho.mp4"
            startFrom={0}
            playbackRate={27.0 / durSec}
          />
        );
      case "D03_piloto_mt":
        return (
          <FullScreenClip
            videoSrc="captures_final/clip_piloto_ambiental_mt.mp4"
            startFrom={0}
            playbackRate={25.8 / durSec}
          />
        );
      case "D04_nlp_datas_sql":
        return (
          <FullScreenClip
            videoSrc="captures_final/clip_nlp_datas_export.mp4"
            startFrom={0}
            playbackRate={19.0 / durSec}
          />
        );
      case "D05_export_ogc_lote":
        return <SceneD05ExportOgcLote durationInFrames={durationInFrames} />;
      case "D06_gargalos_bench":
        return (
          <FullScreenClip
            videoSrc="captures_final/clip_gargalos_velocidade.mp4"
            startFrom={0}
            playbackRate={26.6 / durSec}
          />
        );
      case "D07_encerramento":
        return <ClosingCard />;
      default:
        return null;
    }
  };

  return (
    <AbsoluteFill
      style={{
        background: COLORS.darkBg,
        fontFamily: FONTS.body,
        color: COLORS.chalk,
      }}
    >
      <Audio src={staticFile(timeline.bgm_file)} volume={0.46} />

      {timeline.scenes.map((scene) => (
        <Sequence
          key={scene.id}
          from={scene.start_frame}
          durationInFrames={scene.duration_frames}
        >
          <SceneFade durationInFrames={scene.duration_frames}>
            {renderScene(scene.id, scene.duration_frames)}
          </SceneFade>
          {voiceEnabled && <Audio src={staticFile(scene.audio_file)} volume={1.0} />}
        </Sequence>
      ))}

      {/* CLEAN BROADCAST LOWER-THIRD BAR (NON-OBSTRUCTIVE ON ALL 4 LIVE TABS) */}
      <div
        style={{
          position: "absolute",
          bottom: 22,
          left: 26,
          right: 26,
          display: "flex",
          alignItems: "flex-end",
          justifyContent: "space-between",
          gap: 18,
          zIndex: 30,
          pointerEvents: "none",
        }}
      >
        {/* Left: Compact Editorial Step Badge (only on live screens) */}
        {!isBookend ? (
          <div
            style={{
              background: "rgba(13, 27, 22, 0.90)",
              border: "1px solid rgba(134, 168, 150, 0.28)",
              borderLeft: `4px solid ${COLORS.brand}`,
              borderRadius: 10,
              padding: "10px 16px",
              display: "flex",
              flexDirection: "column",
              gap: 3,
              minWidth: 360,
              maxWidth: 500,
              boxShadow: SHADOWS.caption,
              flexShrink: 0,
            }}
          >
            <div
              style={{
                display: "flex",
                alignItems: "center",
                justifyContent: "space-between",
                gap: 14,
                fontFamily: FONTS.mono,
                fontSize: 11,
                fontWeight: 700,
                letterSpacing: 0.9,
                color: COLORS.sage,
                textTransform: "uppercase",
                whiteSpace: "nowrap",
              }}
            >
              <span style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
                <span
                  style={{
                    width: 6,
                    height: 6,
                    borderRadius: 99,
                    background: "#22C55E",
                    opacity: liveDotOpacity,
                  }}
                />
                AO VIVO · {activeScene.chapter}
              </span>
              <span style={{ fontVariantNumeric: "tabular-nums", color: COLORS.chalkMuted }}>
                {fmtTime(curSec)}/{fmtTime(timeline.total_seconds)}
              </span>
            </div>
            <div
              style={{
                fontFamily: FONTS.display,
                fontSize: 15.5,
                fontWeight: 700,
                color: COLORS.chalk,
                letterSpacing: -0.3,
                lineHeight: 1.2,
                whiteSpace: "nowrap",
                overflow: "hidden",
                textOverflow: "ellipsis",
              }}
            >
              {activeScene.title}
            </div>
          </div>
        ) : (
          <div />
        )}

        {/* Right/Center: Synchronized Accessible Technical Caption */}
        {activeCaption && (
          <div
            style={{
              flex: 1,
              display: "flex",
              justifyContent: isBookend ? "center" : "flex-end",
            }}
          >
            <div
              style={{
                background: "rgba(13, 27, 22, 0.92)",
                border: "1px solid rgba(134, 168, 150, 0.24)",
                color: COLORS.captionText,
                fontFamily: FONTS.body,
                fontSize: 20.5,
                fontWeight: 500,
                padding: "11px 24px",
                borderRadius: 10,
                textAlign: isBookend ? "center" : "left",
                lineHeight: 1.35,
                maxWidth: isBookend ? 1420 : 1440,
                boxShadow: SHADOWS.caption,
                letterSpacing: -0.1,
              }}
            >
              {activeCaption.text}
            </div>
          </div>
        )}
      </div>

      {/* ULTRA-THIN 3PX FOREST GREEN PROGRESS BAR */}
      <div
        style={{
          position: "absolute",
          bottom: 8,
          left: 26,
          right: 26,
          display: "flex",
          gap: 5,
          zIndex: 35,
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
                background: "rgba(244, 246, 243, 0.22)",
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

const SceneFade: React.FC<{
  durationInFrames: number;
  children: React.ReactNode;
}> = ({ durationInFrames, children }) => {
  const frame = useCurrentFrame();
  const fadeIn = interpolate(frame, [0, 8], [0, 1], { extrapolateRight: "clamp" });
  const fadeOut = interpolate(
    frame,
    [durationInFrames - 6, durationInFrames],
    [1, 0],
    { extrapolateLeft: "clamp" }
  );
  return <AbsoluteFill style={{ opacity: Math.min(fadeIn, fadeOut) }}>{children}</AbsoluteFill>;
};
