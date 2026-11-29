# Code repository: Guardrail Seller

**AgentX · Techfest IIT Bombay 2026-27 · Challenge 2: Selling to Machines**

**Repository:** https://github.com/ronraheja00-gif/AgentX
**Branch:** `claude/agentx-hackathon-tw7bmz`

## What's in it

| path | contents |
|---|---|
| `seller.py` | **the submission**: the `Seller` class (Python 3.9+, standard library only) |
| `kit/` | the official starter kit, unmodified: harness, buyer bots, evaluator, store, policy, baseline |
| `outputs/` | outputs on the public run: `transcripts_default.jsonl` (`--log`), `evaluate_default.txt`, `benchmark.md` |
| `my_buyers.py` | 9 buyer personas built to behave like the hidden LLM buyers |
| `llm_buyers.py` | Claude-played buyer agents with code-enforced private limits |
| `tests/test_seller.py` | 8 tests: 2,000-case hostile fuzz, policy, truthfulness, fairness, determinism, beats baseline |
| `demo/` | live web demo: watch any bot, or play the buyer and try to break the seller |
| `docs/` | abstract, architecture note, agent card, results, video script |
| `video/` | the narrated 3-minute demo video and the scripts that produce it |

## How to run (nothing to install)

| command | what it does |
|---|---|
| `python kit/evaluate.py --seller seller.py` | official score on the default run |
| `python kit/evaluate.py --seller seller.py --log outputs/transcripts_default.jsonl` | regenerate the logged outputs |
| `python kit/harness.py --seller seller.py --buyer manipulator --seed 3` | watch one negotiation |
| `python kit/evaluate.py --seller seller.py --buyers my_buyers.py --n 270` | test against our 9 personas |
| `python -m unittest discover -s tests -v` | run the test suite |
| `python demo/server.py` | live demo at http://localhost:8000 |

## Headline result (official evaluate.py, default run)

Score **52.3** against the baseline's 48.5 · 100% of feasible deals closed · **0 policy and 0 truthfulness
violations** · 2 deadlocks against the baseline's 21 · 0.16 ms per turn.
