"""Read-only access to the Weybig Developer catalog (assets/catalog.json).

Shared by the CLI (tool/weybig.py) and the MCP server (tool/weybig_mcp.py), so
coding agents and people see exactly what the app shows. It needs no running
app and no network, except check_links, which visits each resource address.
"""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import urllib.error
import urllib.request

HERE = Path(__file__).resolve().parent
# Deployed (AWS Lambda): catalog.json is packaged next to this file. In the project: assets/.
CATALOG = HERE / "catalog.json" if (HERE / "catalog.json").exists() else HERE.parent / "assets" / "catalog.json"
SECTIONS = {
    "basics": "lessons",
    "hackathons": "events",
    "marketing": "marketing",
    "help": "help",
    "competitions": "competitions",
    "resources": "tools",
}
BROWSER = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0 Safari/537.36"
)


def load(path=CATALOG):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _tools(data):
    """Enabled resources whose provider is enabled, as the app filters them."""
    active = {p["id"] for p in data["providers"] if p.get("enabled")}
    return {t["id"]: t for t in data["tools"] if t.get("enabled") and t.get("provider") in active}


def _items(data, section):
    if section not in SECTIONS:
        raise ValueError(f"Unknown section {section!r}. Use one of: {', '.join(SECTIONS)}")
    if section == "resources":
        return list(_tools(data).values())
    items = data.get(SECTIONS[section], [])
    if section == "hackathons":
        items = [e for e in items if e.get("enabled")]
    return items


def overview(data=None):
    data = data or load()
    return {
        "app": "Weybig Developer",
        "sections": {s: len(_items(data, s)) for s in SECTIONS},
        "competitions": [
            {"id": c["id"], "name": c["name"], "status": c["status"], "url": c["url"]}
            for c in data.get("competitions", [])
        ],
        "labs": [
            {"resource": t["id"], "lab": t["lab"], "name": t["name"]}
            for t in _tools(data).values() if "lab" in t
        ],
        "notes": [
            "Basics (Help, Learn the basics) and marketing lessons are short lessons with a check question.",
            "Hackathons lists practice challenges; the real events are under competitions (entering needs the account email: `enter`).",
            "Labs run inside the app. Open them with the app control tools (action open, id = lab).",
        ],
    }


def list_items(section, data=None):
    data = data or load()
    keys = ("id", "name", "title", "status", "detail", "url", "lab")
    return [{k: i[k] for k in keys if k in i} for i in _items(data, section)]


def get_item(section, item_id, data=None):
    data = data or load()
    for item in _items(data, section):
        if item["id"] == item_id:
            found = dict(item)
            if isinstance(found.get("tools"), list):
                tools = _tools(data)
                found["tools"] = [tools[t] for t in found["tools"] if t in tools]
            return found
    raise ValueError(f"No {section} item with id {item_id!r}")


def resource_urls(data=None):
    """Every address the app can open: resources and competition pages."""
    data = data or load()
    urls = {t["id"]: t["url"] for t in _tools(data).values() if "url" in t}
    urls.update({f"competition:{c['id']}": c["url"] for c in data.get("competitions", [])})
    return urls


# Some sites refuse scripts (Facebook, Canva, rate limits) but work in a browser.
# Those are reported as "check-in-browser", not "broken".
SCRIPT_BLOCKED = {400, 401, 403, 405, 429, 999}


def check_url(url, timeout=20):
    """Visit an address like a browser and report whether a page came back.

    verdict: "ok" (a page came back), "check-in-browser" (the site refuses
    scripts; open it in a browser to be sure) or "broken" (missing page,
    server error, or the site could not be reached).
    """
    request = urllib.request.Request(url, headers={"User-Agent": BROWSER, "Accept-Language": "en"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            body = response.read(200_000)
            return {"url": url, "verdict": "ok", "status": response.status,
                    "final_url": response.geturl(), "bytes_read": len(body)}
    except urllib.error.HTTPError as error:
        verdict = "check-in-browser" if error.code in SCRIPT_BLOCKED else "broken"
        return {"url": url, "verdict": verdict, "status": error.code, "error": str(error.reason)}
    except Exception as error:  # DNS, TLS, timeout
        return {"url": url, "verdict": "broken", "status": None, "error": str(error)}


def check_links(ids=None, data=None, workers=8):
    urls = resource_urls(data)
    if ids:
        unknown = [i for i in ids if i not in urls]
        if unknown:
            raise ValueError(f"Not a resource or competition with an address: {', '.join(unknown)}")
        urls = {i: urls[i] for i in ids}
    with ThreadPoolExecutor(workers) as pool:
        results = dict(zip(urls, pool.map(check_url, urls.values())))
    return [{"id": i, **r} for i, r in results.items()]
