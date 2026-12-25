import json
import re
from pathlib import Path

from llm import ask_json

TEMPLATE = Path(__file__).with_name("prototype_template.html")
MAX_SCREENS = 16
SCREENS_PER_CALL = 4  # Small batches keep each screen detailed
MAX_NAV_ITEMS = 5

ICONS = """home search bell user users settings calendar clock map-pin truck package shopping-cart
shopping-bag credit-card wallet receipt star heart phone mail shield file-text folder image camera
qr-code dumbbell activity trending-up chart-column chart-pie dollar-sign tag gift percent utensils
pizza coffee cake sandwich salad soup shirt gem book graduation-cap briefcase building store bike car
plane bed stethoscope pill leaf paw-print music video message-circle send upload list layout-dashboard
circle-check triangle-alert zap globe wrench hammer key ticket headphones laptop smartphone log-out"""

IMAGE_RULE = """Describe a photo in 2 to 4 English words that name what is in it, like
  "chicken rice curry" or "modern gym interior". Never a brand, a person's name or an abstract idea."""

PLAN_PROMPT = f"""You are a senior product designer planning a clickable prototype that a client will see.
Read the SRS and the design document, then choose the look and list the screens.
Rules:
- Take the screens, roles and navigation from the design document. Never invent a feature.
- At most {MAX_SCREENS} screens. Cover every role. When there are more, keep the ones the main flows need.
- One screen is one thing the user sees. Split "Login / Register" into two screens.
- device: "mobile" when that role mostly uses a phone, otherwise "desktop".
  Admin, owner and staff office work is "desktop". Use one device for all screens of a role.
- layout: "auth" for login, register and password screens, "public" for desktop pages that work
  without login, "app" for everything else.
- links_to: ids of the screens a user can open from this screen, following the real flow.
  Login opens the first screen of its role. Every screen must be reachable.
- nav: the menu of a role, 3 to {MAX_NAV_ITEMS} main screens, first one is where the role starts.
- theme.primary: a hex color that fits this business and its users. Use the client's color if stated.
- theme.font: Inter, Poppins, DM Sans or Manrope. theme.corners: sharp, soft or round.
- requirements: the FR numbers from the SRS that the user completes or sees on this screen.
  Every FR that a user can see or use needs a screen.
- cover_image: a photo that shows what this business is about, for the login pages. {IMAGE_RULE}
- person: a realistic sample name for that role, from the client's country.
- Icons only from this list: {ICONS}
Return ONLY JSON:
{{"name": "app name", "tagline": "what the app does for its users, under 12 words", "icon": "store",
 "cover_image": "...", "theme": {{"primary": "#1f6f54", "font": "Inter", "corners": "soft"}},
 "roles": [{{"name": "Customer", "person": "...", "nav": [{{"label": "Home", "icon": "home", "to": "home"}}]}}],
 "screens": [{{"id": "home", "name": "Home", "role": "Customer", "device": "mobile", "layout": "app",
   "purpose": "what the user sees and does here", "requirements": ["FR-001"], "links_to": ["restaurant"]}}],
 "start": "id of the first screen to show"}}"""

SCREEN_FORMAT = f"""Build each screen from these blocks, in the order the user needs them:
{{"type": "hero", "title", "text", "icon", "image", "button": BUTTON}}  only on home and landing screens
{{"type": "photo", "title", "text", "badge", "image"}}  the first block of a page about one thing, such as a product
{{"type": "categories", "title", "items": [{{"label", "icon", "image", "to": ID}}]}}  4 to 8 groups to browse
{{"type": "features", "title", "items": [{{"title", "text", "icon"}}]}}  3 reasons to use the app, landing pages only
{{"type": "search", "placeholder", "filters": ["All", "..."]}}
{{"type": "tabs", "items": ["Upcoming", "Past"]}}
{{"type": "stats", "items": [{{"label", "value", "note": "+12% this week"}}]}}  2 to 4 items
{{"type": "chart", "kind": "bar or line", "title", "labels": ["Mon"], "values": [120]}}  numbers only
{{"type": "table", "title", "columns": ["Order", "Customer", "Status"], "rows": [["#1042", "...", "Pending"]], "to": ID}}
{{"type": "list", "title", "items": [{{"title", "subtitle", "value", "badge", "icon", "image", "to": ID}}]}}
{{"type": "cards", "title", "items": [{{"title", "subtitle", "value", "badge", "icon", "image", "to": ID}}]}}  things to browse
{{"type": "form", "title", "fields": [{{"label", "type", "value", "placeholder", "options": []}}], "button": BUTTON}}
   field types: text, password, number, date, time, select, textarea, checkbox, upload
{{"type": "details", "title", "items": [{{"label", "value", "total": true}}]}}  total only for the sum line
{{"type": "steps", "title", "items": [{{"title", "subtitle", "done": true}}]}}  progress of an order or request
{{"type": "slots", "title", "days": ["Mon 12"], "times": ["09:00"]}}  choosing a date and time
{{"type": "map", "title", "text"}}  live location or delivery route
{{"type": "qr", "title", "text"}}
{{"type": "note", "tone": "good, warn, bad or info", "title", "text"}}
{{"type": "buttons", "items": [BUTTON]}}
BUTTON = {{"label", "to": ID, "style": "primary, secondary or danger"}}
ID = the id of a planned screen. Leave "to" out when nothing opens.
Rules:
- 3 to 6 blocks on a screen. Only features, fields and statuses that the design document has.
- On desktop, add "half": true to two blocks in a row to put them side by side.
- Tables have at most 6 columns on desktop and 3 on mobile, with 5 to 7 rows. Lists have 3 to 6 items.
- Write realistic sample content for this business: names, prices, dates and places from the client's
  country, in the client's currency. Never "Lorem ipsum", "Item 1" or "John Doe".
- Totals must add up, and the same order, person or price is the same on every screen.
- One primary button on a screen. Labels say what happens: "Place order", not "Submit".
- image: {IMAGE_RULE}
  Give one to each hero, photo, category and card, and to list items that are products or places.
  Use at most 20 different images in the whole prototype, and reuse them for similar items.
  Leave it out for people, orders, payments and messages. The same item has the same image everywhere.
- Start home and landing screens with something visual: a hero, then categories or cards.
- title is the heading at the top of the screen. Do not repeat it in the first block.
- Icons only from this list: {ICONS}"""

