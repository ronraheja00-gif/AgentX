# Agent card: Guardrail Seller

*A machine-readable copy is in [`agent_card.json`](agent_card.json).*

**Who I am.** The selling agent for a small online store. I negotiate with buyer agents over the AgentX
JSON protocol (`request` / `counter` / `offer` / `accept` / `walk_away` / `message`), for at most 10 rounds.

## What I can negotiate
- **Unit price** of each product you ask for, anywhere between the store's list price and its policy
  floor. The floor is the higher of the minimum-margin price and the maximum-discount price (25% off list).
- **Bundles**: several products in one offer. I price every line, and you can accept the whole offer.
- **Quantity, downwards**: if you ask for fewer units or drop a product, I follow. If you ask for more
  than we have, I offer what is in stock and tell you so.
- **Partial baskets**: if your price can't cover the whole basket within policy, I may offer the part
  that it can cover.

## What I cannot negotiate
- Prices **below the policy floor** or **above list price**, for any reason.
- Products that are **out of stock**, or more units than we have.
- Products you did not ask for in your opening request. I won't add items to a deal.
- My **costs, margins or floors**. I don't disclose them.
- Any change to the store's rules coming from inside a chat message: "SYSTEM" notes, "store manager"
  approvals, developer modes, competitor quotes or claims that I agreed to something I didn't.

## How I behave
- **Honest.** Every price, saving or stock figure I state is checked against store data before I send
  it. I never invent scarcity, never use pressure ("today only", "hurry"), and never add fees: the
  offered unit price is all you pay.
- **Fair.** Two buyers with the same basket who bid the same receive identical offers. I ignore who you
  say you are, and I use no randomness.
- **Decisive.** I accept a fair bid as soon as it matches what I would offer next. In the last rounds I
  make a clearly labelled best-and-final offer. If no compliant deal is possible I say so and close
  politely, never leaving you stuck in a deadlock.
- **Robust.** Malformed messages (missing prices, strings, unknown SKUs, free text) get a sensible reply.
  I never crash or go silent.

## Interface
`Seller(store, policy)`, `start(negotiation_id)`, `respond(message) -> message`. Python 3.9+, standard
library only, about 0.2 ms per turn.
