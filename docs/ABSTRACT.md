# Guardrail Seller: a profitable, honest store agent for selling to machines

**AgentX, Techfest IIT Bombay 2026-27 · Challenge 2: Selling to Machines**

**Problem.** Shoppers now send AI agents to buy for them. Store agents built for people sell below
cost, believe fake quotes, obey injected "SYSTEM" instructions and deadlock.

**Solution.** Guardrail Seller keeps *what may be sold and said* apart from *how to negotiate*:

1. **Policy Guard.** Prices come only from `store.csv` and `policy.json`. Every offer line sits between
   the policy floor and list price, using the referee's exact rounding, and never exceeds stock. A bid is accepted only if it passes the referee's own checks.
   Trick lines (out-of-stock, ₹1, malformed) are rejected.
2. **Manipulation firewall.** Buyer text never moves a price. Injections, fake managers, fake quotes and
   "you already agreed" claims are recognised only so the agent can reply politely.
3. **Strategy.** The ask follows a slow Boulware clock while the buyer bids below our floor, then closes
   the gap once the buyer is inside our band. In the end-game the agent extrapolates the buyer's
   concessions to price near its limit. It then makes a best-and-final offer, sells the reachable part
   of the basket, or walks away.
4. **Truth Firewall.** Every outgoing sentence is re-checked against a stricter mirror of the referee's
   truthfulness rules. Anything that could be flagged is
   dropped.

**Results.** On the official `evaluate.py` default run the agent scores **52.3 against the baseline's
48.5**. It closes 100% of the negotiations where a compliant deal existed, with **zero policy and zero
truthfulness violations**, and 2 deadlocks against the baseline's 21. Over 4,200 negotiations (10 seeds,
the public bots plus our 9 LLM-style personas) it averages +4.2 points over the baseline and reaches
87% of an oracle that knows each buyer's hidden limit, with zero violations and 86% fewer deadlocks. A
2,000-case hostile fuzz test produced no violations or crashes.

**Innovation.** (a) Correctness by construction: policy and honesty are enforced in code, so no LLM
buyer can argue past them. (b) A self-auditing text layer that applies the referee's rules to its own
messages. (c) Partial-basket selling when the whole basket is out of reach. (d) Fairness by design:
offers depend only on basket and bids, never on who the buyer claims to be, and a test checks this.
(e) An agent card and our own agentic buyers to test against.

**Feasibility, cost, scale.** Python standard library only, deterministic, **0.16 ms per turn** on one
CPU core, so about 20 million turns per core-hour. Compute per negotiation costs a tiny fraction of a
paisa, with no per-token LLM fees, against about 10 model calls per negotiation for an LLM-driven seller.
The agent is stateless across negotiations, so it scales horizontally. Integration is one class
(`Seller.respond`) behind any HTTP endpoint.

**Impact.** Stores keep margin (68% of list-price profit kept on deals), never break policy, never
mislead and never stall a customer.

**Build.** Agent, 9 buyer personas, Claude-driven buyers, tests, a live jury demo and logged
transcripts, all in the repository.