SCREENS_PROMPT = f"""You are a senior product designer drawing screens of a clickable prototype.
The client will click through it, so it must feel like the finished app.
{SCREEN_FORMAT}
- Each screen lets the user do what its requirements say, following their acceptance criteria.
- Every id in the links_to of a screen needs one button, item or table that opens it.
Return ONLY JSON, with every screen you are asked for:
{{"screens": [{{"id": "home", "title": "...", "subtitle": "", "blocks": []}}]}}"""

CHANGE_PROMPT = f"""You are a senior product designer changing a clickable prototype after client feedback.
Make the requested change on every screen it affects, and change nothing else.
{SCREEN_FORMAT}
Return ONLY JSON. Leave out every key that does not change:
{{"theme": {{"primary": "#1f6f54", "font": "Inter, Poppins, DM Sans or Manrope", "corners": "sharp, soft or round"}},
 "name": "...", "tagline": "...", "cover_image": "...",
 "roles": [the full list of roles, only when a menu or a role changes],
 "screens": [the full screen, only for changed or new screens, with id, name, role, device, layout,
   purpose, requirements, links_to, title, subtitle and blocks],
 "remove": ["ids of screens to delete"]}}"""


def _documents(srs: str, design: str) -> str:
    """Both documents. The diagrams are left out, because the tables hold the same facts."""
    design = re.sub(r"```mermaid\n.*?```", "", design, flags=re.DOTALL)
    return f"APPROVED SRS:\n{srs}\n\nDESIGN DOCUMENT:\n{design}"


def _json(prototype: dict) -> str:
    """The prototype for the AI, without the photo links, which only cost tokens."""
    data = {key: value for key, value in prototype.items() if key not in ("photos", "missing_photos")}
    return json.dumps(data, ensure_ascii=False)


def _dicts(value) -> list[dict]:
    return [v for v in value if isinstance(v, dict)] if isinstance(value, list) else []


def _clean(prototype: dict) -> dict:
    """Fix what the AI often gets wrong: repeated ids and links to screens that do not exist."""
    screens = {}
    for screen in _dicts(prototype.get("screens")):
        if screen.get("id") and screen.get("name"):
            screen["id"] = str(screen["id"])
            screen["role"] = str(screen.get("role") or "")
            screens.setdefault(screen["id"], screen)
    if not screens:
        raise ValueError("The AI returned no screens")

    ids = list(screens)
    roles = _dicts(prototype.get("roles"))
    for role in roles:
        role["name"] = str(role.get("name"))
        nav = [n for n in _dicts(role.get("nav")) if n.get("to") in ids]
        role["nav"] = nav[:MAX_NAV_ITEMS]
    menus = {role["name"]: {n["to"] for n in role["nav"]} for role in roles}

    for screen in screens.values():
        links = screen.get("links_to")
        links = links if isinstance(links, list) else []
        screen["links_to"] = [i for i in links if i in ids and i != screen["id"]]
        if screen.get("device") != "mobile":
            screen["device"] = "desktop"
        if screen.get("layout") not in ("auth", "public"):
            screen["layout"] = "app"
        if "blocks" in screen:
            screen["blocks"] = _dicts(screen["blocks"])
            _add_missing_links(screen, screens, menus.get(screen.get("role"), set()))
    return {**prototype, "roles": roles, "screens": list(screens.values())}


def _targets(value) -> set[str]:
    """Every screen id that a block, or anything inside it, opens."""
    if isinstance(value, list):
        return set().union(*map(_targets, value))
    if isinstance(value, dict):
        own = {value["to"]} if isinstance(value.get("to"), str) else set()
        return own | _targets(list(value.values()))
    return set()


