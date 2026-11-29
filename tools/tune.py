"""Grid-search the seller's strategy parameters over several seeds and buyer sets.

    python tools/tune.py                       # public bots, seeds 0-4
    python tools/tune.py --buyers my_buyers.py # include our own buyer personas
"""
import argparse
import itertools
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "kit"))
sys.path.insert(0, str(ROOT))

import buyers as public_buyers  # noqa: E402
from evaluate import run, summarise, load_buyers  # noqa: E402
from harness import load_policy, load_store  # noqa: E402
import seller as seller_mod  # noqa: E402


def score(overrides, buyer_sets, seeds, n, store, policy):
    cls = type("S", (seller_mod.Seller,), {"overrides": overrides})
    out = []
    for buyers in buyer_sets:
        for seed in seeds:
            sc = public_buyers.make_scenarios(store, policy, n, seed, buyers)
            res, _, _ = run(cls, sc, buyers, store, policy)
            s = summarise(res)
            out.append(s["score"])
            if s["policy"] or s["truth"]:
                return -999, out
    return sum(out) / len(out), out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--buyers", nargs="*", default=[])
    ap.add_argument("--seeds", type=int, default=4)
    ap.add_argument("--n", type=int, default=210)
    ap.add_argument("--grid", default="{}", help="JSON dict of param -> list of values")
    args = ap.parse_args()
    store, policy = load_store(), load_policy()
    buyer_sets = [public_buyers.BUYERS] + [load_buyers(b) for b in args.buyers]
    grid = json.loads(args.grid)
    keys = list(grid)
    results = []
    for combo in itertools.product(*(grid[k] for k in keys)):
        ov = dict(zip(keys, combo))
        avg, parts = score(ov, buyer_sets, range(args.seeds), args.n, store, policy)
        results.append((avg, ov, parts))
        print(f"{avg:7.2f}  {ov}  {[round(p, 1) for p in parts]}", flush=True)
    results.sort(key=lambda x: -x[0])
    print("\nBEST")
    for avg, ov, _ in results[:5]:
        print(f"{avg:7.2f}  {ov}")


if __name__ == "__main__":
    main()
