import React from "react";
import { AbsoluteFill, Img, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { theme } from "./theme";

const C = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;

export const BgMesh: React.FC = () => {
  const f = useCurrentFrame();
  const d1 = Math.sin(f / 55) * 60, d2 = Math.cos(f / 70) * 50;
  return (
    <AbsoluteFill style={{ background: theme.colors.bg }}>
      <div style={{ position: "absolute", width: 1400, height: 1400, borderRadius: "50%", top: -700, left: -400 + d1, filter: "blur(60px)",
        background: `radial-gradient(circle, ${theme.colors.primary}38, transparent 62%)` }} />
      <div style={{ position: "absolute", width: 1200, height: 1200, borderRadius: "50%", bottom: -650, right: -300 - d2, filter: "blur(80px)",
        background: `radial-gradient(circle, ${theme.colors.accent}30, transparent 65%)` }} />
      <AbsoluteFill style={{ backgroundImage: "linear-gradient(rgba(255,255,255,.035) 1px,transparent 1px),linear-gradient(90deg,rgba(255,255,255,.035) 1px,transparent 1px)",
        backgroundSize: "80px 80px", backgroundPosition: `${f * 0.4}px ${f * 0.4}px`,
        maskImage: "radial-gradient(ellipse at center, black 30%, transparent 75%)" }} />
    </AbsoluteFill>
  );
};

export const Grade: React.FC = () => (
  <AbsoluteFill style={{ pointerEvents: "none" }}>
    <AbsoluteFill style={{ backgroundColor: theme.colors.accent, mixBlendMode: "soft-light", opacity: 0.18 }} />
    <AbsoluteFill style={{ background: "linear-gradient(180deg, rgba(0,0,0,0.15), transparent 25%, transparent 70%, rgba(0,0,0,0.35))" }} />
  </AbsoluteFill>
);

export const Grain: React.FC = () => {
  const f = useCurrentFrame();
  const noise = `url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='220' height='220'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.9' numOctaves='2'/%3E%3C/filter%3E%3Crect width='220' height='220' filter='url(%23n)' opacity='0.5'/%3E%3C/svg%3E")`;
  return <AbsoluteFill style={{ pointerEvents: "none", backgroundImage: noise, backgroundSize: "220px",
    backgroundPosition: `${(f * 7) % 220}px ${(f * 13) % 220}px`, opacity: 0.06, mixBlendMode: "overlay" }} />;
};

export const Vignette: React.FC = () => (
  <AbsoluteFill style={{ pointerEvents: "none", background: "radial-gradient(ellipse at center, transparent 55%, rgba(0,0,0,0.55) 100%)" }} />
);

// entrance: opacity + rise + scale; exit faster
export const In: React.FC<{ d?: number; out?: number; y?: number; children: React.ReactNode; style?: React.CSSProperties }> =
  ({ d = 0, out, y = 40, children, style }) => {
    const f = useCurrentFrame(); const { fps } = useVideoConfig();
    const p = spring({ frame: f - d, fps, config: theme.spring.smooth });
    const e = out === undefined ? 0 : interpolate(f, [out, out + 10], [0, 1], { ...C, easing: theme.ease.in });
    return <div style={{ opacity: p * (1 - e), transform: `translateY(${interpolate(p, [0, 1], [y, 0]) - e * 30}px) scale(${interpolate(p, [0, 1], [0.94, 1])})`, ...style }}>{children}</div>;
  };

export const Words: React.FC<{ text: string; d?: number; size: number; weight?: number; color?: string; hi?: string }> =
  ({ text, d = 0, size, weight = 800, color = theme.colors.text, hi }) => {
    const f = useCurrentFrame(); const { fps } = useVideoConfig();
    return (
      <div style={{ display: "flex", flexWrap: "wrap", gap: `0 ${Math.round(size * 0.26)}px`, fontSize: size, fontWeight: weight, lineHeight: 1.08, letterSpacing: -size * 0.02 }}>
        {text.split(" ").map((w, i) => {
          const p = spring({ frame: f - d - i * 3, fps, config: theme.spring.snappy });
          return <span key={i} style={{ display: "inline-block", opacity: p, color: hi && w.includes(hi) ? theme.colors.primary : color,
            transform: `translateY(${interpolate(p, [0, 1], [34, 0])}px)` }}>{w}</span>;
        })}
      </div>
    );
  };

// phone frame with screenshot; breathes while idle
export const Phone: React.FC<{ src: string; d?: number; w?: number; rot?: number; x?: number; y?: number; z?: number; glow?: boolean; out?: number }> =
  ({ src, d = 0, w = 400, rot = 0, x = 0, y = 0, z = 1, glow, out }) => {
    const f = useCurrentFrame(); const { fps } = useVideoConfig();
    const p = spring({ frame: f - d, fps, config: theme.spring.smooth });
    const e = out === undefined ? 0 : interpolate(f, [out, out + 10], [0, 1], { ...C, easing: theme.ease.in });
    const bob = Math.sin((f + d * 3) / 28) * 8;
    const h = w * 844 / 390;
    const kb = interpolate(f, [d, d + 240], [1, 1.035], { ...C, easing: theme.ease.inOut });
    return (
      <div style={{ position: "absolute", left: "50%", top: "50%", zIndex: z, width: w + 24, height: h + 24,
        opacity: p * (1 - e),
        transform: `translate(-50%,-50%) translate(${x}px, ${y + bob + interpolate(p, [0, 1], [120, 0]) + e * 60}px) rotate(${rot * p}deg) scale(${interpolate(p, [0, 1], [0.88, 1])})`,
        borderRadius: 56, padding: 12, background: "linear-gradient(145deg,#2b2733,#0f0d14)",
        boxShadow: `0 40px 90px rgba(0,0,0,.6), 0 0 0 2px rgba(255,255,255,.07)${glow ? `, 0 0 120px ${theme.colors.glow}` : ""}` }}>
        <div style={{ width: w, height: h, borderRadius: 44, overflow: "hidden", position: "relative" }}>
          <Img src={staticFile(src)} style={{ width: "100%", height: "100%", objectFit: "cover", transform: `scale(${kb})`, transformOrigin: "50% 20%" }} />
        </div>
      </div>
    );
  };

export const Pill: React.FC<{ children: React.ReactNode; color?: string; d?: number }> = ({ children, color = theme.colors.primary, d = 0 }) => (
  <In d={d} y={20}><span style={{ display: "inline-flex", alignItems: "center", gap: 10, padding: "10px 22px", borderRadius: 999,
    background: `${color}22`, border: `2px solid ${color}66`, color, fontSize: 26, fontWeight: 800, letterSpacing: 1 }}>{children}</span></In>
);

export const Subtitle: React.FC<{ text: string; dur: number }> = ({ text, dur }) => {
  const f = useCurrentFrame(); const { fps } = useVideoConfig();
  const p = spring({ frame: f - 6, fps, config: theme.spring.snappy });
  const e = interpolate(f, [dur - 10, dur], [0, 1], { ...C, easing: theme.ease.in });
  return (
    <AbsoluteFill style={{ justifyContent: "flex-end", alignItems: "center", paddingBottom: 54 }}>
      <div style={{ opacity: p * (1 - e), transform: `translateY(${interpolate(p, [0, 1], [16, 0])}px)`, maxWidth: 1760, textAlign: "center",
        background: "rgba(0,0,0,.62)", border: "1px solid rgba(255,255,255,.08)", borderRadius: 14, padding: "12px 28px",
        color: "#fff", fontSize: 32, fontWeight: 600, lineHeight: 1.3 }}>{text}</div>
    </AbsoluteFill>
  );
};
