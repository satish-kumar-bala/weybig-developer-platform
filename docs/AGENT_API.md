# Use Weybig Developer with a coding agent

Written 12 December 2026.

Weybig Developer has an API that AI coding agents can use: Claude Code, Codex, Google Antigravity, Cursor, or any agent that supports MCP (Model Context Protocol). The agent can read every lesson, challenge brief, marketing topic, help topic, competition and free resource, and check whether a resource link still works. With the control build running, it can also use the app like a person does.

You still check and understand what the agent produces. Competition entries must say how AI was used.

## What you need

- This project on your computer (`git clone`, or download it).
- Python 3.9 or newer. Type `python --version` to check. On macOS and Linux the command may be `python3`. If so, use `python3` in the setup below.
- Nothing else: the server has no packages to install.

## Quickest setup: open the project folder

The project already includes the setup files. Open the project folder in your agent:

| Agent | File in this project | What to do |
| --- | --- | --- |
| Claude Code | `.mcp.json` | Run `claude` in the project folder and approve the `weybig` server when asked. |
| Codex | `.codex/config.toml` | Mark the project as trusted. Codex reads project settings only in trusted projects. |
| Antigravity | `.agents/mcp_config.json` | Open the project folder as your workspace. |

## Add it yourself (any folder)

Use the full path to `tool/weybig_mcp.py` on your computer in place of `PATH/TO`.

Claude Code:

```powershell
claude mcp add weybig -- python PATH/TO/weybig-developer-platform/tool/weybig_mcp.py
```

Codex (`~/.codex/config.toml`, or run `codex mcp add weybig -- python PATH/TO/.../tool/weybig_mcp.py`):

```toml
[mcp_servers.weybig]
command = "python"
args = ["PATH/TO/weybig-developer-platform/tool/weybig_mcp.py"]
```

Antigravity: in the agent panel, open MCP Servers, choose Manage MCP Servers, then View raw config, and add:

```json
{
  "mcpServers": {
    "weybig": {
      "command": "python",
      "args": ["PATH/TO/weybig-developer-platform/tool/weybig_mcp.py"]
    }
  }
}
```

Other agents (Cursor, VS Code and others) take the same command and arguments in their MCP settings.

## What the agent can do

| Tool | What it does | Needs the app running? |
| --- | --- | --- |
| `weybig_overview` | Section sizes, live competitions and hands-on labs | No |
| `weybig_list` | Items in a section: `basics` (Practice), `hackathons`, `marketing`, `help`, `competitions`, `resources` | No |
| `weybig_get` | One item in full, with its free resources | No |
| `weybig_check_links` | Visits resource links: `ok`, `check-in-browser` (the site blocks scripts, so check it in a browser) or `broken` | No (needs internet) |
| `weybig_app_state` | The app's current screen | Yes |
| `weybig_app_action` | Tap, type, run, save or go back in the app, like a person | Yes |
| `weybig_app_screenshot` | A picture of the current screen | Yes |

To use the app tools, start the control build as `CONTROLS.md` describes, and start the agent with the same `WEYBIG_CONTROL_TOKEN` in its environment (and `WEYBIG_CONTROL_PORT` if it is not 8778).

Things to ask your agent:

- "Use the weybig tools to show me the paid ads marketing topic and its free resources."
- "Read the Agentic AI hackathon challenge and help me plan a solution. Explain each step to me."
- "Check all Weybig resource links and tell me which are broken."
- "Open the Pick the winning ad lab in the app, run it with C, and show me why it does not pass."

## The same API from the command line

Every agent tool has a command in `tool/weybig.py`:

```powershell
python tool/weybig.py overview
```

```powershell
python tool/weybig.py list marketing
```

```powershell
python tool/weybig.py get marketing seo
```

```powershell
python tool/weybig.py check-links
```

`check-links` ends with an error listing the broken links, if any. App commands (`state`, `choose`, `open`, `set`, `run`, `save`, `back`, `retry`, `screenshot`) are described in `CONTROLS.md`.

## If something goes wrong

| What you see | What to do |
| --- | --- |
| The agent does not list the `weybig` tools | Check that `python --version` works in a terminal. Use the full path to `weybig_mcp.py`. Restart the agent. |
| "The Weybig control app is not running" | Only the app tools need the app. Start the control build (`CONTROLS.md`) or use the catalog tools. |
| "App answered HTTP 401" | The agent's `WEYBIG_CONTROL_TOKEN` does not match the app's token. |
| A link is `check-in-browser` | Some sites (Facebook, Canva) refuse scripts. Open the link in a browser; if it really is missing, report it from the app. |

## Tests

```powershell
python -m unittest discover -s test -p "test_*.py"
```

These tests start the server the way an agent does and check the catalog tools, the error messages and the CLI. `flutter test --no-pub` also drives the running app through the server's app tools.

Checked on 12 December 2026: `claude mcp list` (Claude Code 2.1.144) shows `weybig ... ✓ Connected` from the project folder. Codex and Antigravity were not installed on the test computer, so their setup follows their documentation and has not been tried yet.

See also docs/API.md: the plain web API for any tool or agent (live at https://xg5fvfrykcq7d2kydlhhtvzgfm0jfepc.lambda-url.ap-south-1.on.aws/v1), and the table of every control.
