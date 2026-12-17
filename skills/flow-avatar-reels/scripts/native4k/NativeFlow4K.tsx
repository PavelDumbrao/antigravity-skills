import React from "react";
import {
  AbsoluteFill,
  Easing,
  OffthreadVideo,
  Sequence,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { CAPTIONS_NATIVE_FLOW_4K as CAPTIONS } from "./data/captions_native_flow_4k";

const FPS = 24;
const EASE_OUT = Easing.bezier(0.22, 1, 0.36, 1);
const EASE_IN = Easing.bezier(0.64, 0, 0.78, 0);
const EASE_IN_OUT = Easing.bezier(0.65, 0, 0.35, 1);

const f = (sec: number) => Math.round(sec * FPS);

function getCameraScale(frame: number): number {
  const s = frame / FPS;
  const clamp = { extrapolateLeft: "clamp" as const, extrapolateRight: "clamp" as const };
  // Shot 1 (CAM1): 0.00 - 11.875s
  if (s < 11.875) return interpolate(s, [0.0, 11.875], [1.0, 1.035], { easing: EASE_IN_OUT, ...clamp });
  // Shot 2 (CAM2): 11.875 - 24.25s
  if (s < 24.25) return interpolate(s, [11.875, 24.25], [1.0, 1.038], { easing: EASE_IN_OUT, ...clamp });
  // Shot 3 (CAM3 tight close-up): 24.25 - 38.625s
  if (s < 38.625) return interpolate(s, [24.25, 38.625], [1.0, 1.032], { easing: EASE_IN_OUT, ...clamp });
  // Shot 4 (CAM1 return): 38.625 - 53.625s
  return interpolate(s, [38.625, 53.625], [1.0, 1.038], { easing: EASE_IN_OUT, ...clamp });
}

interface BrollCut {
  src: string;
  startSec: number;
  endSec: number;
  scaleFrom: number;
  scaleTo: number;
}

const BROLLS: BrollCut[] = [
  { src: "media/broll1_laptop_4k.mp4", startSec: 4.3, endSec: 7.7, scaleFrom: 1.05, scaleTo: 1.0 },
  { src: "media/broll2_blueprint_4k.mp4", startSec: 18.6, endSec: 22.2, scaleFrom: 1.0, scaleTo: 1.05 },
  { src: "media/broll3_deploy_4k.mp4", startSec: 34.4, endSec: 37.8, scaleFrom: 1.04, scaleTo: 1.0 },
];

const BrollLayer: React.FC<{ cut: BrollCut }> = ({ cut }) => {
  const frame = useCurrentFrame();
  const dur = f(cut.endSec - cut.startSec);
  const fade = 3;

  const opacityIn = interpolate(frame, [0, fade], [0, 1], {
    easing: EASE_OUT,
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const opacityOut = interpolate(frame, [Math.max(fade, dur - fade), dur], [1, 0], {
    easing: EASE_IN,
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const opacity = Math.min(opacityIn, opacityOut);

  const zoom = interpolate(frame, [0, Math.max(1, dur)], [cut.scaleFrom, cut.scaleTo], {
    easing: EASE_IN_OUT,
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  return (
    <AbsoluteFill style={{ opacity, backgroundColor: "#000", overflow: "hidden" }}>
      <OffthreadVideo
        src={staticFile(cut.src)}
        muted
        style={{
          width: "100%",
          height: "100%",
          objectFit: "cover",
          transform: `scale(${zoom})`,
          transformOrigin: "center center",
        }}
      />
      <div
        style={{
          position: "absolute",
          inset: 0,
          background:
            "linear-gradient(180deg, rgba(0,0,0,0.20) 0%, transparent 25%, transparent 55%, rgba(0,0,0,0.68) 100%)",
          pointerEvents: "none",
        }}
      />
    </AbsoluteFill>
  );
};

const HeadlineBanner: React.FC<{
  lines: string[];
  top: number;
  fontSize: number;
  durationSec: number;
}> = ({ lines, top, fontSize, durationSec }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const totalF = f(durationSec);

  const pop = spring({
    frame,
    fps,
    config: { damping: 16, stiffness: 210, mass: 0.75 },
  });
  const exit = interpolate(frame, [Math.max(1, totalF - 6), totalF], [1, 0], {
    easing: EASE_IN,
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  const scale = interpolate(pop, [0, 1], [0.88, 1], {
    easing: EASE_OUT,
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const y = interpolate(pop, [0, 1], [24, 0], {
    easing: EASE_OUT,
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  return (
    <div
      style={{
        position: "absolute",
        top,
        left: 24,
        right: 24,
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
        gap: 6,
        opacity: Math.min(pop, exit),
        transform: `translate3d(0, ${y}px, 0) scale(${scale})`,
        pointerEvents: "none",
      }}
    >
      {lines.map((line, i) => (
        <div
          key={i}
          style={{
            fontFamily: "'Unbounded', 'Montserrat', sans-serif",
            fontWeight: 900,
            fontSize,
            lineHeight: 0.96,
            letterSpacing: "-0.02em",
            textAlign: "center",
            background: "linear-gradient(180deg, #FFF3B0 0%, #FFE14D 45%, #F59E0B 100%)",
            WebkitBackgroundClip: "text",
            WebkitTextFillColor: "transparent",
            filter: "drop-shadow(0 12px 26px rgba(0, 0, 0, 0.85))",
          }}
        >
          {line}
        </div>
      ))}
    </div>
  );
};

const StepStripOverlay: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const sec = 28.4 + frame / FPS;
  const totalF = f(4.8);
  const steps = [
    { num: "01", title: "Архитектура", at: 28.61 },
    { num: "02", title: "Сценарии", at: 29.34 },
    { num: "03", title: "Проверки", at: 31.52 },
  ];

  const enter = spring({ frame, fps, config: { damping: 18, stiffness: 230, mass: 0.7 } });
  const exit = interpolate(frame, [Math.max(1, totalF - 6), totalF], [1, 0], {
    easing: EASE_IN,
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const y = interpolate(enter, [0, 1], [-18, 0], { easing: EASE_OUT, extrapolateLeft: "clamp", extrapolateRight: "clamp" });

  return (
    <div
      style={{
        position: "absolute",
        top: 130,
        left: 36,
        right: 36,
        display: "flex",
        justifyContent: "center",
        opacity: Math.min(enter, exit),
        transform: `translate3d(0, ${y}px, 0)`,
        pointerEvents: "none",
      }}
    >
      <div
        style={{
          display: "flex",
          alignItems: "center",
          gap: 10,
          padding: "12px 16px",
          borderRadius: 20,
          backgroundColor: "rgba(10, 12, 18, 0.78)",
          border: "1px solid rgba(255, 255, 255, 0.16)",
          boxShadow: "0 14px 36px rgba(0, 0, 0, 0.52)",
        }}
      >
        {steps.map((st) => {
          const active = sec >= st.at;
          return (
            <div
              key={st.num}
              style={{
                display: "flex",
                alignItems: "center",
                gap: 8,
                padding: "8px 14px",
                borderRadius: 12,
                backgroundColor: active ? "rgba(255, 225, 77, 0.18)" : "rgba(255, 255, 255, 0.05)",
                border: active ? "1px solid rgba(255, 225, 77, 0.75)" : "1px solid rgba(255, 255, 255, 0.08)",
              }}
            >
              <span style={{ fontFamily: "'Montserrat', sans-serif", fontWeight: 900, fontSize: 21, color: active ? "#FFE14D" : "#71717A" }}>
                {st.num}
              </span>
              <span style={{ fontFamily: "'Montserrat', sans-serif", fontWeight: 800, fontSize: 22, color: active ? "#FFFFFF" : "#A1A1AA" }}>
                {st.title}
              </span>
            </div>
          );
        })}
      </div>
    </div>
  );
};

const KaraokeCaptions: React.FC = () => {
  const frame = useCurrentFrame();
  const sec = frame / FPS;
  const cue = CAPTIONS.find((c) => sec >= c.startSec && sec < c.endSec);
  if (!cue) return null;

  const cueStartF = f(cue.startSec);
  const pop = spring({
    frame: Math.max(0, frame - cueStartF),
    fps: FPS,
    config: { damping: 18, stiffness: 260, mass: 0.6 },
  });
  const scale = interpolate(pop, [0, 1], [0.96, 1], { easing: EASE_OUT, extrapolateLeft: "clamp", extrapolateRight: "clamp" });

  return (
    <div
      style={{
        position: "absolute",
        top: 1255,
        left: 56,
        right: 56,
        display: "flex",
        justifyContent: "center",
        pointerEvents: "none",
        transform: `scale(${scale})`,
      }}
    >
      <div style={{ display: "flex", flexWrap: "wrap", justifyContent: "center", alignItems: "center", gap: "8px 16px" }}>
        {cue.words.map((w, i) => {
          const isActive = i === cue.activeIndex;
          return (
            <span
              key={`${i}-${w}`}
              style={{
                fontFamily: "'Montserrat', sans-serif",
                fontWeight: 900,
                fontSize: 56,
                lineHeight: 1.12,
                color: isActive ? "#FFE14D" : "#FFFFFF",
                WebkitTextStroke: "10px #090A0F",
                paintOrder: "stroke fill",
                textShadow: "0 6px 20px rgba(0, 0, 0, 0.85)",
                transform: isActive ? "scale(1.06)" : "scale(1)",
                display: "inline-block",
              }}
            >
              {w}
            </span>
          );
        })}
      </div>
    </div>
  );
};

export const NativeFlow4K: React.FC = () => {
  const frame = useCurrentFrame();
  const camScale = getCameraScale(frame);

  return (
    <AbsoluteFill style={{ backgroundColor: "#000000", overflow: "hidden" }}>
      <AbsoluteFill
        style={{
          transform: `scale(${camScale})`,
          transformOrigin: "50% 24%",
        }}
      >
        <OffthreadVideo
          src={staticFile("media/pavel_native_flow_4k.mp4")}
          muted
          style={{ width: "100%", height: "100%", objectFit: "cover" }}
        />
      </AbsoluteFill>

      <Sequence from={f(0.1)} durationInFrames={f(2.25)}>
        <HeadlineBanner lines={["ВАЙБ-КОДИНГ"]} top={172} fontSize={94} durationSec={2.25} />
      </Sequence>

      <Sequence from={f(41.55)} durationInFrames={f(1.9)}>
        <HeadlineBanner lines={["ПРОДАКТ"]} top={172} fontSize={132} durationSec={1.9} />
      </Sequence>

      {BROLLS.map((cut) => (
        <Sequence key={cut.src} from={f(cut.startSec)} durationInFrames={f(cut.endSec - cut.startSec)}>
          <BrollLayer cut={cut} />
        </Sequence>
      ))}

      <Sequence from={f(28.4)} durationInFrames={f(4.8)}>
        <StepStripOverlay />
      </Sequence>

      <div
        style={{
          position: "absolute",
          left: 0,
          right: 0,
          bottom: 0,
          height: 520,
          background: "linear-gradient(180deg, transparent 0%, rgba(0,0,0,0.45) 55%, rgba(0,0,0,0.72) 100%)",
          pointerEvents: "none",
        }}
      />

      <KaraokeCaptions />
    </AbsoluteFill>
  );
};
