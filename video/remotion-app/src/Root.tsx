import React from "react";
import { Composition } from "remotion";
import { ClaraterraPitchFinal } from "./PitchFinal";
import { ClaraterraPrototipoFinal } from "./PrototipoFinal";
import timelinePitch from "../public/timeline_pitch.json";
import timelinePrototipo from "../public/timeline_prototipo.json";

export const RemotionRoot: React.FC = () => {
  return (
    <>
      <Composition
        id="ClaraterraPitchFinal"
        component={ClaraterraPitchFinal}
        durationInFrames={timelinePitch.total_frames}
        fps={timelinePitch.fps}
        width={timelinePitch.width}
        height={timelinePitch.height}
        defaultProps={{ voiceEnabled: true }}
      />
      <Composition
        id="ClaraterraPrototipoFinal"
        component={ClaraterraPrototipoFinal}
        durationInFrames={timelinePrototipo.total_frames}
        fps={timelinePrototipo.fps}
        width={timelinePrototipo.width}
        height={timelinePrototipo.height}
        defaultProps={{ voiceEnabled: true }}
      />
    </>
  );
};
