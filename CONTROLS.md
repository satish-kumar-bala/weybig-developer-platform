# Pilot screen controls

The control target runs the same Flutter app, navigation, exercises and notebook as the normal entry point. It adds an authenticated HTTP server bound to the device loopback interface. Use a test device or profile because saving an experiment updates its local notebook slot.

## Start on Android

From the project root in PowerShell, connect a USB debugging device and run:

```powershell
$env:WEYBIG_CONTROL_TOKEN = [guid]::NewGuid().ToString('N')
adb forward tcp:8778 tcp:8778
flutter run -d <device-id> -t tool/control_app.dart --dart-define="CONTROL_TOKEN=$env:WEYBIG_CONTROL_TOKEN"
```

Use the same token in the shell running the client. If adb is outside PATH, use the platform-tools executable from the Android SDK in android/local.properties. A second terminal can also run Flutter first and the CLI afterwards using Flutter's detach command. The ordinary app entry point has no control server.

## CLI

```powershell
python tool/weybig.py state
python tool/weybig.py open automation
python tool/weybig.py set hypothesis "Temperatures from 29 degrees trigger an alert"
python tool/weybig.py set input 29
python tool/weybig.py run
python tool/weybig.py set findings "Both warm readings raised alerts"
python tool/weybig.py save
python tool/weybig.py screenshot greenhouse.png
python tool/weybig.py back
python tool/weybig.py open retrieval
```

Each action returns the resulting screen state. The three lab IDs are `retrieval` (Find the right note), `automation` (Set a temperature alert) and `ads` (Pick the winning ad). Use `retry` when the studio displays its notebook-loading error. Reopen an exercise to read its saved input, hypothesis, findings and computed result. Editing the input requires running the experiment again before saving. The screenshot is a PNG of the current Flutter viewport, excluding the operating system keyboard, system bars and permission dialogs.

## HTTP API

Send the header `Authorization: Bearer <token>` on every request to `http://127.0.0.1:8778`.

| Request | Response |
| --- | --- |
| GET /v1/state | Studio exercises and bookmarks, or current experiment fields and result |
| POST /v1/action | Resulting screen state. Send a JSON object with an action listed below. |
| GET /v1/screenshot | PNG image bytes |

Action bodies use `{"action":"open","id":"automation"}`, `{"action":"set","field":"input","value":"29"}`, or a single action name in the same JSON envelope for run, save, back, or retry. Available editable fields are hypothesis, input and findings. Errors use HTTP 400 for invalid actions, 401 for authentication and 409 for an unavailable control or concurrent operation.

## Verification

Run `flutter test --no-pub` to exercise the CLI through a real HTTP socket against rendered Flutter screens. The suite checks both passing and failing inputs, editing, saving, navigating away, reopening and PNG capture. The host test uses an in-memory preferences implementation. To retain its screenshots, set WEYBIG_CAPTURE_DIR to an existing output directory. Check on-device persistence by saving, terminating the app, restarting the same installation, reopening the exercise and checking its fields. Remove the USB forward with `adb forward --remove tcp:8778` after testing.


## Academies and hackathons

Use `choose basics` (Practice), `choose hackathons`, or `choose help` from the bottom navigation, then `choose <item-id>`. State lists visible items and resource IDs. Use `choose answer-0` or `choose answer-1` for lesson checks. In a practice event, use `set evidence "your finding"` and `choose draft`. Use `choose <tool-id>` to open a resource or lab, and `back` to navigate. External HTTPS resources open outside the app. The corresponding API actions are `{"action":"choose","id":"basics"}` and `{"action":"set","field":"evidence","value":"your finding"}`. Screenshots use the existing endpoint.

On an activity, use `choose pause`, `choose resume`, or `choose delete`. Delete opens a confirmation. Use `choose confirm` or `choose cancel`. All use the existing HTTP choose action and operate on the current activity only.

## Marketing, help and resources (12 December 2026)

The bottom navigation has four tabs: `choose basics`, `choose hackathons`, `choose marketing`, `choose help`. On Hackathons and Marketing, the state includes the live `competition`; `choose register` opens its weybig.com page (if no browser opens, the address is copied and shown in `message`). Marketing topics work like Practice lessons (`choose answer-0`), and their state adds `task` and `deliverable`.

In Help, `choose help-<topic-id>` opens or closes a topic; the state lists all topics in `guide` and the open ones in `open`.

Under each web resource, `choose copy-<resource-id>` copies its link and `choose report-<resource-id>` opens an email to contact@weybig.com with the details. Results appear in `message`.

Catalog commands need no running app: `python tool/weybig.py overview`, `list <section>`, `get <section> <id>` and `check-links`. Coding agents use the same through the MCP server: see docs/AGENT_API.md.

## Account and coding agents (12 December 2026)

The account icon (top right) opens Account: `choose account`. No sign-in is needed. Connect an agent: on the computer run `python tool/weybig.py login --start --name "Claude Code"`, then in the app `set agent-code <code>` and `choose connect`, then `python tool/weybig.py login --finish`. Other controls: `choose refresh`, `choose disconnect-<id>`, `set email`, `choose send-code`, `set code`, `choose verify`, `choose change-email`, `choose sign-out`, `choose delete-account` then `choose confirm` or `choose cancel`. Account commands for agents: `login`, `whoami`, `agents`, `disconnect`, `logout`. Staff: `cost`. Full table: docs/API.md.
