import { Easing } from "remotion";
import { continueRender, delayRender, staticFile } from "remotion";
const fontFamily = "Sora";
if (typeof window !== "undefined" && !(window as any).__sora) {
  (window as any).__sora = true;
  const h = delayRender("font");
  Promise.all(["400", "600", "800"].map((w) => new FontFace("Sora", `url(${staticFile(`sora${w}.woff2`)})`, { weight: w }).load().then((f) => (document as any).fonts.add(f))))
    .then(() => continueRender(h)).catch(() => continueRender(h));
}

export const theme = {
  colors: {
    bg: "#09080d",
    bgAlt: "#14111c",
    primary: "#e3202a", // hero red — one element per frame
    accent: "#7c3aed",
    green: "#16c060",
    text: "#f6f5f8",
    textDim: "#a3a0ad",
    glow: "rgba(227,32,42,0.45)",
  },
  font: fontFamily,
  ease: {
    out: Easing.bezier(0.16, 1, 0.3, 1),
    inOut: Easing.bezier(0.83, 0, 0.17, 1),
    in: Easing.bezier(0.7, 0, 0.84, 0),
  },
  spring: {
    snappy: { damping: 14, stiffness: 160, mass: 0.6 },
    smooth: { damping: 20, stiffness: 90, mass: 1 },
    bouncy: { damping: 11, stiffness: 170, mass: 0.7 },
  },
} as const;

// scene table (seconds) — single source for timing and subtitles
export type Step = [number, string];
export const SCENES = [
  { id: "intro", from: 0, dur: 4, vo: 0.4, sub: "The Vondo Pay mini app is coming soon!" },
  { id: "connect", from: 4, dur: 8.5, vo: 0.3, sub: "Keep 20 Agent IDs connected at once. Tap “Connect new wallet”, scan the QR — you're signed in automatically.",
    clip: "connect", rate: 1.0, side: "R", tag: "STEP 1 · AGENT ID", title: ["Connect", "20 Agent IDs"],
    steps: [[2.5, "Tap “Connect a new wallet”"], [3.1, "Scan the QR in Binance"], [5.6, "Signed in — wallet added"]] as Step[] },
  { id: "transfer", from: 12.5, dur: 11.5, vo: 0.2, sub: "From any wallet, send BNB or USDT to any wallet or .ai name. Choose the amount, check, confirm — done!",
    clip: "transfer", rate: 1.1, side: "L", tag: "STEP 2 · TRANSFER", title: ["Send BNB & USDT", "in seconds"],
    steps: [[1.7, "Pick a wallet"], [3.1, "Type 0x… or a .ai name"], [5.0, "Tap 25 · 50 · 75% or All"], [6.5, "Check & confirm"], [9.1, "Transfer complete"]] as Step[] },
  { id: "mint", from: 24, dur: 16, vo: 0.2, sub: "Open a live offer and see your reward. Tap Start Mint + Sell, pick a wallet — the rest is automatic. Reward on finish, with fees and profit in full.",
    clip: "mint", rate: 1.14, side: "R", tag: "STEP 3 · TASK", title: ["Mint + Sell", "in one tap"],
    steps: [[2.3, "Open a live offer"], [3.1, "See reward & supply left"], [5.0, "Tap Start Mint + Sell"], [6.6, "Pick a wallet"], [7.0, "Live: queue → mint → sell"], [12.5, "Reward added + full receipt"]] as Step[] },
  { id: "withdraw", from: 40, dur: 12, vo: 0.3, sub: "Withdraw your balance anytime to any address or .ai name — and see every payment in History.",
    clip: "withdraw", rate: 1.2, side: "L", tag: "STEP 4 · BALANCE", title: ["Withdraw", "anytime"],
    steps: [[0.8, "Open Balance"], [2.1, "Withdraw"], [3.3, "Address or .ai name"], [4.7, "Tap All"], [7.9, "Confirm — send"], [11.0, "Track it in History"]] as Step[] },
  { id: "lang", from: 52, dur: 6, vo: 0.2, sub: "Works in Bangla, Chinese and English.",
    clip: "lang", rate: 1.37, side: "R", tag: "LANGUAGE", title: ["Bangla · 中文", "English"],
    steps: [[1.9, "বাংলা"], [3.5, "中文"], [5.1, "English"]] as Step[] },
  { id: "outro", from: 58, dur: 5, vo: 0.2, sub: "Vondo Pay — coming very soon. Join the Vondo Army!" },
] as const;
