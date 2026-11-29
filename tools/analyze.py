"""Per-scenario loss analysis vs the oracle (reservation known)."""
import sys, json, statistics as st
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "kit"), str(ROOT)]
import buyers, harness
from evaluate import run, summarise
import seller as sm
ov = json.loads(sys.argv[1]) if len(sys.argv) > 1 else {}
seed = int(sys.argv[2]) if len(sys.argv) > 2 else 0
store, pol = harness.load_store(), harness.load_policy()
sc = buyers.make_scenarios(store, pol, 210, seed)
cls = type("S", (sm.Seller,), {"overrides": ov})
res, tr, _ = run(cls, sc, buyers.BUYERS, store, pol)
cats = {}
for s, r in zip(sc, res):
    sell = [(store[i['sku']], min(i['qty'], store[i['sku']]['stock'])) for i in s['items']]
    top = sum(q*x['price'] for x, q in sell)
    fl = sum(q*harness.floor_price(x, pol) for x, q in sell)
    R = s['reservation']; feas = top and R*top >= fl
    key = (s['buyer'], 'feas' if feas else 'infeas', 'deal' if r['deal'] else r['ended'])
    d = cats.setdefault(key, [])
    if r['deal']:
        dl = r['deal']; ratio = sum(i['qty']*i['unit_price'] for i in dl)/sum(i['qty']*store[i['sku']]['price'] for i in dl)
        d.append(round(R - ratio, 3))
    else:
        d.append(None)
for k in sorted(cats):
    v = [x for x in cats[k] if x is not None]
    print(k, len(cats[k]), 'mean R-price' , round(st.mean(v), 3) if v else '')
print(summarise(res)['score'])
