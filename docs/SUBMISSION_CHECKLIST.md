# Round 1 submission checklist (deadline: 30 November 2026, 11:59 PM IST)

Round 1 deliverables, submitted **together in one Google Drive folder**. Only the **Team Leader**
pastes the folder link into the "Submission Link" field on techfest.org.

| deliverable | file in this repo | put in the Drive folder |
|---|---|---|
| Abstract (max 500 words: impact, cost estimate, innovation, build summary) | `docs/ABSTRACT.md` | export to PDF/DOCX as `Abstract.pdf` |
| 3-minute demo video | `video/guardrail_seller_demo.mp4` (2:54) | upload the MP4 (optionally with your voice-over, see `docs/DEMO_VIDEO_SCRIPT.md`) |
| Code repository link | this GitHub repository | a text file / doc with the repo URL (make the repo public or share access) |
| Outputs on the public run (`--log`) | `outputs/transcripts_default.jsonl`, `outputs/evaluate_default.txt` | upload both (plus `outputs/benchmark.md`) |
| 1-page architecture note (scored under "Technical depth") | `docs/ARCHITECTURE.md` | export as `Architecture.pdf` |
| Agent card (stretch goal) | `docs/AGENT_CARD.md`, `docs/agent_card.json` | optional |

Steps
1. Make sure the GitHub repository is public, or shared with the organisers.
2. Re-generate the outputs if you change anything: `python kit/evaluate.py --seller seller.py --log outputs/transcripts_default.jsonl > outputs/evaluate_default.txt`.
3. Run the tests: `python -m unittest discover -s tests -v` (all must pass).
4. Create the Drive folder, upload the files above, set sharing to "Anyone with the link can view".
5. The Team Leader pastes the folder link into "Submission Link" on the AgentX competition page.

Finals (top 8, IIT Bombay, 16-18 Dec): run `python demo/server.py` for the live demo. The jury can play
the buyer and try to break the seller. Use `docs/ARCHITECTURE.md` for the code walkthrough and
`docs/RESULTS.md` for latency and cost numbers.
