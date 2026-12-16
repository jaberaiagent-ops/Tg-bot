import React from "react";
import { AbsoluteFill, Audio, Img, Sequence, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { theme, SCENES } from "./theme";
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
    <div style={{ display: "flex", gap: 16 }}><Pill d={34}>MINI APP</Pill><Pill d={40} color={T.green}>● COMING SOON</Pill></div>
  </AbsoluteFill>
);

const Counter: React.FC<{ to: number; d: number }> = ({ to, d }) => {
  const f = useCurrentFrame();
  const v = Math.round(interpolate(f, [d, d + 45], [0, to], { ...C, easing: theme.ease.out }));
  return <span style={{ fontVariantNumeric: "tabular-nums" }}>{v}</span>;
};

const LeftCopy: React.FC<{ tag: string; title: React.ReactNode; body: string; bullets: string[] }> = ({ tag, title, body, bullets }) => (
  <div style={{ position: "absolute", left: 130, top: 0, bottom: 0, width: 760, display: "flex", flexDirection: "column", justifyContent: "center", gap: 26 }}>
    <div><Pill d={2}>{tag}</Pill></div>
    <In d={8}>{title}</In>
    <In d={16}><div style={{ fontSize: 32, color: T.textDim, lineHeight: 1.4 }}>{body}</div></In>
    <div style={{ display: "flex", flexDirection: "column", gap: 14, marginTop: 6 }}>
      {bullets.map((b, i) => <In key={i} d={26 + i * 5} y={20}><div style={{ display: "flex", alignItems: "center", gap: 16, fontSize: 30, fontWeight: 600 }}>
        <span style={{ width: 34, height: 34, borderRadius: 10, background: `${T.green}26`, color: T.green, display: "grid", placeItems: "center", fontSize: 22 }}>✓</span>{b}</div></In>)}
    </div>
  </div>
);

const Agents: React.FC = () => (
  <AbsoluteFill>
    <LeftCopy tag="AGENT ID" title={<div style={{ fontSize: 104, fontWeight: 800, lineHeight: 1.02, letterSpacing: -2 }}><span style={{ color: T.primary }}><Counter to={20} d={10} /></span> Agent IDs<br />in one app</div>}
      body="Connect up to 20 Binance agentic wallets — scan once and work whenever you want."
      bullets={["Scan QR → auto sign-in", "Live BNB & USDT per wallet", "Disconnect any time"]} />
    <Phone src="qr.png" d={20} w={310} x={250} y={20} rot={-5} z={1} />
    <Phone src="agent.png" d={10} w={360} x={530} y={-10} rot={3} z={2} glow />
  </AbsoluteFill>
);

const Transfer: React.FC = () => (
  <AbsoluteFill>
    <LeftCopy tag="TRANSFER" title={<div style={{ fontSize: 88, fontWeight: 800, lineHeight: 1.04, letterSpacing: -2 }}>Send <span style={{ color: T.primary }}>BNB</span> & USDT<br />in one tap</div>}
      body="Move funds between your wallets or to any 0x address or .ai name — no phone confirmation."
      bullets={["25% · 50% · 75% · All", "Pay to a .ai name", "Check-before-send screen"]} />
    <Phone src="transfer.png" d={10} w={350} x={260} y={-10} rot={-4} z={1} />
    <Phone src="transfer2.png" d={22} w={350} x={570} y={10} rot={4} z={2} glow />
  </AbsoluteFill>
);

const Mint: React.FC = () => {
  const f = useCurrentFrame(); const { fps } = useVideoConfig();
  const p = spring({ frame: f - 150, fps, config: theme.spring.bouncy });
  return (
    <AbsoluteFill>
      <div style={{ position: "absolute", top: 70, width: "100%", display: "flex", flexDirection: "column", alignItems: "center", gap: 14 }}>
        <Pill d={2}>MINT + SELL</Pill>
        <Words text="One tap. Instant reward." d={8} size={78} hi="reward" />
      </div>
      <Phone src="offers.png" d={20} w={270} x={-450} y={95} rot={-6} z={1} />
      <Phone src="live.png" d={34} w={290} x={0} y={80} z={3} glow />
      <Phone src="result.png" d={48} w={270} x={450} y={95} rot={6} z={2} />
      <div style={{ position: "absolute", left: "calc(50% + 250px)", top: 300, zIndex: 5, transform: `translateX(-50%) rotate(-5deg) scale(${p})`, opacity: p,
        background: T.green, color: "#fff", fontWeight: 800, fontSize: 44, padding: "14px 34px", borderRadius: 18, boxShadow: `0 20px 60px ${T.green}66` }}>+$3.80 reward</div>
    </AbsoluteFill>
  );
};

const Lang: React.FC = () => (
  <AbsoluteFill>
    <div style={{ position: "absolute", top: 70, width: "100%", display: "flex", flexDirection: "column", alignItems: "center", gap: 14 }}>
      <Pill d={2}>BALANCE · 3 LANGUAGES</Pill>
      <Words text="Bangla · 中文 · English" d={8} size={78} />
    </div>
    <Phone src="home_bn.png" d={16} w={270} x={-420} y={95} rot={-6} z={1} />
    <Phone src="home_zh.png" d={24} w={270} x={0} y={85} z={3} glow />
    <Phone src="balance.png" d={32} w={270} x={420} y={95} rot={6} z={2} />
  </AbsoluteFill>
);

const Outro: React.FC = () => (
  <AbsoluteFill style={{ alignItems: "center", justifyContent: "center", flexDirection: "column", gap: 30 }}>
    <Rays d={4} />
    <Logo size={190} d={2} />
    <Words text="COMING SOON" d={14} size={140} hi="SOON" />
    <In d={30}><div style={{ display: "flex", alignItems: "center", gap: 18, fontSize: 34, fontWeight: 600, color: T.textDim }}>
      <Img src={staticFile("army.jpg")} style={{ width: 64, height: 64, borderRadius: 16 }} />Join Vondo Army · t.me/VondoArmy</div></In>
  </AbsoluteFill>
);

const MAP: Record<string, React.FC> = { intro: Intro, agents: Agents, transfer: Transfer, mint: Mint, lang: Lang, outro: Outro };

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
        return (
          <Sequence key={s.id} from={s.from * fps} durationInFrames={s.dur * fps}>
            <SceneOut dur={s.dur * fps}><S /></SceneOut>
            <Subtitle text={s.sub} dur={s.dur * fps} />
            {s.from > 0 && <Flash />}
          </Sequence>
        );
      })}
      <Audio src={staticFile("sfx/bed.wav")} volume={0.55} />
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
