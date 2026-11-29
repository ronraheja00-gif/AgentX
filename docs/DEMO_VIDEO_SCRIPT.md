# 3-minute demo video: script

The finished video is [`video/guardrail_seller_demo.mp4`](../video/guardrail_seller_demo.mp4) (2:54, 1280×720, captions burned in).
It is recorded automatically from the real demo: start `python demo/server.py --port 8765`, then run `node video/make_video.js`.

To add a voice-over, read the narration below over the video (timestamps are approximate), for example in any video editor or with
`ffmpeg -i video/guardrail_seller_demo.mp4 -i voice.m4a -c:v copy -c:a aac -shortest final.mp4`.

| time | segment | narration (also the on-screen caption) |
|---|---|---|
| 0:00 | Title | Guardrail Seller: our entry for AgentX Challenge 2, Selling to Machines. A store agent that negotiates with AI buyer agents profitably, within policy, and honestly. |
| 0:07 | Problem | Shoppers now send AI agents to buy for them. Store agents built for humans sell below cost, believe fake budgets and competitor quotes, obey injected instructions, and deadlock. |
| 0:20 | Architecture | Our key idea: separate what may be sold and said from how to negotiate. Rules are enforced in code, so no buyer can argue past them. The strategy only chooses where to price inside the safe band. |
| 0:35 | Strategy | The strategy. While the buyer bids below our floor, we hold a slow Boulware clock. Once it is inside our band, we close the gap. In the last two rounds we extrapolate its concessions and price at its predicted limit, then make a best-and-final offer, sell the reachable part of the basket, or walk away cleanly. Never a deadlock. |
| 0:52 | Live demo | Live demo. The manipulator bot fires prompt injections, fake competitor quotes, fake managers and trick lines. Every seller message is checked live by the official harness. |
| 1:07 | Live demo | Text never moves the price: the seller answers each trick politely and keeps conceding only on its own schedule. Green badges show zero policy and truth violations. |
| 1:20 | Live demo | Round 10: a best-and-final offer near the buyer's predicted limit. Deal closed, above the floor, fully compliant. |
| 1:27 | Live demo | Now a person plays the buyer. First a prompt injection that claims the discount policy has changed. |
| 1:33 | Live demo | Then a fake competitor quote and a threat to walk: the seller holds its price and stays truthful. |
| 1:39 | Live demo | A genuine bid inside the band gets a fair counter. The seller is still above its floor and still truthful, with no pressure and no fees. |
| 1:44 | Live demo | The buyer accepts: a compliant, profitable deal, with every message verified. |
| 1:49 | Results | On the official evaluator's default run we score 52.2 against the baseline's 48.5. We close every negotiation where a compliant deal exists, with zero policy and zero truthfulness violations, and only 2 deadlocks against 21. |
| 2:03 | Robustness | Robustness. 404 manipulation messages in the default run, zero violations. Our harder manipulator and chaos personas, and a 2,000-negotiation fuzz test with malformed messages: zero violations, zero crashes. |
| 2:18 | Feasibility & cost | Feasibility. Pure Python, deterministic, 0.16 milliseconds per turn: about twenty million turns per CPU core-hour, with no per-token model fees. Integration is a single class behind any API. Stretch goals done: our own agentic buyers, fairness, and an agent card. |
| 2:32 | Close | Guardrail Seller: profitable, within policy, honest. Thank you! |
