import React from "react";
import { AbsoluteFill, Audio, Img, OffthreadVideo, Sequence, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { theme, SCENES as BASE, Step } from "./theme";
import { LANG, TX } from "./i18n";
import connectZ from "../public/rec/connect_zh.json";
import transferZ from "../public/rec/transfer_zh.json";
import mintZ from "../public/rec/mint_zh.json";
import withdrawZ from "../public/rec/withdraw_zh.json";
import langZ from "../public/rec/lang_zh.json";
const ZH = LANG === "zh";
const SCENES = BASE.map((s: any, i: number) => ({ ...s, vo: TX.vo[i], sub: TX.sub[i], vlen: TX.len[i], clip: s.clip ? s.clip + (ZH ? "_zh" : "") : undefined,
  tag: TX.tag?.[i] || s.tag, title: TX.title?.[i]?.length ? TX.title[i] : s.title, steps: s.steps ? s.steps.map((st: any, k: number) => [st[0], TX.steps?.[i]?.[k] || st[1]]) : undefined }));
import connectEv from "../public/rec/connect.json";
import transferEv from "../public/rec/transfer.json";
import mintEv from "../public/rec/mint.json";
import withdrawEv from "../public/rec/withdraw.json";
import langEv from "../public/rec/lang.json";

import { BgMesh, Grade, Grain, Vignette, In, Words, Phone, Pill, Subtitle } from "./kit";

const C = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
const T = theme.colors;

const Logo: React.FC<{ size: number; d?: number }> = ({ size, d = 0 }) => {
  const f = useCurrentFrame(); const { fps } = useVideoConfig();
  const p = spring({ frame: f - d, fps, config: theme.spring.bouncy });
  return (
    <div style={{ width: size, height: size, borderRadius: size * 0.26, background: "#fff", display: "grid", placeItems: "center",
      transform: `scale(${p}) rotate(${interpolate(p, [0, 1], [-25, 0])}deg)`, opacity: Math.min(1, p * 1.5),
      boxShadow: `0 0 ${80 + Math.sin(f / 15) * 20}px ${T.glow}` }}>
      <Img src={staticFile("vlogo.png")} style={{ width: size * 0.78 }} />
    </div>
  );
};

const Rays: React.FC<{ d: number }> = ({ d }) => {
  const f = useCurrentFrame(); const { fps } = useVideoConfig();
  return (
    <div style={{ position: "absolute", left: "50%", top: "50%" }}>
      {Array.from({ length: 12 }).map((_, i) => {
        const p = spring({ frame: f - d - i * 2, fps, config: theme.spring.snappy });
        return <div key={i} style={{ position: "absolute", width: 4, height: 160 * p, background: `linear-gradient(${T.primary},transparent)`,
          opacity: 0.5 * (1 - interpolate(f, [d + 30, d + 60], [0, 1], C)), transformOrigin: "50% 0",
          transform: `rotate(${i * 30 + f * 0.3}deg) translateY(${150 + 40 * p}px)` }} />;
      })}
    </div>
  );
};

const Intro: React.FC = () => (
  <AbsoluteFill style={{ alignItems: "center", justifyContent: "center", flexDirection: "column", gap: 34 }}>
    <Rays d={6} />
    <Logo size={220} d={4} />
    <Words text="VONDO PAY" d={18} size={130} />
    <div style={{ display: "flex", gap: 16 }}><Pill d={34}>{TX.ui?.mini || "MINI APP"}</Pill><Pill d={40} color={T.green}>{TX.ui?.soon || "● COMING SOON"}</Pill></div>
  </AbsoluteFill>
);

const EV: Record<string, { t: number; y: number }[]> = { connect_zh: connectZ, transfer_zh: transferZ, mint_zh: mintZ, withdraw_zh: withdrawZ, lang_zh: langZ, connect: connectEv, transfer: transferEv, mint: mintEv, withdraw: withdrawEv, lang: langEv };

// big phone with a camera that zooms in and follows each tap
const LivePhone: React.FC<{ clip: string; rate: number; x: number; dur: number }> = ({ clip, rate, x, dur }) => {
  const f = useCurrentFrame(); const { fps } = useVideoConfig(); const t = f / fps;
  const p = spring({ frame: f, fps, config: theme.spring.smooth });
  const h = 1000, w = h * 390 / 844;
  const z = interpolate(f, [8, 30], [1, 1.5], { ...C, easing: theme.ease.inOut }) - interpolate(f, [dur - 22, dur - 4], [0, 0.5], { ...C, easing: theme.ease.inOut });
  // ignore bottom-bar taps (they made the camera dive down and jump back up)
  const ev0 = EV[clip].filter((e) => e.y < 770);
  const ev = ev0.length ? ev0 : EV[clip];
  const target = (tt: number) => { let y = ev[0].y; for (const e of ev) if (tt >= e.t / rate - 0.2) y = e.y; return y; };
  // smooth, slow camera: critically-damped follow of the target
  let fy = target(0), vy = 0; const dt = 1 / fps, k = 9;
  for (let i = 0; i <= f; i++) { const a = k * k * (target(i * dt) - fy) - 2 * k * vy; vy += a * dt; fy += vy * dt; }
  const off = (fy / 844 - 0.5) * h * z;
  const L = Math.max(0, (h * z - 1080) / 2 + 40);
  const ty = Math.max(-L, Math.min(L, -off));
  return (
    <div style={{ position: "absolute", left: "50%", top: "50%", zIndex: 3, width: w + 24, height: h + 24, opacity: p,
      transform: `translate(-50%,-50%) translate(${x}px, ${ty + interpolate(p, [0, 1], [160, 0]) + Math.sin(f / 30) * 4}px) scale(${z * interpolate(p, [0, 1], [0.9, 1])})`,
      borderRadius: 60, padding: 12, background: "linear-gradient(145deg,#2b2733,#0f0d14)",
      boxShadow: `0 40px 90px rgba(0,0,0,.6), 0 0 0 2px rgba(255,255,255,.07), 0 0 140px ${T.glow}` }}>
      <div style={{ width: w, height: h, borderRadius: 48, overflow: "hidden", background: "#000" }}>
        <OffthreadVideo src={staticFile(`rec/${clip}.mp4`)} playbackRate={rate} muted style={{ width: "100%", height: "100%" }} />
      </div>
    </div>
  );
};

const Steps: React.FC<{ steps: readonly Step[] }> = ({ steps }) => {
  const f = useCurrentFrame(); const { fps } = useVideoConfig(); const t = f / fps;
  let cur = -1; steps.forEach((s, i) => { if (t >= s[0]) cur = i; });
  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 10, marginTop: 6 }}>
      {steps.map((s, i) => {
        const on = i === cur, done = i < cur;
        const k = spring({ frame: f - s[0] * fps, fps, config: theme.spring.snappy });
        return <In key={i} d={14 + i * 4} y={18}><div style={{ display: "flex", alignItems: "center", gap: 16, fontSize: 25, fontWeight: on ? 800 : 600,
          color: on ? T.text : done ? T.textDim : "rgba(246,245,248,.38)", transform: `translateX(${on ? 14 * k : 0}px)` }}>
          <span style={{ width: 32, height: 32, borderRadius: 9, display: "grid", placeItems: "center", fontSize: 20, fontWeight: 800,
            background: on ? T.primary : done ? `${T.green}26` : "rgba(255,255,255,.06)", color: on ? "#fff" : done ? T.green : T.textDim,
            boxShadow: on ? `0 0 ${24 + 10 * Math.sin(f / 6)}px ${T.glow}` : "none" }}>{done ? "✓" : i + 1}</span>{s[1]}</div></In>;
      })}
    </div>
  );
};

