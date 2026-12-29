# Offers on other networks: what was measured (2026-12-29)

Owner's plan: users keep only BNB. Mint + Sell turns BNB into the coin of the offer's network (Relay, relay.link), mints, sells,
and turns the coin back into BNB in the same wallet. No other coin is shown to the user. Withdrawals and the payout wallet stay as they are.

## Agent wallet (previews with value 0, nothing was sent)
| network | answer |
|---|---|
| Ethereum 1, Base 8453, Optimism 10, Arbitrum 42161 | accepted, also the way back through Relay |
| Polygon 137 | accepted; its way back goes through Relay's router and is not proven |
| **X Layer 196** | **every call that would succeed is refused: 351803 "risk is too high ... blocked"**, even wrapping 0 OKB (4 wallets) |
| Monad, Linea, Mantle | the wallet has no address there (351721) |

So BNB must never leave for a network before a harmless preview there was accepted: the coin would sit in the wallet and the bot could not
move it. `wallet settings` says `abnormalTxnHandling: AutoReject`; it was not tried whether another setting changes this.

## Relay
- BNB -> native coin: one transaction, `depositNative` 0x49290c1c(depositor, id) to 0x4cd00e387622c35bddb9b4c962c136462338bc31 (same address on 1, 10, 56, 8453, 42161).
- About 2 s one way (their estimate); $10 costs about 0.8 % each way; `EXACT_OUTPUT` cost 3 % for the same amount, so ask with `EXACT_INPUT`.
- Status: GET /intents/status/v3?requestId= ; final are `success` and `refund`. Always send `refundTo` = the user's wallet.
- `/quote/v3` needs a key (free, 50 quotes a minute); `/quote/v2` works without one until 2027-02-23.
- Our own fee: `appFees` [{recipient, fee in basis points}]; it is paid by the user and collected as USDC. Not set: the owner decides.
