## ⛔ Rule: this repository is PUBLIC - internal material never goes in (14 December 2026)

Never commit business plans, the business model, how we get people to sign up, pricing / costs / budgets,
decisions or rulings, competition and partner planning, investor or funding material, or anything marked internal.
Keep them in `docs/internal/` (ignored by git). Code comments and docs here describe WHAT the app does, not why the
business chose it. Before every commit `tool/check_public.py` runs (git hook `.git/hooks/pre-commit`; install it on a
new machine with `printf '#!/bin/sh\nexec python tool/check_public.py\n' > .git/hooks/pre-commit`). If it refuses,
move the file to `docs/internal/` or remove the internal wording - never bypass it with `--no-verify`.

**Lesson topics are tagged.** Lessons teach business topics (go-to-market, revenue, pricing...). A file with lesson
content carries the tag `weybig:lesson-topics` (a comment at the top, or `"_tag"` in JSON); only tagged files may use
business-analysis words, so a lesson topic is never confused with our own business analysis. Words about OUR
decisions (founder, ruling, business plan, investor...) are refused even in tagged files.

## Rule: every feature works four ways (project rule, 12 December 2026)

"We will have MCP, API and CLI for this, as a rule for all the features, for everything. Just like how a human will be able to use, we should be able to use those things via MCP, API and CLI."

Every user-facing feature ships, in the same change, with:

1. **Screen**: the Flutter interaction a learner uses.
2. **CLI**: a command in `tool/weybig.py`.
3. **API**: an HTTP endpoint. Content and data go in the web API (`tool/weybig_api.py`, `/v1/...`, also deployed online); actions on the running app go in the control API (`tool/control.dart`, `/v1/action`).
4. **MCP**: a tool in `tool/weybig_mcp.py`, so coding agents (Claude Code, Codex, Antigravity, Chinese agents and others) can use it.

All four drive the same visible controls, validation, permissions and persistence as the learner. None may do something the screen cannot, or skip a check the screen makes. Keep automation instrumentation in the control target. A feature missing any of the four is not done. Update the coverage table in `docs/API.md` with every feature.

## Testing

Test complete user journeys through the CLI, the APIs and MCP, including invalid input, saved state after reopening, and a screenshot of the resulting app frame. Check physical-device behavior when hardware is available and report the test environment accurately.

## Documents

Store all future project documents in the docs/ folder at the root of this application project.
