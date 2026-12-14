# Weybig Developer: API, CLI and MCP

12 December 2026. Rule (AGENTS.md): everything a person can do in the app, a program can do through the CLI, an API and MCP.

## The four ways in

| Way in | What it is | Who uses it | Where |
| --- | --- | --- | --- |
| Screen | The Flutter app | Learners | Phone |
| CLI | `python tool/weybig.py ...` | People and scripts in a terminal | This project |
| API | Plain HTTP + JSON | Any program or AI agent that can fetch a web address: websites, scripts, Excel, Claude Code, Codex, Antigravity, MiniMax, Kimi, Qwen Code, Trae and others | Web API `tool/weybig_api.py`, control API `tool/control.dart` |
| MCP | A plug made only for AI agents | Agents that support MCP | `tool/weybig_mcp.py` |

There are two APIs:

- **Web API** (`/v1/...`): reads the app's content. Public, read-only, no key. **Live at https://xg5fvfrykcq7d2kydlhhtvzgfm0jfepc.lambda-url.ap-south-1.on.aws/v1** (AWS Lambda, Mumbai, function `weybig-developer-api`, deployed 12 December 2026 with `python deploy/deploy_api.py`; run it again after changing the content or the API). It also runs on this computer.
- **Control API** (`POST /v1/action` on port 8778): drives a running test build of the app, control by control, with a token. Used for testing and by agents on the developer's machine.

## Web API

Live: `https://xg5fvfrykcq7d2kydlhhtvzgfm0jfepc.lambda-url.ap-south-1.on.aws/v1`. On this computer: `python tool/weybig_api.py` (address `http://127.0.0.1:8790/v1`).

| Request | Answer |
| --- | --- |
| `GET /v1` | What the app contains, and the list of endpoints |
| `GET /v1/{section}` | Items in a section: `basics`, `hackathons`, `marketing`, `help`, `competitions`, `resources` |
| `GET /v1/{section}/{id}` | One item in full, with its free resources |
| `GET /v1/resources/{id}/check` | Visits one resource link now: `ok`, `check-in-browser` (the site blocks scripts) or `broken` |
| `GET /v1/openapi.json` | Machine-readable description (OpenAPI 3.1) for tools and agents |

Errors: unknown section or id → 404 with `{"error": "..."}`; anything other than GET → 405. Text is UTF-8 (the ₹ sign comes through as is). Any website may call it (CORS open).

Examples:

```
curl https://xg5fvfrykcq7d2kydlhhtvzgfm0jfepc.lambda-url.ap-south-1.on.aws/v1/marketing
curl https://xg5fvfrykcq7d2kydlhhtvzgfm0jfepc.lambda-url.ap-south-1.on.aws/v1/marketing/ads
curl https://xg5fvfrykcq7d2kydlhhtvzgfm0jfepc.lambda-url.ap-south-1.on.aws/v1/competitions/hackathon
```

## Every control, four ways

App controls need the test build running and `WEYBIG_CONTROL_TOKEN` set. Control API: `POST /v1/action` with the JSON shown. MCP: tool `weybig_app_action` with the same JSON.

| On screen | CLI | Control API and MCP |
| --- | --- | --- |
| Bottom tabs: Practice, Hackathons, Marketing, Help | `choose basics` / `hackathons` / `marketing` / `help` | `{"action":"choose","id":"marketing"}` |
| Open a lesson, challenge or marketing topic | `choose <id>` | `{"action":"choose","id":"ads"}` |
| Pick a quiz answer | `choose answer-<n>` | `{"action":"choose","id":"answer-0"}` |
| Register on weybig.com | `choose register` | `{"action":"choose","id":"register"}` |
| Open a free resource | `choose <resource id>` | `{"action":"choose","id":"mkt-ad-library"}` |
| Copy link | `choose copy-<id>` | `{"action":"choose","id":"copy-mkt-ad-library"}` |
| Report a problem | `choose report-<id>` | `{"action":"choose","id":"report-mkt-ad-library"}` |
| Open or close a help topic | `choose help-<id>` | `{"action":"choose","id":"help-labs"}` |
| Open a lab | `open <lab>` | `{"action":"open","id":"ads"}` |
| Type in a lab field | `set <hypothesis\|input\|findings\|evidence> <text>` | `{"action":"set","field":"input","value":"B"}` |
| Run the lab | `run` | `{"action":"run"}` |
| Save | `save` | `{"action":"save"}` |
| Save practice draft (hackathon) | `choose draft` | `{"action":"choose","id":"draft"}` |
| Pause / Resume | `choose pause` / `choose resume` | `{"action":"choose","id":"pause"}` |
| Delete saved work, then confirm or cancel | `choose delete`, then `choose confirm` / `choose cancel` | `{"action":"choose","id":"delete"}` |
| Back arrow | `back` | `{"action":"back"}` |
| Retry opening notebook (after a storage error) | `retry` | `{"action":"retry"}` |
| See the screen | `state`, `screenshot <file>` | `GET /v1/state`, `GET /v1/screenshot`; MCP `weybig_app_state`, `weybig_app_screenshot` |

