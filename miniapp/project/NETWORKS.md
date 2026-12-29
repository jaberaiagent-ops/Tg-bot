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

## How it is built (2026-12-29)
- `bot/nets.py` the four networks: nodes, explorer, exchanges, dollars, gas, prices; `nets_ok.json` = the offers the owner said yes to.
- `bot/relay.py` the change there and back. Table `relay_moves`, states out, there, back, done, void. A loop in the bot brings home whatever is left
  over after a stop, a failed mint or a refund; it waits while the order works or its tokens are unsold. The API key goes to `/opt/data/relay.key` on the server.
- `bot/foreign.py` an offer has two files: the usual engine counting in ETH, and its face counting in BNB, which is what everything else asks.
- Measured there and back for 0.12 BNB: Ethereum 1.26 %, Optimism 1.16 %, Base 1.16 %, Arbitrum 1.18 %, plus the network's gas.
- Not proven with real money yet: before the first offer of a network opens, one small real task in a test wallet.
- X Layer is left out as long as the wallet refuses it. `abnormalTxnHandling` can be set to "Need Confirmation" by the wallet's owner in the Binance app only;
  whether that opens X Layer is to be tried.
- Tests: `test_relay.py`, `test_foreign.py`.