// voice clip lengths (s) — words light up in sync with the voice
const VOLEN: Record<string, number> = { connect: 7.35, transfer: 9.41, mint: 11.62, withdraw: 6.1, lang: 3.25 };
const Karaoke: React.FC<{ text: string; start: number; len: number }> = ({ text, start, len }) => {
  const f = useCurrentFrame(); const { fps } = useVideoConfig();
  const words = ZH ? Array.from(text) : text.split(" ");
  const W = (w: string) => ZH ? 1 : w.length + 2;
  const total = words.reduce((a, w) => a + W(w), 0);
  const t = f / fps - start; let acc = 0;
  return (
    <div style={{ marginTop: 14, paddingLeft: 16, borderLeft: `3px solid ${T.primary}`, fontSize: 23, lineHeight: 1.5, maxWidth: 530, fontWeight: 600 }}>
      {words.map((w, i) => {
        const a = (acc / total) * len; acc += W(w);
        const on = t >= a, cur = on && t < (acc / total) * len;
        return <span key={i} style={{ color: cur ? "#fff" : on ? "#ff4d55" : "rgba(246,245,248,.35)",
          textShadow: cur ? `0 0 18px ${T.glow}` : "none" }}>{w}{ZH ? "" : " "}</span>;
      })}
    </div>
  );
};