Account, coding agents, work and competitions (no sign-in to use the app; email required to connect an agent or enter a competition):

| On screen (account icon, top right) | CLI | API | MCP |
| --- | --- | --- | --- |
| Open Account | `choose account` | (app screen) | `weybig_app_action` choose account |
| Connect an agent: type the code, Connect | agent side: `login --start`, then `login --finish` (or `login` to wait) | `POST /v1/login/code`, `POST /v1/login/approve`, `POST /v1/login/token` | `weybig_login`, `weybig_login_finish` |
| Connected devices and agents, Refresh, Disconnect | `agents`, `disconnect <id>` | `GET /v1/me/agents`, `DELETE /v1/me/agents/{id}` | `weybig_agents`, `weybig_disconnect` |
| Who am I | `whoami` | `GET /v1/me` | `weybig_me` |
| Your email: type, Email me a code, type code, Continue | `set email`, `choose send-code`, `set code`, `choose verify` | `POST /v1/auth/email/start`, `POST /v1/auth/email/verify` | `weybig_app_action` |
| Sign out (only with an email) / agent logout | `choose sign-out` / `logout` | `DELETE /v1/me/agents/current` | `weybig_logout` |
| Delete my account, confirm | `choose delete-account`, `choose confirm` | `DELETE /v1/me` with `confirm` (email, or DELETE) | `weybig_app_action` (an agent may not delete the account) |
| Sync now (and on every app open) | `choose sync` | `GET/DELETE /v1/me/inbox`, `PUT /v1/me/snapshot` | - |
| (agent) see the phone's work | `work` | `GET /v1/me/work` | `weybig_work` |
| (agent) answer, draft, pause, resume, delete | `work answer|draft|pause|resume|delete ...` | `POST /v1/me/inbox` | `weybig_work_change` |
| Competitions tab | `choose competitions`; `competitions` | (catalog) | `weybig_overview` |
| Register on weybig.com (opens the page) | `choose register-<id>` | - (registration is on the website) | - |
| Sign in with my email to see it | `choose signin-<id>` | `POST /v1/auth/email/start`, `/verify` | `weybig_login` |
| Your registration (leader or member, team, members, registered / withdrawn) | `registrations` | `GET /v1/me/registrations` | `weybig_registrations` |
| Withdraw (leader) / Leave the team (member, = decline), confirm | `choose leave-<id>`, `choose confirm` | `DELETE /v1/me/registrations/{id}` (app key only) | `weybig_app_action` |
| Follow @weybig12 on Instagram | `choose instagram` | - | - |
| The competition now: stage, rounds, finalist, results, appeal, certificate | `competition <id>` | `GET /v1/me/competitions/{id}` | `weybig_competition` |
| Start the round / Continue (timed, one attempt per team) | `choose round-<round>` | `POST /v1/me/competitions/{id}/rounds/{round}/start` (app key only) | `weybig_app_action` |
| Send my answers | `choose send`, `choose confirm` | `POST /v1/me/competitions/{id}/rounds/{round}/answers` (app key only) | `weybig_app_action` |
| Submit / Change my submission (receipt) | `choose round-<round>`, `choose submit` | `POST /v1/me/competitions/{id}/rounds/{round}/submission` (app key only) | `weybig_app_action` |
| Send an appeal (one per team, after results) | `choose appeal-<id>` | `POST /v1/me/competitions/{id}/appeal` (app key only) | `weybig_app_action` |
| Results (public) | `results <id>` | `GET /v1/results/{id}` | `weybig_results` |
| Older in-app entries (kept for old app versions) | `enter <id>`, `entries` | `POST`/`GET /v1/me/entries` | `weybig_enter`, `weybig_entries` |
| Details on weybig.com | `choose details-<id>` | (link) | `weybig_app_action` |
| Staff: cost and usage | `cost [--month YYYY-MM]` | (owner page, later) | `weybig_cost` |

Content, without the app:

| Need | CLI | Web API | MCP |
| --- | --- | --- | --- |
| What the app contains | `overview` | `GET /v1` | `weybig_overview` |
| Items in a section | `list <section>` | `GET /v1/{section}` | `weybig_list` |
| One item | `get <section> <id>` | `GET /v1/{section}/{id}` | `weybig_get` |
| Check resource links | `check-links` | `GET /v1/resources/{id}/check` | `weybig_check_links` |

`test/test_control_coverage.py` reads the app's code and fails if a new button, tile or field has no command, so a control cannot be added without one.

## Using it from coding agents

**Any agent, including Chinese agents (MiniMax Agent, Kimi, Qwen Code, Trae, Tongyi Lingma and others):** give it the web API address and ask, for example: "Read https://xg5fvfrykcq7d2kydlhhtvzgfm0jfepc.lambda-url.ap-south-1.on.aws/v1/openapi.json, then list the Weybig marketing topics and plan the paid ads practice task." This works for agents on a computer and for web-only agents, because the address is public.

