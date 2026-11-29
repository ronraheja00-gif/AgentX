"""Coordinate descent over the seller's PARAMS on public bots + our personas (several seeds)."""
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "kit"), str(ROOT), str(ROOT / "tools")]
from tune import score
from evaluate import load_buyers
import buyers as pb
from harness import load_store, load_policy
import seller as sm
store, policy = load_store(), load_policy()
sets = [pb.BUYERS, load_buyers(str(ROOT / "my_buyers.py"))]
seeds = range(int(sys.argv[1]) if len(sys.argv) > 1 else 2)
space = {
    "h_low": [8, 9, 10, 11, 12, 14], "beta_low": [0.6, 0.8, 1.0, 1.3, 1.7, 2.2],
    "h_high": [2, 3, 4, 5, 6, 8], "beta_high": [0.6, 1.0, 1.5],
    "gamma": [0.2, 0.35, 0.5, 0.65, 0.8], "accept_eps": [0.0, 0.02, 0.05, 0.1],
    "pred_k": [0.5, 1.0, 1.3, 1.8], "r9_margin": [0.0, 0.05, 0.1, 0.2],
    "final_reach": [0.0, 0.02, 0.04, 0.08], "subset_round": [7, 8, 9, 10],
    "urgent": [False, True], "urgent_margin": [0.0, 0.05, 0.1],
    "late_accept_round": [7, 8, 9, 99], "late_t": [0.0, 0.1, 0.2],
}
cur = dict(sm.PARAMS)
best, _ = score({}, sets, seeds, 210, store, policy)
print("start", round(best, 2), flush=True)
for sweep in range(2):
    for k, vals in space.items():
        for v in vals:
            if v == cur[k]:
                continue
            s, parts = score(dict(cur, **{k: v}), sets, seeds, 210, store, policy)
            if s > best + 0.05:
                best, cur[k] = s, v
                print(f"  {k}={v} -> {s:.2f} {[round(p,1) for p in parts]}", flush=True)
    print("sweep", sweep, round(best, 2), json.dumps(cur), flush=True)