type Sc = { vo: number; sub: string; dur: number; tag: string; title: readonly string[]; steps: readonly Step[]; clip: string; rate: number; side: string; id: string };
const Demo: React.FC<{ s: Sc }> = ({ s }) => {
  const f = useCurrentFrame(); const { fps } = useVideoConfig();
  const R = s.side === "R";
  const rp = spring({ frame: f - 12.6 * fps, fps, config: theme.spring.bouncy });
  return (
    <AbsoluteFill>
      <div style={{ position: "absolute", [R ? "left" : "right"]: 110, top: 0, bottom: 90, width: 560, display: "flex", flexDirection: "column", justifyContent: "center", gap: 22 } as React.CSSProperties}>
        <div><Pill d={2}>{s.tag}</Pill></div>
        <In d={6}><div style={{ fontSize: 64, fontWeight: 800, lineHeight: 1.04, letterSpacing: -2 }}>{s.title[0]}<br /><span style={{ color: T.primary }}>{s.title[1]}</span></div></In>
        <Steps steps={s.steps} />
        <In d={30} y={14}><Karaoke text={s.sub} start={s.vo} len={(s as any).vlen} /></In>
      </div>
      <LivePhone clip={s.clip} rate={s.rate} x={R ? 300 : -300} dur={Math.round((s as any).dur * fps)} />
      {s.id === "mint" && <div style={{ position: "absolute", left: "calc(50% + 720px)", top: 250, zIndex: 5, transform: `translateX(-50%) rotate(6deg) scale(${rp})`, opacity: Math.min(1, rp),
        background: T.green, color: "#fff", fontWeight: 800, fontSize: 40, padding: "12px 28px", borderRadius: 18, boxShadow: `0 20px 60px ${T.green}66` }}>+$3.80</div>}
    </AbsoluteFill>
  );
};

const Outro: React.FC = () => (
  <AbsoluteFill style={{ alignItems: "center", justifyContent: "center", flexDirection: "column", gap: 30 }}>
    <Rays d={4} />
    <Logo size={190} d={2} />
    {ZH ? <Words text={TX.ui!.big} d={14} size={140} hi={TX.ui!.big} /> : <Words text="COMING SOON" d={14} size={140} hi="SOON" />}
    <In d={30}><div style={{ display: "flex", alignItems: "center", gap: 18, fontSize: 34, fontWeight: 600, color: T.textDim }}>
      <Img src={staticFile("army.jpg")} style={{ width: 64, height: 64, borderRadius: 16 }} />{TX.ui?.army || "Join Vondo Army · t.me/VondoArmy"}</div></In>
  </AbsoluteFill>
);

const MAP: Record<string, React.FC> = { intro: Intro, outro: Outro };

// quick flash between scenes
const Flash: React.FC = () => {
  const f = useCurrentFrame();
  const o = interpolate(f, [0, 4, 12], [0, 0.35, 0], C);
  return <AbsoluteFill style={{ background: T.primary, opacity: o, mixBlendMode: "screen" }} />;
};

export const Main: React.FC = () => {
  const { fps } = useVideoConfig();
  return (
    <AbsoluteFill style={{ fontFamily: theme.font, color: T.text }}>
      <BgMesh />
      {SCENES.map((s) => {
        const S = MAP[s.id];
        const body = S ? <S /> : <Demo s={s as unknown as Sc} />;
        return (
          <Sequence key={s.id} from={Math.round(s.from * fps)} durationInFrames={Math.round(s.dur * fps)}>
            <SceneOut dur={s.dur * fps}>{body}</SceneOut>
            {s.from > 0 && <Flash />}
          </Sequence>
        );
      })}
      
      <Grade />
      <Grain />
      <Vignette />
    </AbsoluteFill>
  );
};

// every scene exits fast (zoom + fade) in its last 10 frames
const SceneOut: React.FC<{ dur: number; children: React.ReactNode }> = ({ dur, children }) => {
  const f = useCurrentFrame();
  const e = interpolate(f, [dur - 10, dur], [0, 1], { ...C, easing: theme.ease.in });
  return <AbsoluteFill style={{ opacity: 1 - e, transform: `scale(${1 + e * 0.06})`, filter: `blur(${e * 8}px)` }}>{children}</AbsoluteFill>;
};
