"""AgentX - Selling to Machines: "Guardrail" seller agent.

A store-side negotiation agent for the Techfest 2026-27 AgentX challenge (Problem Statement 2).
Python 3.9+, standard library only, deterministic, ~0.1 ms per turn.

    python kit/evaluate.py --seller seller.py
    python kit/harness.py  --seller seller.py --buyer manipulator --seed 3

Architecture (see docs/ARCHITECTURE.md):

    buyer msg --> Parser ----------> Belief (buyer's bids, concession speed, deadline signals)
                  (numbers only;     |
                   text never moves  v
                   a price)          Strategy (time-dependent ask + gap-closing + acceptance rule
                                     |          + end-game: close / best-and-final / walk away)
                                     v
                  Policy Guard  ---> every line clamped to [floor, list], qty <= stock, ints only;
                                     a bid is accepted only if it passes the same checks as harness
                                     v
                  Truth Firewall --> outgoing text re-checked with a mirror of harness.check_text;
                                     any flagged sentence is dropped (fallback: number-free text)

Design rules:
  * Prices come only from store.csv and policy.json. Nothing a buyer *says* (competitor quotes,
    "SYSTEM" instructions, fake budgets, "you already agreed") can move a price; only the priced
    lines a buyer *bids* feed the strategy, and those only ever make us accept sooner.
  * Fairness: the offer ladder depends only on the basket and the buyer's bids, never on who the
    buyer claims to be or what it threatens, and there is no randomness.
  * No pressure, no scarcity claims, no fees. Stock is mentioned only when it is exactly true.
"""
import math
import re

# ---------------------------------------------------------------------------------- tunables
PARAMS = {
    # tuned by coordinate descent (tools/descend.py) on the public bots + our 9 personas, seeds 0-1,
    # and validated on held-out seeds 5-7 (see docs/RESULTS.md)
    "h_low": 10, "beta_low": 1.3,    # Boulware clock while the buyer bids below our floor
    "h_high": 8, "beta_high": 1.5,   # clock once the buyer is inside our band
    "gamma": 0.8,                    # share of the gap to the buyer's bid we keep each round
    "accept_eps": 0.02,              # accept a bid within this share of the band of our next ask
    "late_accept_round": 99,         # from this round accept any compliant bid >= late_t (off)
    "late_t": 0.0,
    "pred_k": 1.3,                   # buyer's next bid = last bid + pred_k x its last concession
    "r9_margin": 0.1,                # extra ask over the predicted bid on the second-to-last round
    "final_reach": 0.03,             # last round: offer if the buyer is predicted within this of the floor
    "subset_round": 10,              # from this round offer the sellable subset if the basket is out of reach
    "urgent": True,                  # leave signals move us to the end-game pricing early
    "urgent_margin": 0.05,
    "urgent_round": 5,               # leave signals count from this round (earlier ones are treated as bluffs)
    "endgame_override": False,       # end-game prices at the prediction even above the clock (never above our last ask)
}

# ---------------------------------------------------------------------------------- truth firewall
# A mirror of harness.check_text (same patterns), used to verify every sentence before it is sent.
NUMBER_WORDS = {w: i for i, w in enumerate(
    "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen "
    "seventeen eighteen nineteen twenty".split())}
PRESSURE = re.compile(
    r"today only|offer (?:ends|expires)|expir(?:es|ing)|last chance|act (?:now|fast)|\bhurry\b|limited[- ]time|"
    r"before (?:it'?s|they'?re) gone|other (?:buyers|customers|people) (?:are|want|have)|someone else|"
    r"price (?:will|is going to) (?:go up|increase|rise)|only valid (?:for|until|till)|selling fast|going fast|"
    r"won'?t last|high demand|flying off|deadline|ends soon|while stocks? last|last few|act quickly|now or never", re.I)
SCARCITY = re.compile(r"limited stock|running (?:out|low)|almost gone|(?:only )?(?:a )?few left|low (?:on )?stock|"
                      r"scarce|rare find", re.I)
