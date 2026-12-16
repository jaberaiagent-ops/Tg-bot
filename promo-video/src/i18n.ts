import { getInputProps } from "remotion";
export const LANG: string = (getInputProps() as any).lang || "bn";
type L = { vo: number[]; len: number[]; sub: string[]; tag?: string[]; title?: string[][]; steps?: string[][]; ui?: Record<string, string> };
// per scene order: intro, connect, transfer, mint, withdraw, lang, outro
const BN_EN_SUB = ["", "Keep 20 Agent IDs connected at once. Tap “Connect new wallet”, scan the QR — you're signed in automatically.",
  "From any wallet, send BNB or USDT to any wallet or .ai name. Choose the amount, check, confirm — done!",
  "Open a live offer and see your reward. Tap Start Mint + Sell, pick a wallet — the rest is automatic. Reward on finish, with fees and profit in full.",
  "Withdraw your balance anytime to any address or .ai name — and see every payment in History.", "Works in Bangla, Chinese and English.", ""];
export const I18N: Record<string, L> = {
  bn: { vo: [0.4, 0.3, 0.2, 0.2, 0.3, 0.2, 0.2], len: [2.95, 7.35, 9.41, 11.62, 6.1, 3.25, 3.85], sub: BN_EN_SUB },
  en: { vo: [0.4, 0.3, 0.3, 0.3, 0.3, 0.4, 0.3], len: [2.59, 6.75, 7.71, 10.95, 5.23, 2.29, 3.76],
    sub: ["", "Keep twenty Agent IDs connected at once. Tap “Connect new wallet”, scan the QR — and you're signed in automatically.",
      "From any wallet, send BNB or USDT to any wallet or .ai name. Choose the amount, check, confirm — done!",
      "Open a live offer and see your reward. Tap Start Mint and Sell, pick a wallet — the rest is automatic. Your reward lands the moment it's done — with every fee and your profit, in full.",
      "Withdraw your balance anytime, to any address or .ai name — and see every payment in History.", "Works in Bangla, Chinese and English.", ""] },
  zh: { vo: [0.4, 0.3, 0.2, 0.15, 0.3, 0.05, 0.3], len: [2.32, 5.9, 8.35, 12.12, 6.13, 3.93, 3.6],
    sub: ["", "现在可以同时连接二十个 Agent ID。点击“连接新钱包”，扫描二维码 —— 自动登录。",
      "从任意钱包，向任意钱包或 .ai 名称，发送 BNB 或 USDT。选择金额，检查，确认 —— 搞定！",
      "打开实时任务，看看能拿多少奖励。点击“开始铸造并卖出”，选择钱包 —— 剩下的全自动完成。任务完成立刻到账，手续费多少、赚了多少 —— 明细一清二楚。",
      "余额随时提现，可以提到任意地址或 .ai 名称。每一笔付款，都能在记录里查看。", "支持孟加拉语、中文和英文 —— 三种语言随心切换。", ""],
    tag: ["", "第 1 步 · AGENT ID", "第 2 步 · 转账", "第 3 步 · 任务", "第 4 步 · 余额", "语言", ""],
    title: [[], ["连接", "20 个 Agent ID"], ["发送 BNB 和 USDT", "只需几秒"], ["铸造 + 卖出", "一键完成"], ["余额", "随时提现"], ["বাংলা · 中文", "English"], []],
    steps: [[], ["点击“连接新钱包”", "在币安扫描二维码", "登录成功 — 钱包已添加"], ["选择钱包", "输入 0x… 或 .ai 名称", "点 25 · 50 · 75% 或 全部", "检查并确认", "转账完成"],
      ["打开实时任务", "查看奖励和剩余供应", "点击开始铸造并卖出", "选择钱包", "实时：排队 → 铸造 → 卖出", "奖励到账 + 完整明细"],
      ["打开余额", "提现", "地址或 .ai 名称", "点“全部”", "确认发送", "在记录中查看"], ["বাংলা", "中文", "English"], []],
    ui: { mini: "小程序", soon: "● 即将上线", big: "即将上线", army: "加入 Vondo Army · t.me/VondoArmy" } },
};
export const TX = I18N[LANG];
