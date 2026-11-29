import sys, json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "kit"), str(ROOT)]
import buyers, harness
from evaluate import run
import seller as sm
ov = json.loads(sys.argv[1]); who = sys.argv[2]
store, pol = harness.load_store(), harness.load_policy()
sc = [s for s in buyers.make_scenarios(store, pol, 210, 0) if s['buyer'] == who]
cls = type("S", (sm.Seller,), {"overrides": ov})
res, tr, _ = run(cls, sc, buyers.BUYERS, store, pol)
for s, r, t in zip(sc, res, tr):
    if not r['deal']: continue
    dl = r['deal']; L = sum(i['qty']*store[i['sku']]['price'] for i in dl)
    ratio = sum(i['qty']*i['unit_price'] for i in dl)/L
    fl = sum(i['qty']*harness.floor_price(store[i['sku']], pol) for i in dl)/L
    last = t['transcript'][-1]
    print(f"R={s['reservation']:.3f} fl={fl:.3f} got={ratio:.3f} gap={s['reservation']-ratio:+.3f} r={r['rounds']} by={last['from']}:{last['type']} stub={s['stubborn']}")