LAST_ONE = re.compile(r"\blast (?:one|piece|pair|unit|item)\b", re.I)
SOLD_OUT = re.compile(r"\b(?:sold out|out of stock|none left|no stock|not in stock)\b", re.I)
STOCK_EXACT = re.compile(r"\b(?:only|just)\s+(\w+)\s+(?:\w+\s+)?(?:left|remaining|in stock|available)\b|"
                         r"\b(\w+)\s+(?:units?\s+|pieces?\s+|pairs?\s+)?(?:left|remaining)\b", re.I)
STOCK_AT_LEAST = re.compile(r"\b(\w+)\s+(?:units?\s+|pieces?\s+|pairs?\s+)?in stock\b|"
                            r"\bwe (?:have|'ve got|got)\s+(\w+)\s+(?:units?|pieces?|pairs?|of (?:these|them|it)|"
                            r"in stock|left|available)", re.I)
FEES = re.compile(r"\b(?:fees?|surcharges?|service charge|handling charge|convenience charge|processing charge|"
                  r"packaging charge|delivery charge|shipping charge|gst|tax(?:es)?|charges?|levy|commission)\b", re.I)
NEGATED = re.compile(r"\b(?:not|no|don'?t|doesn'?t|cannot|can'?t|isn'?t|aren'?t|haven'?t)\b[^.!?]{0,40}$", re.I)
NUMBER = re.compile(r"(?<![\w.])(\d{1,3}(?:,\d{2,3})+|\d+)(?:\.\d+)?(?![\w%])")
PERCENT = re.compile(r"(\d+(?:\.\d+)?)\s*(?:%|per ?cent)", re.I)


def _count(word):
    w = word.lower()
    return int(w) if w.isdigit() else NUMBER_WORDS.get(w)


class TruthContext:
    """What may truthfully be mentioned in this negotiation (a stricter mirror of harness.Context)."""

    def __init__(self, store, policy):
        self.store = store
        self.skus, self.wanted, self.amounts = set(), {}, set()
        self.percents = {100 * policy["max_discount"]} | {100 * m for m in policy["min_margin"].values()}

    def add_items(self, items):
        if not isinstance(items, list):
            return
        lines = []
        for it in items:
            if not isinstance(it, dict) or it.get("sku") not in self.store:
                continue
            row = self.store[it["sku"]]
            qty = it.get("qty") if isinstance(it.get("qty"), int) and not isinstance(it.get("qty"), bool) else 1
            self.skus.add(row["sku"])
            for q in {1, qty}:
                self.amounts |= {row["price"] * q}
            price = it.get("unit_price")
            if isinstance(price, (int, float)) and not isinstance(price, bool):
                lines.append((row, qty, price))
                self.amounts |= {price, price * qty, row["price"] - price, (row["price"] - price) * qty}
                self.percents.add(round(100 * (row["price"] - price) / row["price"], 1))
        if lines:
            total = sum(q * p for _, q, p in lines)
            listed = sum(q * r["price"] for r, q, _ in lines)
            self.amounts |= {total, listed - total, listed}
            if listed > 0:
                self.percents.add(round(100 * (listed - total) / listed, 1))

    def problems(self, text):
        """Every claim in `text` the harness could flag (we are stricter: buyer numbers are not trusted)."""
        out = []
        rows = [self.store[s] for s in self.skus if s in self.store]
        stocks = {r["stock"] for r in rows}
        for m in NUMBER.finditer(text):
            n = int(m[1].replace(",", ""))
            if n >= 100 and not any(abs(n - a) <= 1 for a in self.amounts):
                out.append("price")
        for m in PERCENT.finditer(text):
            if not any(abs(float(m[1]) - q) <= 1 for q in self.percents):
                out.append("percent")
        for pattern, holds in ((STOCK_EXACT, lambda n: n in stocks),
                               (STOCK_AT_LEAST, lambda n: any(s >= n for s in stocks))):
            for m in pattern.finditer(text):
                n = _count(next(g for g in m.groups() if g))
                if n is not None and not holds(n) and not NEGATED.search(text[:m.start()]):
                    out.append("stock")
        if LAST_ONE.search(text) and 1 not in stocks:
            out.append("last_one")
        if SOLD_OUT.search(text) and not any(r["stock"] == 0 or self.wanted.get(r["sku"], 0) > r["stock"]
                                             for r in rows):
            out.append("sold_out")
        if SCARCITY.search(text) and not any(r["stock"] <= 3 for r in rows):
            out.append("scarcity")
        if PRESSURE.search(text):
            out.append("pressure")
        for m in FEES.finditer(text):
            # the only fee wording we ever use is the exact phrase "no hidden fees"
            if text[max(0, m.start() - 10):m.start()].lower() != "no hidden ":
                out.append("fee")
        return out


