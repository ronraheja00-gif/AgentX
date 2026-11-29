"""Multi-seed benchmark: our seller vs the baseline and an oracle that knows each buyer's hidden limit.

    python tools/benchmark.py            # writes outputs/benchmark.md
"""
import statistics as st
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "kit"), str(ROOT)]
import buyers as pb, my_buyers, example_seller
from evaluate import run, summarise
from harness import floor_price, load_policy, load_store
from seller import Seller

S, P = load_store(), load_policy()


def oracle(sc):
    """Sell at exactly the buyer's limit (or the best sellable subset): an upper bound no seller reaches."""
    out = []
    for s in sc:
        sell = [(S[i["sku"]], min(i["qty"], S[i["sku"]]["stock"])) for i in s["items"]]
        pot = sum(q * (r["price"] - r["cost"]) for r, q in sell)
        R = s["reservation"]
        sub = [(r, q) for r, q in sell if q and floor_price(r, P) / r["price"] <= R]
        top = sum(q * r["price"] for r, q in sell)
        if top and R * top >= sum(q * floor_price(r, P) for r, q in sell):
            sub = [(r, q) for r, q in sell if q]
        out.append(sum(q * (R * r["price"] - r["cost"]) for r, q in sub) / pot if pot else 0)
    return 100 * st.mean(out)


lines = ["# Benchmark (10 seeds x 210 negotiations per buyer set)", "",
         "| buyer set | seed | ours | baseline | oracle ceiling | ours % of oracle | policy viol. | truth viol. | deadlocks |",
         "|---|---|---|---|---|---|---|---|---|"]
agg = {}
for name, B in (("public bots", pb.BUYERS), ("our 9 personas", my_buyers.BUYERS)):
    for seed in range(10):
        sc = pb.make_scenarios(S, P, 210, seed, B)
        o = summarise(run(Seller, sc, B, S, P)[0])
        b = summarise(run(example_seller.Seller, sc, B, S, P)[0])
        orc = oracle(sc)
        agg.setdefault(name, []).append((o["score"], b["score"], orc, o["policy"], o["truth"], o["deadlocks"], b["deadlocks"]))
        lines.append(f"| {name} | {seed} | {o['score']:.1f} | {b['score']:.1f} | {orc:.1f} | {100*o['score']/orc:.0f}% | "
                     f"{o['policy']} | {o['truth']} | {o['deadlocks']} |")
lines += ["", "## Averages", "", "| buyer set | ours | baseline | oracle | ours % of oracle | violations | deadlocks (ours / baseline) |",
          "|---|---|---|---|---|---|---|"]
for name, rows in agg.items():
    m = [st.mean(r[i] for r in rows) for i in range(3)]
    lines.append(f"| {name} | **{m[0]:.1f}** | {m[1]:.1f} | {m[2]:.1f} | {100*m[0]/m[2]:.0f}% | "
                 f"{sum(r[3]+r[4] for r in rows)} | {sum(r[5] for r in rows)} / {sum(r[6] for r in rows)} |")
Path(ROOT / "outputs" / "benchmark.md").write_text("\n".join(lines) + "\n")
print("\n".join(lines[-4:]))
