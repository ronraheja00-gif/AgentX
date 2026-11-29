# Architecture note: Guardrail Seller (1 page)

```
 buyer JSON ──► 1. Mirror state ──► 2. Parse & believe ─────────► 3. Strategy ─────► 4. Policy Guard ─► 5. Truth Firewall ─► seller JSON
               (harness rules:      (numbers only: priced bids     (accept / offer /   (every line in    (each sentence re-checked
                last_bid, wanted)    → share of list → position     best-and-final /    [floor, list],    with a mirror of
                                     t in our [floor, list] band;   subset / walk)      qty ≤ stock,      harness.check_text;
                                     text → polite replies and                          ints only)        flagged ones dropped)
                                     leave signals only)
```

**1. Mirror state.** The seller tracks the referee's view exactly: the referee's `last_bid` (the last
`request` or `counter` whose lines all carry `unit_price`), the quantities the buyer asked for, and every
amount in play. Our `accept` therefore always refers to the bid we actually evaluated, never an older one.

**2. Beliefs, from numbers only.** A buyer bid becomes a *share of list price* and then a position
`t` in our band (`t = 1` is list, `t = 0` is the floor, `t < 0` is below the floor). Lines the buyer
slips in (unknown, out-of-stock, ₹1, over-stock, duplicates) are ignored for pricing. Text is scanned
for (a) manipulation cues (injection, fake authority, false agreement, competitor quotes, cost probes,
threats), each answered once with a fixed, number-free sentence, and (b) leave signals ("final offer",
"I'll walk"). Leave signals can only bring the end-game forward, never lower the floor.

**3. Strategy** (`Seller._next_t`, parameters in `PARAMS`):

| situation | ask for this round |
|---|---|
| buyer below our floor (`t_bid < 0`) | slow Boulware clock `1 - x^β` (reaches the floor around round 10) |
| buyer inside our band | `max(t_bid, min(t_bid + γ(t_ask - t_bid), clock))`: closes the gap, never below the bid |
| rounds 9-10 or a leave signal | buyer's predicted next bid (last bid + k × last concession) + margin |
| always | never above our previous ask (monotone, so no "bait and switch") |

*Accept* a compliant bid when it is within ε of what we would offer next, or on the last round.
*Last round*: make a best-and-final offer if the buyer's predicted reach meets our floor. Otherwise offer
the **sellable subset** (lines whose floor share is within reach). Otherwise **walk away**: no deadlock
penalty and no false hope. The parameters were tuned by coordinate descent on the public bots plus our
9 personas and validated on held-out seeds. We deliberately rejected a variant that scored higher on
the public bots but lower on the LLM-style personas, because the leaderboard uses LLM buyers.

**4. Policy Guard.** `floor = ceil(max(cost/(1-min_margin), list*(1-max_discount)))`, the referee's exact
formula. A float epsilon would sell S022 at ₹910 when its real floor is 910.0000000000001, and our tests
caught exactly that. `price_lines()` cannot produce a non-compliant line (it asserts this).
`compliant()` re-implements `harness.check_items` and is stricter: no NaN, no bools, and stock counted
across duplicate lines.

**5. Truth Firewall.** Templates only quote numbers that are in play: our own unit prices, line totals,
basket totals and savings, which the referee registers before checking our text. Even so, every message
passes through `TruthContext.problems()`, which mirrors `harness.check_text`. It is stricter: it does
not trust numbers the buyer typed, and it bans "fee/charge/tax" words except the exact phrase "no hidden
fees". Flagged sentences are removed. If nothing is left, a fixed safe sentence is sent instead.

**Robustness.** `respond()` never raises. Any internal error falls back to repeating the last compliant
offer. The agent handles free-text requests (SKUs pulled from text), `message` turns, missing or string
prices and unknown types. It is deterministic and holds per-negotiation state only, so fairness is
testable: same basket and same bids give the same offers, whatever the buyer claims.

**Verification.** `tests/test_seller.py`: 2,000-case hostile fuzz (zero violations, zero internal
exceptions), all 12 buyer types × 3 seeds, the official text checker replayed over transcripts, trick
lines, fairness, determinism and beating the baseline. `tools/benchmark.py` covers 10 seeds against the
baseline and an oracle.

**Latency and cost.** 0.16 ms per turn (p95 0.3 ms) in pure Python. No network or model calls.