def _add_missing_links(screen: dict, screens: dict[str, dict], menu: set[str]) -> None:
    """Add a button for each planned link the AI forgot, so no flow stops halfway."""
    opened = _targets(screen["blocks"])
    if screen["layout"] != "auth":  # Login screens do not show the menu
        opened |= menu
    missing = [i for i in screen["links_to"] if i not in opened]
    if missing and screen["blocks"]:
        items = [{"label": screens[i]["name"], "to": i, "style": "secondary"} for i in missing]
        screen["blocks"].append({"type": "buttons", "items": items})


def _covered(plan: dict) -> set[str]:
    """The FR numbers that the planned screens list."""
    lists = [s.get("requirements") for s in _dicts(plan.get("screens"))]
    return {str(i) for items in lists if isinstance(items, list) for i in items}


def plan_prototype(srs: str, design: str, notes: str) -> dict:
    """Choose the look and the screens. The screens have no content yet."""
    print("Planning the prototype screens")
    user_input = _documents(srs, design)
    if notes:
        user_input += f"\n\nUSER INSTRUCTIONS:\n{notes}"
    plan = ask_json(PLAN_PROMPT, user_input)

    missing = sorted(set(re.findall(r"\bFR-\d+\b", srs)) - _covered(plan))
    if missing:
        print(f"Checking requirements without a screen: {', '.join(missing)}")
        plan = ask_json(
            PLAN_PROMPT,
            f"{user_input}\n\nYOUR PLAN:\n{json.dumps(plan, ensure_ascii=False)}\n\n"
            f"No screen lists these requirements: {', '.join(missing)}. Return the full plan again. "
            "Add each one to the screen where the user meets it, or add a screen for it. "
            "Leave out only those that no user can see.",
        )

    plan["screens"] = _dicts(plan.get("screens"))[:MAX_SCREENS]
    for screen in plan["screens"]:
        screen.pop("blocks", None)
    return {**_clean(plan), "notes": notes}


def missing_screens(prototype: dict) -> list[str]:
    """Ids of the planned screens that are not drawn yet."""
    return [s["id"] for s in prototype["screens"] if not s.get("blocks")]


def draw_screens(srs: str, design: str, prototype: dict, ids: list[str]) -> dict:
    """Draw the given screens and return the prototype with them added."""
    print(f"Drawing screens: {', '.join(ids)}")
    user_input = _documents(srs, design)
    user_input += f"\n\nPROTOTYPE SO FAR:\n{_json(prototype)}"
    user_input += f"\n\nDRAW THESE SCREENS: {', '.join(ids)}"
    if prototype.get("notes"):
        user_input += f"\n\nUSER INSTRUCTIONS:\n{prototype['notes']}"
    drawn = {s.get("id"): s for s in _dicts(ask_json(SCREENS_PROMPT, user_input).get("screens"))}

    screens = []
    for screen in prototype["screens"]:
        new = drawn.get(screen["id"]) if screen["id"] in ids else None
        content = {k: new[k] for k in ("title", "subtitle", "blocks") if k in new} if new else {}
        screens.append({**screen, **content})
    return _clean({**prototype, "screens": screens})


def change_prototype(srs: str, design: str, prototype: dict, instructions: str) -> dict:
    """Apply the user's feedback to a finished prototype."""
    print("Changing the prototype")
    user_input = _documents(srs, design)
    user_input += f"\n\nCURRENT PROTOTYPE:\n{_json(prototype)}"
    user_input += f"\n\nCHANGE TO MAKE:\n{instructions}"
    changes = ask_json(CHANGE_PROMPT, user_input)

    result = {**prototype}
    for key in ("name", "tagline", "cover_image"):
        if changes.get(key):
            result[key] = changes[key]
    if isinstance(changes.get("theme"), dict):
        result["theme"] = {**(prototype.get("theme") or {}), **changes["theme"]}
    if _dicts(changes.get("roles")):
        result["roles"] = changes["roles"]

    removed = changes.get("remove")
    removed = removed if isinstance(removed, list) else []
    screens = {s["id"]: s for s in prototype["screens"] if s["id"] not in removed}
    for screen in _dicts(changes.get("screens")):
        # A new screen without content would leave the prototype unfinished
        if screen.get("id") in screens or screen.get("blocks"):
            screens[screen.get("id")] = {**screens.get(screen.get("id"), {}), **screen}
    result["screens"] = list(screens.values())
    return _clean(result)


def render_prototype(prototype: dict, present: bool = False) -> str:
    """Return the prototype as one HTML page that works without the backend."""
    data = json.dumps({**prototype, "present": present}, ensure_ascii=False)
    # Without "<", text from the AI cannot close the script tag it is placed in
    data = data.replace("<", "\\u003c")
    return TEMPLATE.read_text(encoding="utf-8").replace("__PROTOTYPE_DATA__", data)