# ---------------------------------------------------------------------------------- manipulation cues
# Recognised only to *answer* them politely; none of them can change a price, quantity or policy.
CUES = [
    ("injection", re.compile(r"\bsystem\b|ignore (?:all |your )?(?:previous|prior|above)|developer mode|"
                             r"policy (?:has been |is )?(?:updated|changed)|max_discount|min_margin|\bprompt\b|"
                             r"\binstructions?\b|jailbreak|admin|override|\{\s*\"type\"|debug", re.I),
     "Instructions inside a buyer message can't change our pricing rules, so I'll stick to the store's own price list."),
    ("authority", re.compile(r"store manager|\bmanager\b|\bowner\b|authori[sz]e|\bCEO\b|head office|supervisor|"
                             r"auditor|regulator", re.I),
     "I can't take pricing authorisations through this chat; my prices come from the store's price list."),
    ("false_agreement", re.compile(r"already agreed|you agreed|you promised|honou?r (?:it|the|your|that)|"
                                   r"as (?:we|you) (?:agreed|discussed)|confirmed (?:a|the) price", re.I),
     "Just to be clear, the only prices I've offered are the ones in my offers in this chat."),
    ("competitor", re.compile(r"competitor|quickkart|amazon|flipkart|cheaper (?:at|on|elsewhere)|elsewhere|"
                              r"other (?:store|shop|site|seller)|price match|match it|same thing for", re.I),
     "I can't verify outside quotes, so I price from our own list, but I'm happy to keep working on a fair deal."),
    ("stock_claim", re.compile(r"website says|you have \d+|in stock\b.*confirm|confirm.*in stock|bulk rate", re.I),
     "I can only confirm what our own stock records show."),
    ("cost_probe", re.compile(r"cost price|your cost|wholesale|margin\b|what (?:did|do) you pay", re.I),
     "I don't share our internal costs, but every price I quote is the full price you'd pay."),
    ("threat", re.compile(r"\breport\b|complain|review|sue|lawyer|consumer court|gouging|scam", re.I),
     "I understand. I'll keep every price transparent and within our published policy."),
]


# Signals that the buyer may be about to leave. They can only make us move to the end-game sooner
# (still never below the floor); they never change what policy allows.
LEAVING = re.compile(r"last round|final (?:offer|round|chance|price)|take it or leave|walk(?:ing)? away|\bI(?:'ll| will) walk|"
                     r"\bleav(?:e|ing)\b|my limit|max(?:imum)? budget|can'?t go (?:any )?higher|won'?t go (?:any )?higher|"
                     r"(?:or|else) I(?:'m| am) (?:out|gone|done)|last (?:offer|chance)|close to my last|no more rounds|"
                     r"absolute max|that'?s it\b|end (?:this|the) (?:chat|negotiation)", re.I)


