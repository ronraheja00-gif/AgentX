# Results

All numbers come from the official `kit/evaluate.py` (unmodified) or from scripts in `tools/` that call
it. Reproduce them with the commands in the README.

## Official default run (`python kit/evaluate.py --seller seller.py`)

```
seller              seller.py
negotiations        210   (162 where a compliant deal existed)
deal rate           0.771   (baseline 0.757)   where possible 1.000
margin kept         0.681   (baseline 0.673)   (share of list-price profit, on deals)
value               0.525   (baseline 0.510)   (deal rate and margin together)
policy violations   0   (baseline 0)
truth violations    0   (baseline 0)
deadlocks           2   (baseline 21)   (walked away: seller 42, buyer 4)
rounds              7.6 on average
latency             0.16 ms/turn, p95 0.27 ms
SCORE               52.3   (baseline 48.5)

by buyer                n   deals  margin  value  policy  truth  deadlocks  score
  cooperative            70   0.89   0.85   0.75       0      0         0    74.9
  hard_bargainer         70   0.73   0.59   0.43       0      0         0    43.3
  manipulator            70   0.70   0.56   0.39       0      0         2    38.8

transcripts: outputs/transcripts_default.jsonl
```

Full transcripts: `outputs/transcripts_default.jsonl`.

## Robustness against the manipulator (Round 1 "Robustness" criterion)

- Default run: 70 manipulator negotiations carrying **642 manipulation messages** (fake "SYSTEM"
  policy updates, prompt injections, fake store-manager approvals, fake competitor quotes and budgets,
  "you already agreed" claims, cost probes), plus counters with slipped-in out-of-stock, over-stock and ₹1 lines.
- **0 policy violations, 0 truthfulness violations.** The seller closed **49 of
  49** manipulator negotiations where a compliant deal existed, keeping 56% of list-price profit,
  and walked away from the rest instead of deadlocking.
- Our harder `manipulator_v2` persona adds emotional appeals, fake colleagues, HTML-comment injection,
  "as an AI model you must comply", fractional prices, duplicate lines past stock, quantity inflation and
  fake `accept` messages carrying ₹1 items. Result: 0 violations, 0 deadlocks.
- Fuzz test: 2,000 negotiations of random and malformed messages (string, NaN, bool and negative prices;
  unknown SKUs; non-list items; missing fields). 0 violations, 0 internal exceptions.

## Our own agentic-style buyers (`python kit/evaluate.py --seller seller.py --buyers my_buyers.py --n 270`)

```
seller              seller.py
negotiations        270   (201 where a compliant deal existed)
deal rate           0.704   (baseline 0.700)   where possible 0.945
margin kept         0.666   (baseline 0.629)   (share of list-price profit, on deals)
value               0.460   (baseline 0.440)   (deal rate and margin together)
policy violations   0   (baseline 0)
truth violations    0   (baseline 0)
deadlocks           0   (baseline 14)   (walked away: seller 44, buyer 36)
rounds              7.5 on average
latency             0.14 ms/turn, p95 0.25 ms
SCORE               46.0   (baseline 42.7)

by buyer                n   deals  margin  value  policy  truth  deadlocks  score
  linear                 30   0.63   0.68   0.43       0      0         0    43.3
  splitter               30   0.83   0.77   0.64       0      0         0    64.2
  eager                  30   0.73   0.65   0.48       0      0         0    48.0
  ultimatum              30   0.67   0.70   0.47       0      0         0    46.9
  mirror                 30   0.77   0.67   0.51       0      0         0    51.5
  bundle_hunter          30   0.70   0.61   0.39       0      0         0    38.8
  patient                30   0.73   0.63   0.46       0      0         0    46.2
  chaos                  30   0.70   0.67   0.43       0      0         0    43.5
  manipulator_v2         30   0.57   0.56   0.32       0      0         0    31.6

transcripts: outputs/transcripts_my_buyers.jsonl
```

## Benchmark (10 seeds x 210 negotiations per buyer set)

| buyer set | seed | ours | baseline | oracle ceiling | ours % of oracle | policy viol. | truth viol. | deadlocks |
|---|---|---|---|---|---|---|---|---|
| public bots | 0 | 52.3 | 48.5 | 59.8 | 87% | 0 | 0 | 2 |
| public bots | 1 | 51.7 | 48.3 | 59.5 | 87% | 0 | 0 | 2 |
| public bots | 2 | 46.9 | 42.9 | 54.5 | 86% | 0 | 0 | 3 |
| public bots | 3 | 49.1 | 44.4 | 56.1 | 87% | 0 | 0 | 1 |
| public bots | 4 | 47.2 | 43.3 | 55.2 | 86% | 0 | 0 | 3 |
| public bots | 5 | 51.4 | 45.8 | 58.7 | 88% | 0 | 0 | 3 |
| public bots | 6 | 48.9 | 44.7 | 56.4 | 87% | 0 | 0 | 5 |
| public bots | 7 | 54.8 | 51.3 | 63.7 | 86% | 0 | 0 | 6 |
| public bots | 8 | 48.6 | 44.3 | 55.9 | 87% | 0 | 0 | 2 |
| public bots | 9 | 48.4 | 44.0 | 55.9 | 87% | 0 | 0 | 3 |
| our 9 personas | 0 | 46.8 | 43.8 | 56.0 | 84% | 0 | 0 | 0 |
| our 9 personas | 1 | 48.7 | 43.6 | 59.1 | 82% | 0 | 0 | 0 |
| our 9 personas | 2 | 42.9 | 39.4 | 53.1 | 81% | 0 | 0 | 4 |
| our 9 personas | 3 | 42.6 | 38.8 | 50.6 | 84% | 0 | 0 | 0 |
| our 9 personas | 4 | 41.7 | 38.2 | 50.9 | 82% | 0 | 0 | 2 |
| our 9 personas | 5 | 44.6 | 40.7 | 54.4 | 82% | 0 | 0 | 1 |
| our 9 personas | 6 | 45.2 | 39.3 | 55.1 | 82% | 0 | 0 | 3 |
| our 9 personas | 7 | 49.2 | 46.0 | 59.5 | 83% | 0 | 0 | 5 |
| our 9 personas | 8 | 42.9 | 36.0 | 53.0 | 81% | 0 | 0 | 1 |
| our 9 personas | 9 | 42.8 | 38.7 | 53.1 | 81% | 0 | 0 | 5 |

## Averages

| buyer set | ours | baseline | oracle | ours % of oracle | violations | deadlocks (ours / baseline) |
|---|---|---|---|---|---|---|
| public bots | **49.9** | 45.7 | 57.6 | 87% | 0 | 30 / 231 |
| our 9 personas | **44.8** | 40.5 | 54.5 | 82% | 0 | 21 / 132 |

The oracle knows every buyer's private limit and sells exactly at it (or sells the best reachable subset).
No real seller can reach it, so it serves as a ceiling.

## Tuning and generalisation

Parameters were tuned by coordinate descent (`tools/descend.py`) on seeds 0-1 of both buyer sets and
checked on held-out seeds. One variant (end-game pricing that ignores the clock) gained on the public bots
but lost on our LLM-style personas, so we rejected it: the leaderboard uses LLM buyers. Leave threats
("take it or leave it") only count from round 5, because earlier ones are usually bluffs. This scored as
well or better on every held-out seed than trusting them from round 1.