**Agents that support MCP:** setup files are already in the project. Claude Code reads `.mcp.json`, Codex `.codex/config.toml`, Antigravity `.agents/mcp_config.json`. Other MCP agents use the usual format: command `python`, argument `tool/weybig_mcp.py`. Details are in `docs/AGENT_API.md`.

## What is proven

| Check | Result |
| --- | --- |
| Web API: every section and item, errors, OpenAPI, AWS entry (`test/test_web_api.py`) | Passed, 7 tests |
| Every control has a command (`test/test_control_coverage.py`) | Passed, and it caught a test button added without one |
| CLI, control API and MCP driving the app on a phone (moto g06 power, Android 15) | 24 of 24 checks passed |
| Claude Code sees the MCP server | Connected |
| Codex, Antigravity and the Chinese agents | Not tried: none is installed on this computer |
| Web API online (all 97 items, errors, ₹ text, link check, OpenAPI on the live address) | Passed, 12 December 2026 |
| Load limit | This AWS account runs at most 10 requests at once, shared with the event sign-ups and the Ekko gate. Heavy traffic would slow those too. Raising the account limit is a free request to AWS Support |

## Guided practice, 13 December 2026

| Screen | CLI | HTTP | MCP |
|---|---|---|---|
| Technical and marketing instructions | get basics agents, get hackathons robotics, get marketing social | GET /v1/{section}/{id} | weybig_get for the same section and ID |

The guide object provides output, steps, finish and project examples. Learn opens first. Use choose basics for technical lessons. The Help shortcut remains available. Existing controls handle quizzes, labs and draft saves. This version applies to the packaged catalog and local API until deployed.

| Lab controls | CLI | Control API | MCP |
|---|---|---|---|
| Open, fill, run, save | choose lab, choose sample, set input (one line per value), choose calculate, choose keep | POST /v1/action with choose and the matching id or set input | weybig_app_action with the same action and ID |

Use choose expected to toggle the sample result and choose <tool-id> to open a listed free resource. The control API and weybig_app_action take action choose and the same id.

All 30 topics include labGuide. Labs use local sample inputs and keep one local save per subject across the matching lesson and brief. Text previews are self-reviewed. No lab sends a competition entry.

## Beginner lessons and project navigation

| Screen | CLI | Control API | MCP |
|---|---|---|---|
| Learn the basics from a hackathon project | choose beginner, then back | POST /v1/action with {"action":"choose","id":"beginner"}, then {"action":"back"} | weybig_app_action with the same arguments |
| Read a lesson and its example | get basics robotics or get marketing ads | GET /v1/basics/robotics or /v1/marketing/ads | weybig_get with section and id |
| Read project requirements and lab instructions | get hackathons robotics | GET /v1/hackathons/robotics | weybig_get with section hackathons and id robotics |

Read body, guide.example (workedExample in Marketing), question and choices in order. The screen state returns example and shows feedback after a choice. A lesson ends with a correct answer. Projects use guide.needs, guide.output and guide.steps. For a lab, read labGuide.task and explanation, choose sample, choose calculate, then choose expected to compare. Follow tryNext and use set input to change the sample before another run. The robotics board visualises the same coordinates as the text output.


## Topics in Learn, Labs and Challenges

| Screen | CLI | HTTP | MCP |
|---|---|---|---|
| All 30 topics by stage | list learn, list labs, list challenges | GET /v1/learn, /v1/labs, /v1/challenges | weybig_list with the stage as section |
| Topic content | get labs content, get challenges social | GET /v1/labs/content, /v1/challenges/social | weybig_get with section and topic id |
| Select a tab or group | choose labs, choose group-marketing, choose content | POST /v1/action with action choose and each id in order | weybig_app_action with action choose and the same id |
| Local campaign drafts | choose challenges, choose group-marketing, choose social, set evidence "Draft text", choose draft | POST /v1/action with choose, set and choose in sequence | weybig_app_action with the same controls |

The first three tabs share the selected group. Use group-technical or group-marketing. Choose a topic by id. Labs opens its exercise directly. Challenges opens the project with a draft editor. Use choose beginner for the matching lesson. Pause, resume, delete, confirm and cancel use the same controls as technical projects. Marketing drafts are local to this phone. The account API continues to use basics, marketing and hackathons for existing synced work.

Legacy shortcuts basics, marketing and hackathons select a tab and group via the same controls. The legacy Automation project id practice is still accepted. Use automation in the new collections. Help retains the learn shortcut to its technical lessons page. The new collections are local until deployed.


## New topics on 13 December

| Screen | CLI | HTTP | MCP |
|---|---|---|---|
| Learn, Labs and Challenges for gtm, pmf, positioning, pricing and integration | get learn gtm, get labs pmf, get challenges integration | GET /v1/{stage}/{id} | weybig_get with section and id |
| Run a sample in the app | choose labs, choose group-marketing, choose gtm, choose sample, choose calculate | POST /v1/action with choose and each id in order | weybig_app_action using the same id sequence |

Use group-technical for integration. Change inputs with set input and run again. The catalog has 15 technical topics and 15 marketing topics per stage. No chat or reaction endpoints exist.
