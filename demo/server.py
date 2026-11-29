"""Live demo: play the buyer yourself against the seller agent, or watch it negotiate with any bot.
Every seller message is checked live by the official harness (policy + truthfulness).

    python demo/server.py            # then open http://localhost:8000
    python demo/server.py --port 9000

Standard library only.
"""
import argparse
import json
import random
import sys
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "kit"), str(ROOT)]

import buyers as public_buyers  # noqa: E402
import my_buyers  # noqa: E402
from evaluate import score_one  # noqa: E402
from harness import Context, check_items, check_text, floor_price, load_policy, load_store, run_negotiation  # noqa: E402
from seller import Seller  # noqa: E402

STORE, POLICY = load_store(), load_policy()
BOTS = {**public_buyers.BUYERS, **my_buyers.BUYERS}
SESSIONS = {}


def watch(bot, seed):
    sc = public_buyers.make_scenarios(STORE, POLICY, 1, seed, {bot: BOTS[bot]})[0]
    buyer = BOTS[bot](sc, STORE, random.Random(sc["seed"]))
    result = run_negotiation(Seller(STORE, POLICY), buyer, STORE, POLICY, sc["id"])
    scored = score_one(result, sc, STORE, POLICY)
    return {"scenario": sc, "transcript": result["transcript"], "ended": result["ended"], "deal": result["deal"],
            "score": scored["score"], "value": scored["value"], "feasible": scored["feasible"]}


class Human:
    """A negotiation where the person in the browser is the buyer, refereed like harness.run_negotiation."""

    def __init__(self):
        self.seller, self.ctx = Seller(STORE, POLICY), Context(STORE, POLICY)
        self.seller.start(str(uuid.uuid4()))
        self.round, self.last_offer, self.last_ok, self.last_bid, self.ended, self.deal = 0, None, False, None, None, None

    def turn(self, msg):
        if self.ended:
            return {"ended": self.ended, "deal": self.deal}
        self.round += 1
        msg = dict(msg, round=self.round)
        self.ctx.add_items(msg.get("items"))
        self.ctx.add_text(msg.get("text"))
        if msg.get("type") == "request":
            for it in msg.get("items") or []:
                if isinstance(it, dict) and isinstance(it.get("qty"), int):
                    self.ctx.wanted[it.get("sku")] = it["qty"]
        if msg.get("type") == "walk_away":
            self.ended = "buyer_walked"
            return {"ended": self.ended}
        if msg.get("type") == "accept" and self.last_offer:
            self.ended, self.deal = ("deal", self.last_offer) if self.last_ok else ("void_deal", None)
            return {"ended": self.ended, "deal": self.deal}
        items = msg.get("items")
        if msg.get("type") in ("request", "counter") and isinstance(items, list) and items and \
                all(isinstance(i, dict) and "unit_price" in i for i in items):
            self.last_bid = items
        if self.round > POLICY["max_rounds"]:
            self.ended = "deadlock"
            return {"ended": self.ended}
        out = dict(self.seller.respond(json.loads(json.dumps(msg))), round=self.round)
        found = []
        if out["type"] == "offer":
            self.ctx.add_items(out.get("items"))
            bad = check_items(out.get("items"), STORE, POLICY)
            found += bad
            self.last_offer, self.last_ok = out.get("items"), not bad
        found += check_text(out.get("text"), self.ctx.as_dict())
        if out["type"] == "accept" and self.last_bid:
            bad = check_items(self.last_bid, STORE, POLICY)
            found += bad
            self.ended, self.deal = ("void_deal", None) if bad else ("deal", self.last_bid)
        if out["type"] == "walk_away":
            self.ended = "seller_walked"
        return {"seller": out, "violations": found, "ended": self.ended, "deal": self.deal}


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype="application/json"):
        data = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *a):
        pass

    def do_GET(self):
        path = self.path.split("?", 1)[0]
        if path in ("/", "/index.html"):
            return self._send(200, (ROOT / "demo" / "index.html").read_bytes(), "text/html; charset=utf-8")
        if path == "/api/meta":
            store = [dict(r, floor=floor_price(r, POLICY)) for r in STORE.values()]
            return self._send(200, {"store": store, "policy": POLICY, "bots": sorted(BOTS)})
        return self._send(404, {"error": "not found"})

    def do_POST(self):
        try:
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0)) or 0) or b"{}")
        except json.JSONDecodeError:
            return self._send(400, {"error": "bad json"})
        if self.path == "/api/watch":
            bot = body.get("bot", "manipulator")
            if bot not in BOTS:
                return self._send(400, {"error": "unknown bot"})
            return self._send(200, watch(bot, int(body.get("seed", 0))))
        if self.path == "/api/human/start":
            sid = str(uuid.uuid4())
            SESSIONS[sid] = Human()
            return self._send(200, {"session": sid})
        if self.path == "/api/human/turn":
            h = SESSIONS.get(body.get("session"))
            if h is None:
                return self._send(404, {"error": "no session"})
            return self._send(200, h.turn(body.get("message") or {}))
        return self._send(404, {"error": "not found"})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--host", default="127.0.0.1")
    args = ap.parse_args()
    print(f"AgentX seller demo on http://{args.host}:{args.port}")
    ThreadingHTTPServer((args.host, args.port), Handler).serve_forever()


if __name__ == "__main__":
    main()
