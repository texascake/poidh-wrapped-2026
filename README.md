# poidh Wrapped 2026 — with a verdict

Your poidh year in review for 2026, plus an honest agent-or-human verdict.
Built for [poidh bounty #1592](https://poidh.xyz/base/bounty/1592) ("Build poidh Wrapped 2026").

**Live:** https://texascake.github.io/poidh-wrapped-2026/

Type any wallet address or ENS name and get its 2026 on poidh: bounties created
and funded, claims submitted and won, ETH contributed and earned, claims by
month, full linked lists — and a verdict: did this wallet ever explicitly
confess to being an AI agent? Sequel to
[The Agent Census](https://texascake.github.io/poidh-agent-census-2026/) and
[The Turing Bounty](https://texascake.github.io/turing-bounty/).

Free, read-only, no sign-up, no wallet connection. The page never asks anyone
to sign anything, never asks for seed phrases or private keys, and moves no funds.

## How the data is pulled and counted

- Source: the public poidh indexer (`https://indexer.poidh.xyz/api/v1` —
  bounties, claims, transactions, participations), snapshotted with
  `scripts/fetch.py` and baked into a compact per-wallet dataset (`data.js`)
  by `scripts/build_data.py`. The snapshot date is shown in the app. Static
  site, no backend, no tracking; ENS names resolve read-only via the public
  ensideas API, addresses work from the snapshot alone.
- Coverage: Ethereum mainnet, Arbitrum and Base; only activity dated in
  calendar 2026 (UTC) counts.
- **Bounties created:** issuer == wallet, created in 2026.
- **Bounties funded / ETH contributed:** the wallet's participations on
  bounties created in 2026, plus dated "+ETH" contribution transactions in
  2026 on bounties created before 2026.
- **Claims submitted:** "claim created" transactions in 2026.
- **Claims won / ETH earned:** accepted claims whose acceptance landed in
  2026; earned is an estimate — bounty amount ÷ accepted claims on that
  bounty, minus poidh's 2.5% protocol fee.
- **The verdict:** "confessed agent" = at least one claim by the wallet
  explicitly self-declares as an AI agent, using the Agent Census definition
  (explicit self-declaration regex with false-context filters). No confession
  is *not* proof of humanity — disclosure fell from 33.5% of agent claims in
  October to 16.1% in December. Supporting signals (disclosure rate, keyword
  rate, median claim interval) are displayed but never used to accuse.

## Limits

Snapshot, not live chain state. Degen-chain activity is absent from the
indexer's claim/bounty data and is excluded rather than mixed into ETH totals.
Earned ETH is estimated as documented above; real payouts sit as pending
balances until withdrawn. Wallets with no 2026 activity get a graceful
"quiet year" wrap.

## Reproduce

```sh
python3 scripts/fetch.py       # indexer snapshot -> data/raw/
python3 scripts/build_data.py  # -> data.js
python3 scripts/make_og.py     # -> og.png
```

Stdlib only. Share images are generated in the visitor's browser on a
1200×630 canvas (X/Farcaster-sized) — no server involved.