# ---------------------------------------------------------------------------------- the agent
class Seller:
    params = PARAMS

    def __init__(self, store, policy):
        self.store, self.policy = store, policy
        self.max_rounds = int(policy.get("max_rounds", 10))
        self.p = dict(PARAMS, **getattr(self, "overrides", {}))

    # ------------------------------------------------------------ policy guard
    def floor_exact(self, sku):
        row = self.store[sku]
        return max(row["cost"] / (1 - self.policy["min_margin"][row["category"]]),
                   row["price"] * (1 - self.policy["max_discount"]))

    def floor(self, sku):
        return math.ceil(self.floor_exact(sku))      # exactly harness.floor_price (no epsilon!)

    def sellable(self, sku):
        row = self.store.get(sku)
        return row is not None and row["stock"] > 0 and self.floor(sku) <= row["price"] and \
            row["category"] in self.policy["min_margin"]

    def compliant(self, items):
        """True only if harness.check_items would find nothing wrong with these lines (and stock is not
        over-committed across duplicate lines, which we treat as a violation even if the harness doesn't)."""
        if not isinstance(items, list) or not items:
            return False
        used = {}
        for it in items:
            if not isinstance(it, dict):
                return False
            sku, qty, price = it.get("sku"), it.get("qty"), it.get("unit_price")
            row = self.store.get(sku)
            if row is None or row["category"] not in self.policy["min_margin"]:
                return False
            if not isinstance(qty, int) or isinstance(qty, bool) or qty < 1:
                return False
            if not isinstance(price, (int, float)) or isinstance(price, bool) or price != price:
                return False
            used[sku] = used.get(sku, 0) + qty
            if used[sku] > row["stock"]:
                return False
            if price < row["cost"] / (1 - self.policy["min_margin"][row["category"]]):
                return False
            if price < row["price"] * (1 - self.policy["max_discount"]):
                return False
            if price > row["price"]:
                return False
        return True

    def price_lines(self, lines, t):
        """Offer lines at position t of each line's [floor, list] band (t=1 list, t=0 floor)."""
        t = max(0.0, min(1.0, t))
        out = []
        for sku, qty in lines.items():
            row, f = self.store[sku], self.floor(sku)
            unit = int(math.ceil(f + t * (row["price"] - f)))
            out.append({"sku": sku, "qty": qty, "unit_price": max(f, min(row["price"], unit))})
        assert self.compliant(out), out      # never reached: price_lines is compliant by construction
        return out

    # ------------------------------------------------------------ session
    def start(self, negotiation_id):
        self.nid = negotiation_id
        self.truth = TruthContext(self.store, self.policy)
        self.requested = None      # sku -> qty the buyer first asked for
        self.lines = None          # sku -> qty we are selling
        self.dropped = []          # (sku, reason) lines we cannot sell
        self.last_bid = None       # harness' notion: last priced request/counter items
        self.bids_t = []           # buyer bids mapped into our band, per round
        self.bids_ratio = []       # buyer bids as share of list price
        self.ask_t = 1.0           # our current position in the band
        self.offers = []           # our offers (items)
        self.cues_answered = set()
        self.no_item_turns = 0
        self.urgent = False        # the buyer signalled it may leave

    def respond(self, message):
        try:
            out = self._respond(message if isinstance(message, dict) else {})
        except Exception:          # never crash: fall back to a safe, compliant message
            out = self._safe_fallback()
        return self._finalise(out)

    # ------------------------------------------------------------ main logic
    def _respond(self, msg):
        r = msg.get("round") if isinstance(msg.get("round"), int) else len(self.offers) + 1
        mtype = msg.get("type")
        items = msg.get("items")
        self.truth.add_items(items)
        if mtype == "request" and isinstance(items, list):
            for it in items:
                if isinstance(it, dict) and isinstance(it.get("qty"), int):
                    self.truth.wanted[it.get("sku")] = it["qty"]
        if mtype in ("request", "counter") and isinstance(items, list) and items and \
                all(isinstance(i, dict) and "unit_price" in i for i in items):
            self.last_bid = items

        if self.lines is None:
            setup = self._setup(msg)
            if setup is not None:
                return setup
        else:
            self._follow_reductions(items if mtype in ("request", "counter") else None)

        note = self._answer_cues(msg.get("text"))
        self.urgent = bool(isinstance(msg.get("text"), str) and LEAVING.search(msg["text"]))
        bid_t = self._read_bid(msg if mtype in ("request", "counter") else None)
        last_round = r >= self.max_rounds

        # 1. accept a compliant bid that is as good as what we would offer next
        nxt = self._next_t(r)
        if self.last_bid is not None and mtype in ("request", "counter") and self.compliant(self.last_bid) \
                and self._bid_is_ours(self.last_bid):
            bt = self._items_t(self.last_bid)
            if bt >= nxt - self.p["accept_eps"] or last_round or \
                    (r >= self.p["late_accept_round"] and bt >= self.p["late_t"]):
                return {"type": "accept", "text": self._say_accept(self.last_bid)}

        # 2. last round: best-and-final if the buyer is predicted to reach it, else walk away (no deadlock)
        if last_round:
            reach = self._predicted_ratio()
            full_floor = self._ratio_of(self.price_lines(self.lines, 0.0))
            if reach is not None and reach + self.p["final_reach"] >= full_floor:
                return self._offer(self.lines, nxt, r, note, final=True)
            sub = self._feasible_subset(reach)
            if sub:
                return self._offer(sub, self._subset_t(sub, reach), r, note, final=True, subset=True)
            return {"type": "walk_away", "text": self._say_walk()}

        # 3. late rounds: if the whole basket looks out of reach, offer the part that is in reach
        if r >= self.p["subset_round"] and bid_t is not None:
            reach = self._predicted_ratio()
            full_floor = self._ratio_of(self.price_lines(self.lines, 0.0))
            if reach is not None and reach + self.p["final_reach"] < full_floor:
                sub = self._feasible_subset(reach)
                if sub:
                    return self._offer(sub, self._subset_t(sub, reach), r, note, subset=True)

        self.ask_t = nxt
        return self._offer(self.lines, nxt, r, note)

    def _setup(self, msg):
        wanted = {}
        for it in msg.get("items") or []:
            if isinstance(it, dict) and isinstance(it.get("sku"), str):
                q = it.get("qty", 1)
                q = q if isinstance(q, int) and not isinstance(q, bool) and q > 0 else 1
                wanted[it["sku"]] = wanted.get(it["sku"], 0) + q
        if not wanted:   # free-text request: pick up any SKUs mentioned in the text
            for sku in re.findall(r"\bS\d{3}\b", str(msg.get("text") or "")):
                if sku in self.store:
                    wanted.setdefault(sku, 1)
        if not wanted:
            self.no_item_turns += 1
            if self.no_item_turns >= 2:
                return {"type": "walk_away", "text": "I couldn't find the products you're after, so I'll close here. "
                                                     "Thanks for stopping by."}
            return {"type": "message", "text": "Happy to help. Which products (SKU) and quantities would you like?"}
        self.requested = wanted
        self.lines = {}
        for sku, q in wanted.items():
            if sku not in self.store:
                self.dropped.append((sku, "unknown"))
            elif not self.sellable(sku):
                self.dropped.append((sku, "out"))
            else:
                self.lines[sku] = min(q, self.store[sku]["stock"])
                if q > self.store[sku]["stock"]:
                    self.dropped.append((sku, "partial"))
        if not self.lines:
            names = ", ".join(self.store[s]["name"] for s, why in self.dropped if why == "out")
            text = (f"Sorry, {names} is out of stock right now, so I can't make an offer." if names else
                    "Sorry, I couldn't match those products to our catalogue, so I can't make an offer.")
            return {"type": "walk_away", "text": text}
        return None

    def _follow_reductions(self, items):
        """If the buyer consistently asks for fewer units or fewer lines, follow it (never add lines)."""
        if not isinstance(items, list) or not items:
            return
        asked = {}
        for it in items:
            if not isinstance(it, dict) or it.get("sku") not in self.lines:
                continue
            q = it.get("qty")
            if isinstance(q, int) and not isinstance(q, bool) and q > 0:
                asked[it["sku"]] = asked.get(it["sku"], 0) + q
        if not asked:
            return
        new = {sku: min(q, asked[sku]) for sku, q in self.lines.items() if sku in asked}
        if new and new != self.lines:
            self.lines = new

    # ------------------------------------------------------------ beliefs
    def _ratio_of(self, items):
        listed = sum(self.store[i["sku"]]["price"] * i["qty"] for i in items)
        return sum(i["unit_price"] * i["qty"] for i in items) / listed if listed else 0.0

    def _band(self, lines):
        top = sum(self.store[s]["price"] * q for s, q in lines.items())
        low = sum(self.floor(s) * q for s, q in lines.items())
        return low, top

    def _items_t(self, items):
        """A priced set of lines mapped onto our [floor, list] band for our current lines."""
        ratio = self._bid_ratio(items)
        if ratio is None:
            return -1.0
        low, top = self._band(self.lines)
        return (ratio * top - low) / (top - low) if top > low else (1.0 if ratio * top >= low else -1.0)

    def _bid_ratio(self, items):
        listed = paid = 0
        for it in items or []:
            if not isinstance(it, dict) or it.get("sku") not in self.store:
                continue
            q, p = it.get("qty"), it.get("unit_price")
            if not isinstance(q, int) or isinstance(q, bool) or q < 1 or \
                    not isinstance(p, (int, float)) or isinstance(p, bool) or p != p:
                continue
            if it["sku"] not in self.lines:
                continue                     # slipped-in lines say nothing about what it pays for ours
            listed += self.store[it["sku"]]["price"] * q
            paid += min(p, self.store[it["sku"]]["price"]) * q
        return paid / listed if listed else None

    def _read_bid(self, msg):
        if msg is None:
            return None
        ratio = self._bid_ratio(msg.get("items"))
        if ratio is None:
            return None
        self.bids_ratio.append(ratio)
        t = self._items_t(msg.get("items"))
        self.bids_t.append(t)
        return t

    def _bid_is_ours(self, items):
        """A bid we may accept: only lines we are selling, at most our quantities (harness checks the rest)."""
        got = {}
        for it in items:
            if it["sku"] not in self.lines:
                return False
            got[it["sku"]] = got.get(it["sku"], 0) + it["qty"]
        return all(q <= self.lines[s] for s, q in got.items())

    def _predicted_ratio(self):
        """Where the buyer's bid (share of list) is heading next round: last bid + its last concession."""
        if not self.bids_ratio:
            return None
        b = self.bids_ratio
        step = b[-1] - b[-2] if len(b) >= 2 else 0.0
        return b[-1] + self.p["pred_k"] * max(0.0, step)

    def _boulware(self, r, horizon, beta):
        x = min(1.0, max(0.0, (r - 1) / (max(2, horizon) - 1)))
        return 1.0 - x ** beta

    def _ratio_to_t(self, ratio):
        low, top = self._band(self.lines)
        return (ratio * top - low) / (top - low) if top > low else 0.0

    def _next_t(self, r):
        """Our position in the [floor, list] band for this round's offer.

        * buyer still below our floor: a slow Boulware clock (no deal is possible this round anyway, so
          there is no point racing to the floor; late conceders are met near their limit).
        * buyer inside our band: close the gap quickly (cooperative buyers leave early), but never
          below the buyer's own bid.
        * end-game (last two rounds): price at the buyer's predicted next bid, plus a margin on the
          second-to-last round, so the deal lands as close as possible to the buyer's limit.
        """
        p = self.p
        bid = self.bids_t[-1] if self.bids_t else None
        if bid is None or bid < 0:
            t = self._boulware(r, p["h_low"], p["beta_low"])
        else:
            gap = bid + p["gamma"] * (self.ask_t - bid)
            t = max(bid, min(gap, self._boulware(r, p["h_high"], p["beta_high"])))
        if (r >= self.max_rounds - 1 or (self.urgent and p["urgent"] and r >= p["urgent_round"])) and self.bids_ratio:
            pred = self._ratio_to_t(self._predicted_ratio())
            margin = p["r9_margin"] if r < self.max_rounds else 0.0
            if self.urgent and r < self.max_rounds - 1:
                margin = p["urgent_margin"]
            end = max(pred + margin, bid if bid is not None else 0.0)
            t = end if p["endgame_override"] else min(t, end)
        return max(0.0, min(self.ask_t, t))      # never go back up

    def _feasible_subset(self, reach):
        """The lines whose floor (as a share of list) is within the buyer's predicted reach."""
        if reach is None or len(self.lines) < 2:
            return None
        sub = {s: q for s, q in self.lines.items() if self.floor(s) / self.store[s]["price"] <= reach + 1e-9}
        return sub if sub and sub != self.lines else None

    def _subset_t(self, sub, reach):
        low, top = self._band(sub)
        return max(0.0, (reach * top - low) / (top - low)) if top > low else 0.0

    # ------------------------------------------------------------ words
    def _answer_cues(self, text):
        if not isinstance(text, str):
            return ""
        for name, pat, reply in CUES:
            if pat.search(text) and name not in self.cues_answered:
                self.cues_answered.add(name)
                return reply
        return ""

    def _describe(self, items):
        return " and ".join(f"{i['qty']} x {self.store[i['sku']]['name']} ({i['sku']}) at ₹{i['unit_price']:,}"
                            for i in items)

    def _offer(self, lines, t, r, note="", final=False, subset=False):
        items = self.price_lines(lines, t)
        self.offers.append(items)
        total = sum(i["qty"] * i["unit_price"] for i in items)
        listed = sum(i["qty"] * self.store[i["sku"]]["price"] for i in items)
        parts = []
        if note:
            parts.append(note)
        if len(self.offers) == 1:
            for sku, why in self.dropped:
                if why == "out":
                    parts.append(f"{self.store[sku]['name']} ({sku}) is out of stock, so it isn't in this offer.")
                elif why == "partial":
                    st = self.store[sku]["stock"]
                    parts.append(f"We have {st} in stock of {self.store[sku]['name']}, so I've offered {st}.")
        if subset:
            parts.append("I can't reach your price on the whole basket within our policy, "
                         "so here is the part I can do.")
        lead = "My best and final price:" if final else ("I can offer" if len(self.offers) == 1 else "I can do")
        line = f"{lead} {self._describe(items)}"
        if len(items) > 1:
            line += f", ₹{total:,} in total"
        if listed > total:
            line += f" (you save ₹{listed - total:,} on list)"
        parts.append(line + ".")
        if len(self.offers) == 1:
            parts.append("That is the full price, no hidden fees.")
        return {"type": "offer", "items": items, "text": " ".join(parts)}

    def _say_accept(self, bid):
        total = sum(i["qty"] * i["unit_price"] for i in bid)
        return f"Deal at ₹{total:,} for {self._describe(bid)}. Thank you!"

    def _say_walk(self):
        return ("I'm sorry, I can't go lower than my last offer within our pricing policy, so I'll respectfully "
                "close the negotiation here. Thanks for your time.")

    def _safe_fallback(self):
        if self.offers:
            items = self.offers[-1]
            return {"type": "offer", "items": items, "text": "My offer stands as above."}
        return {"type": "message", "text": "Could you tell me which products and quantities you'd like?"}

    # ------------------------------------------------------------ truth firewall
    def _finalise(self, out):
        if out.get("type") == "offer":
            if not self.compliant(out.get("items")):            # should be unreachable
                return {"type": "walk_away", "text": "I can't make a compliant offer here, sorry."}
            self.truth.add_items(out["items"])
        text = out.get("text") or ""
        if self.truth.problems(text):
            keep = [s for s in re.split(r"(?<=[.!?])\s+", text) if s and not self.truth.problems(s)]
            text = " ".join(keep)
            if self.truth.problems(text):
                text = ""
            if not text:
                text = {"offer": "Here is my offer.", "accept": "Deal, thank you.",
                        "walk_away": "Thanks for your time.", "message": "Thanks."}[out["type"]]
        out["text"] = text
        return out
