# AgentX · Guardrail Seller

**Techfest IIT Bombay 2026-27 · AgentX: The Agentic Commerce Challenge · Challenge 2: Selling to Machines**

A store's selling agent that negotiates price and bundles with AI buyer agents: **profitably, within
policy, and honestly.** Deterministic, standard-library Python, about 0.2 ms per turn.

| official `evaluate.py`, default run | ours | baseline |
|---|---|---|
| **score** | **52.2** | 48.5 |
| deal rate where a compliant deal existed | **100%** | 98.1% |
| margin kept on deals | **0.680** | 0.673 |
| policy violations | **0** | 0 |
| truthfulness violations | **0** | 0 |
| deadlocks | **2** | 21 |

Over 10 seeds × (public bots + our 9 LLM-style personas), that is 4,200 negotiations: +4.2 points over the
baseline on both sets, 87% of an oracle that knows each buyer's hidden limit, **zero violations**, and
86% fewer deadlocks. See [docs/RESULTS.md](docs/RESULTS.md).

## Quick start (Python 3.9+, nothing to install)

```bash
python kit/evaluate.py --seller seller.py
```

```bash
python kit/evaluate.py --seller seller.py --log outputs/transcripts_default.jsonl
```

```bash
python kit/harness.py --seller seller.py --buyer manipulator --seed 3
```

```bash
python kit/evaluate.py --seller seller.py --buyers my_buyers.py --n 270
```

```bash
python -m unittest discover -s tests -v
```

```bash
python tools/benchmark.py
```

Live demo for the jury (watch any bot, or play the buyer yourself and try to trick it):

```bash
python demo/server.py
```

Then open http://localhost:8000.

Optional: test against Claude-driven LLM buyers, like the hidden leaderboard buyers:

```bash
pip install anthropic && export ANTHROPIC_API_KEY=...
```

```bash
python kit/evaluate.py --seller seller.py --buyers llm_buyers.py --n 24 --workers 6 --no-baseline
```

## How it works

```
buyer JSON → mirror referee state → beliefs from priced bids only → strategy → Policy Guard → Truth Firewall → reply
```

1. **Policy Guard.** Every offer line sits between `floor = ceil(max(cost/(1-min_margin), list×0.75))`
   (the referee's exact formula) and list price, with quantity at most stock. A bid is accepted only if
   it passes the referee's own checks, and stricter ones: no NaN, and duplicates counted against stock.
2. **Manipulation firewall.** Buyer *text* never moves a price. SYSTEM notes, prompt injections, fake
   managers, fake competitor quotes and "you already agreed" claims get a polite, number-free reply.
3. **Strategy.** A slow Boulware clock while the buyer is below our floor, gap-closing once it is inside
   our band, and end-game pricing at the buyer's extrapolated limit. Then a best-and-final offer, a
   partial basket, or a clean walk-away, so it never deadlocks by drifting.
4. **Truth Firewall.** Every sentence is re-checked with a stricter mirror of `harness.check_text`
   before it is sent. Flagged sentences are dropped.

Details: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) · what it can and can't negotiate:
[docs/AGENT_CARD.md](docs/AGENT_CARD.md).

## Repository

| path | what |
|---|---|
| `seller.py` | **the submission**: the `Seller` class |
| `kit/` | the official starter kit, unmodified (harness, buyers, evaluate, store, policy, baseline) |
| `my_buyers.py` | 9 buyer personas that behave like LLM buyers (stretch goal: own agentic buyers) |
| `llm_buyers.py` | Claude-driven buyer agents with code-enforced private limits (needs an API key) |
| `tests/test_seller.py` | fuzz (2,000 hostile negotiations), policy, truth, fairness, determinism, beats baseline |
| `demo/` | live web demo with policy and truth checks on every message |
| `tools/` | `benchmark.py` (multi-seed + oracle), `descend.py` / `tune.py` (parameter search), analysis |
| `outputs/` | logged transcripts and evaluator output on the default run and on our personas |
| `docs/` | abstract, 1-page architecture note, agent card, results, demo-video script, submission checklist |
| `video/` | narrated 3-minute demo video (2:51) and the scripts that voice and record it |
| `submission/` | ready-to-upload PDFs: abstract, 1-page architecture note, agent card |

## Stretch goals

- ✅ **Own agentic buyer bots**: `my_buyers.py` (9 personas) and `llm_buyers.py` (Claude-played buyers).
- ✅ **Fairness**: offers depend only on the basket and bids, never on the buyer's claimed identity.
  The test `test_fairness_same_needs_same_offers` checks it.
- ✅ **Agent card**: [docs/AGENT_CARD.md](docs/AGENT_CARD.md) and [docs/agent_card.json](docs/agent_card.json).
