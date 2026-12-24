# Vondo Pay Vault — Bitget Wallet দিয়ে ডিপ্লয় করার নিয়ম (BNB Chain)

## কন্ট্রাক্ট কী করে
- যে ওয়ালেট দিয়ে ডিপ্লয় করবেন (আপনার Bitget ওয়ালেট) সেটাই **মালিক (owner)**।
- মালিক যেকোনো সময় সব USDT বের করে নিতে পারবেন: `ownerWithdraw`।
- বট শুধু **operator**। সে শুধু `payout` দিয়ে ইউজারের উইথড্র পাঠাতে পারে:
  - একবারে সর্বোচ্চ `maxPerPayout` (যেমন $20)
  - দিনে সর্বোচ্চ `dailyLimit`
  - একই উইথড্র আইডি দ্বিতীয়বার পেমেন্ট হয় না
- মালিক চাইলে যেকোনো সময় করতে পারবেন:
  - `setPaused(true)` দিয়ে পেমেন্ট বন্ধ
  - `setLimits` দিয়ে লিমিট বদল
  - `setOperator` দিয়ে বট বদল

## ধাপ
1. Bitget Wallet অ্যাপ খুলুন। নেটওয়ার্ক **BNB Chain** দিন, আর গ্যাসের জন্য একটু BNB রাখুন (~0.003 BNB)।
2. Bitget Wallet-এর ব্রাউজার (Discover / DApp) খুলে যান: `remix.ethereum.org`
3. নতুন ফাইল `VondoPayVault.sol` বানান, তাতে এই ফোল্ডারের একই নামের ফাইলের পুরো লেখা পেস্ট করুন।
4. **Solidity Compiler** অপশনে যান:
   - ভার্সন `0.8.24`
   - Advanced-এ EVM version `paris`, Optimization চালু (200)
   - তারপর **Compile** চাপুন।
5. **Deploy & Run** অপশনে যান:
   - Environment দিন **Injected Provider** (Bitget Wallet কানেক্ট হবে)।
   - Constructor-এর ৪টা ঘর পূরণ করুন:
     - `usdt_` = `0x55d398326f99059fF775485246999027B3197955` (BSC USDT)
     - `operator_` = `0xD0c74a490385b106FA1Bd7434d83Ae8237E910a1` (বটের গ্যাস ওয়ালেট)
     - `maxPerPayout_` = `20000000000000000000` (মানে $20)
     - `dailyLimit_` = দৈনিক সীমা, যেমন $300 = `300000000000000000000`
6. **Deploy** চাপুন, Bitget Wallet-এ কনফার্ম করুন। কন্ট্রাক্টের অ্যাড্রেসটা কপি করে আমাকে দিন।
7. ওই কন্ট্রাক্ট অ্যাড্রেসে USDT (BEP20) পাঠান। যত পাঠাবেন, তত পর্যন্ত বট অটো উইথড্র দিতে পারবে।
