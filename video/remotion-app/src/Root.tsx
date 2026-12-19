import React from "react";
import { Composition } from "remotion";
import { CarZeroLoadVideo } from "./CarZeroLoadVideo";
import timeline from "../public/timeline.json";

export const RemotionRoot: React.FC = () => {
  return (
    <Composition
      id="CarZeroLoadPitch"
      component={CarZeroLoadVideo}
      durationInFrames={timeline.total_frames}
      fps={timeline.fps}
      width={timeline.width}
      height={timeline.height}
    />
  );
};
