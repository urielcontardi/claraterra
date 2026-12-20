import React from "react";
import { Composition } from "remotion";
import { CarZeroLoadVideo } from "./CarZeroLoadVideo";
import { CarZeroLoadPitchFinal } from "./PitchFinal";
import { CarZeroLoadPrototipoFinal } from "./PrototipoFinal";
import timelineLegacy from "../public/timeline.json";
import timelinePitch from "../public/timeline_pitch.json";
import timelinePrototipo from "../public/timeline_prototipo.json";

export const RemotionRoot: React.FC = () => {
  return (
    <>
      <Composition
        id="CarZeroLoadPitchFinal"
        component={CarZeroLoadPitchFinal}
        durationInFrames={timelinePitch.total_frames}
        fps={timelinePitch.fps}
        width={timelinePitch.width}
        height={timelinePitch.height}
        defaultProps={{ voiceEnabled: true }}
      />
      <Composition
        id="CarZeroLoadPrototipoFinal"
        component={CarZeroLoadPrototipoFinal}
        durationInFrames={timelinePrototipo.total_frames}
        fps={timelinePrototipo.fps}
        width={timelinePrototipo.width}
        height={timelinePrototipo.height}
        defaultProps={{ voiceEnabled: true }}
      />
      <Composition
        id="CarZeroLoadPitch"
        component={CarZeroLoadVideo}
        durationInFrames={timelineLegacy.total_frames}
        fps={timelineLegacy.fps}
        width={timelineLegacy.width}
        height={timelineLegacy.height}
      />
    </>
  );
};
