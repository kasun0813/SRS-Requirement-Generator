import json
import re
from pathlib import Path

from design_check import add_design_links, coverage, design_names, item_named, screen_problems
from llm import ask_json

TEMPLATE = Path(__file__).with_name("prototype_template.html")
MAX_SCREENS = 30
SCREENS_PER_CALL = 5  # Small batches keep each screen detailed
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
- The design document decides the screens, roles and navigation. Follow its screens table, its
  navigation flowchart and its status diagrams step by step. Never skip a step, never invent a feature.
- covers: the names from SCREENS AND STEPS IN THE DESIGN that this screen shows, copied exactly.
  Every name needs a screen. A modal, a cart, a choice or a result is its own screen.
- When a status change gives a role something new to do, make a screen for the new status. For example,
  an order that arrives, the same order after it is accepted, and the same order when it is completed.
- Split "Login / Register" into two screens. When several roles share one login in the design, make
  one login screen for each role, and let each of them cover that name.
- At most {MAX_SCREENS} screens. Cover every role. When there are more, keep the ones the main flows need.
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
- states: the empty and error messages from the screens table of the design, for screens that load data.
- cover_image: a photo that shows what this business is about, for the login pages. {IMAGE_RULE}
- person: a realistic sample name for that role, from the client's country.
- Icons only from this list: {ICONS}
Return ONLY JSON:
{{"name": "app name", "tagline": "what the app does for its users, under 12 words", "icon": "store",
 "cover_image": "...", "theme": {{"primary": "#1f6f54", "font": "Inter", "corners": "soft"}},
 "roles": [{{"name": "Customer", "person": "...", "nav": [{{"label": "Home", "icon": "home", "to": "home"}}]}}],
 "screens": [{{"id": "home", "name": "Home", "role": "Customer", "device": "mobile", "layout": "app",
   "purpose": "what the user sees and does here", "covers": ["Customer Home"], "requirements": ["FR-001"],
   "states": {{"empty": "...", "error": "..."}}, "links_to": ["restaurant"]}}],
 "start": "id of the first screen to show"}}"""

CONTENT_PROMPT = f"""You are a content designer filling a clickable prototype before its screens are drawn.
Read the SRS, the design document and the planned screens. Write the sample content that this exact
business would really have, so the client recognises their own business in it.
Rules:
- collections: the things that users browse, choose or manage, such as dishes, products, courses, rooms,
  doctors or services. Take the kinds, categories and fields from the documents, and use every item,
  category, price and place that the documents name. Then add more that this business would really have.
- 10 to 14 items in the main collection, in 3 to 6 groups with at least 2 items in each group.
  Any other collection has 4 to 8 items. No group or item that is outside what the business offers.
- name: specific and local, the way the business would write it. Never "Item 1" or "Product A".
- text: one sentence that sells or explains this item, under 14 words. Never the same sentence twice.
- value: its price, fee or main number with the unit, realistic for that country today.
- status: the status word from the design, such as "Available". Give one item another status.
- details: 2 to 4 facts that matter for this kind of item, with the same labels for every item.
- image: only for things that a photo can show. Every item has its own description, which names exactly
  what the item is. {IMAGE_RULE}
- At most 14 images in all collections together.
- shown_on: ids of the screens that list the whole collection for browsing or managing. Not the screens
  of one item, a cart, an order or a report.
- records: 8 to 12 orders, bookings, requests or whatever this app handles, one sentence each, with the
  number, person, address or place, date and time, items from the collections, total, payment and status.
  Use different people, sizes and statuses. Every total is the exact sum of its items and fees.
- main_record: the one record that the prototype follows through all roles, with the same details and
  the people of each role.
- texts: 5 to 8 short texts that this app would show: the welcome line, an offer, notifications and
  reviews that customers wrote. Only for features that the documents have.
- People, places, phone numbers and currency are from the client's country. Never "Lorem ipsum" or "John Doe".
Return ONLY JSON:
{{"collections": [{{"name": "Menu items", "shown_on": ["home"], "items": [{{"name": "...", "group": "...",
   "text": "...", "value": "...", "status": "Available", "details": [{{"label": "...", "value": "..."}}],
   "image": "..."}}]}}],
 "records": ["..."], "main_record": "...", "texts": ["..."]}}"""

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
   a cell can also be a BUTTON for an action on that row, or {{"toggle": true}} for an on/off switch
{{"type": "list", "title", "items": [{{"title", "subtitle", "value", "badge", "icon", "image", "to": ID}}]}}
{{"type": "cards", "title", "items": [{{"title", "subtitle", "value", "badge", "icon", "image", "to": ID}}]}}  things to browse
{{"type": "form", "title", "fields": [{{"label", "type", "value", "placeholder", "options": []}}], "button": BUTTON}}
   field types: text, password, number, date (value like 2026-01-31), time, select, textarea, checkbox,
   upload, toggle (on/off switch), quantity (- 1 + buttons), rating (1 to 5 stars)
{{"type": "choice", "title", "items": [{{"label", "text", "icon", "to": ID}}], "button": {{"label": "Place order"}}}}
   the user picks one item, then the button opens the screen of that item. Use it when a choice
   decides what comes next, such as the payment method
{{"type": "details", "title", "items": [{{"label", "value", "total": true}}]}}  total only for the sum line
{{"type": "steps", "title", "items": [{{"title", "subtitle", "done": true}}]}}  progress of an order or request
{{"type": "slots", "title", "days": ["Mon 12"], "times": ["09:00"]}}  choosing a date and time
{{"type": "map", "title", "text"}}  live location or delivery route
{{"type": "qr", "title", "text"}}
{{"type": "note", "tone": "good, warn, bad or info", "title", "text"}}
{{"type": "buttons", "items": [BUTTON]}}
{{"type": "next", "text": "When the restaurant accepts the order", "to": ID}}  the last block, only when
   the next screen opens because of time or another role, not because this user presses something
BUTTON = {{"label", "to": ID, "style": "primary, secondary or danger"}}
ID = the id of a planned screen. Leave "to" out when nothing opens.
Rules:
- 3 to 6 blocks on a screen, or up to 9 on a screen that lists a collection. Only features, fields and statuses that the design document has.
- On desktop, add "half": true to two blocks in a row to put them side by side.
- Tables have at most 6 columns on desktop and 3 on mobile.
- All sample content comes from "content" in the prototype. Copy names, texts, prices, statuses and
  images exactly. Never invent an item, person or record that is not there.
- A screen in shown_on lists every item of that collection. To browse, use one cards block for each
  group, with the group as its title. To manage, use one table with a row for each item.
- Cards and lists show the text of an item as subtitle and its value as value.
- Every item opens the screen of one item. The app then shows the item that was clicked, so draw that
  screen for one item only: a photo block with its name and value, its text and its details.
  Put no total in the buttons there, and start a quantity at 1.
- Tables and lists of records have 5 to 8 rows from records, with the status they have at this point of
  the flow. Show fewer only when the screen is about one person, such as the orders of one rider.
- Totals must add up, and the same order, person or price is the same on every screen.
- One primary button on a screen. Labels say what happens: "Place order", not "Submit".
- image: {IMAGE_RULE}
  Give one to each hero, photo, category and card, and to list items that are products or places.
  Use the image of the item. A category uses the image of one of its items.
  Use at most 4 other images in the whole prototype. Leave it out for people, orders, payments and messages.
- Start home and landing screens with something visual: a hero, then categories or cards.
- title is the heading at the top of the screen. Do not repeat it in the first block.
- Icons only from this list: {ICONS}"""

SCREENS_PROMPT = f"""You are a senior product designer drawing screens of a clickable prototype.
The client will click through it, so it must feel like the finished app.
{SCREEN_FORMAT}
- Show everything that the screens table of the design lists for the screen: each input, button, switch,
  date picker and counter. Use the field names and the status words of the design.
- Each screen lets the user do what its requirements say, following their acceptance criteria.
- Every id in the links_to of a screen needs one button, item or table that opens it.
Return ONLY JSON, with every screen you are asked for:
{{"screens": [{{"id": "home", "title": "...", "subtitle": "", "blocks": []}}]}}"""

CHECK_PROMPT = """You are a strict QA lead comparing a clickable prototype with its SRS and design document.
Walk through each role from login to the end of its flow, one screen at a time, and check:
- Each screen has every element that the screens table of the design lists for it.
- Each step opens the next step of the navigation flowchart. No step is jumped over.
- The user can do what each requirement of the screen says, following its acceptance criteria.
- A choice, such as the payment method, opens the right screen for each option.
- Actions are allowed at that point. For example, a review is only possible after completion.
- Statuses use the words of the status diagrams, in the right order.
- The same record has the same owner, address, items, total and payment method on every screen, as in
  "content", and totals add up. Every item has the name and price that it has in "content".
- Headings, texts and examples fit this business. A text that would fit any app needs a better one.
- Nothing on a screen is missing from the documents or against them.
Report only real mismatches, not style or wording. Give each change as one exact instruction with the
screen ids, names and values to use. When two screens disagree, give the change only for the wrong one.
A change can only edit the content of a screen that exists.
Return ONLY JSON, with an empty list when everything matches:
{"problems": [{"screen": "screen id", "change": "what to change and how"}]}"""

CHANGE_PROMPT = f"""You are a senior product designer changing a clickable prototype after client feedback.
Make the requested change on every screen it affects, and change nothing else.
{SCREEN_FORMAT}
Return ONLY JSON. Leave out every key that does not change:
{{"theme": {{"primary": "#1f6f54", "font": "Inter, Poppins, DM Sans or Manrope", "corners": "sharp, soft or round"}},
 "name": "...", "tagline": "...", "cover_image": "...",
 "content": {{the full content, only when items, prices or records change. Then also change every screen
   that shows them}},
 "roles": [the full list of roles, only when a menu or a role changes],
 "screens": [the full screen, only for changed or new screens, with id, name, role, device, layout,
   purpose, covers, requirements, states, links_to, title, subtitle and blocks],
 "remove": ["ids of screens to delete"]}}"""


def _documents(srs: str, design: str) -> str:
    """Both documents. Only the database diagram is left out, because the tables repeat it."""
    design = re.sub(r"```mermaid\s*\n\s*erDiagram.*?```", "", design, flags=re.DOTALL)
    return f"APPROVED SRS:\n{srs}\n\nDESIGN DOCUMENT:\n{design}"


def _json(prototype: dict) -> str:
    """The prototype for the AI, without our own notes and the photo links."""
    ours = ("photos", "missing_photos", "coverage", "changes", "finished")
    data = {key: value for key, value in prototype.items() if key not in ours}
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
            _use_item_images(screen["blocks"], prototype.get("content"))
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


def _use_item_images(blocks: list[dict], content: dict | None) -> None:
    """Give an item the same photo on every screen."""
    for block in blocks:
        shown = [block] if block.get("type") == "photo" else []
        if block.get("type") in ("cards", "list"):
            shown = _dicts(block.get("items"))
        for thing in shown:
            item = item_named(content, thing.get("title"))
            if item and item.get("image"):
                thing["image"] = item["image"]


def _add_missing_links(screen: dict, screens: dict[str, dict], menu: set[str]) -> None:
    """Add a button for each planned link the AI forgot, so no flow stops halfway."""
    opened = _targets(screen["blocks"])
    if screen["layout"] != "auth":  # Login screens do not show the menu
        opened |= menu
    missing = [i for i in screen["links_to"] if i not in opened]
    if missing and screen["blocks"]:
        items = [{"label": screens[i]["name"], "to": i, "style": "secondary"} for i in missing]
        screen["blocks"].append({"type": "buttons", "items": items})


def plan_prototype(srs: str, design: str, notes: str) -> dict:
    """Choose the look and the screens. The screens have no content yet."""
    print("Planning the prototype screens")
    user_input = _documents(srs, design)
    names = design_names(design)
    if names:
        user_input += "\n\nSCREENS AND STEPS IN THE DESIGN:\n" + "\n".join(f"- {n}" for n in names)
    if notes:
        user_input += f"\n\nUSER INSTRUCTIONS:\n{notes}"
    plan = ask_json(PLAN_PROMPT, user_input)

    found = coverage(srs, design, _dicts(plan.get("screens")))
    missing = found["design_missing"] + found["requirement_missing"]
    if missing:
        print(f"Not in the plan yet: {', '.join(missing)}")
        plan = ask_json(
            PLAN_PROMPT,
            f"{user_input}\n\nYOUR PLAN:\n{json.dumps(plan, ensure_ascii=False)}\n\n"
            "No screen lists these in covers or requirements:\n"
            + "\n".join(f"- {item}" for item in missing)
            + "\nReturn the full plan again. Add a screen for each one, or add it to the screen that "
            "really shows it. Leave out only requirements that no user can see.",
        )

    plan["screens"] = _dicts(plan.get("screens"))[:MAX_SCREENS]
    for screen in plan["screens"]:
        screen.pop("blocks", None)
    plan = _clean(plan)
    add_design_links(design, plan["screens"])
    return {
        **plan,
        "notes": notes,
        "coverage": coverage(srs, design, plan["screens"]),
        "finished": False,
    }


def _clean_content(content, ids: list[str]) -> dict:
    """Keep only the items that have a name and the screens that exist."""
    content = content if isinstance(content, dict) else {}
    collections = []
    for collection in _dicts(content.get("collections")):
        shown_on = collection.get("shown_on")
        shown_on = [i for i in shown_on if i in ids] if isinstance(shown_on, list) else []
        items = [item for item in _dicts(collection.get("items")) if item.get("name")]
        collections.append({**collection, "shown_on": shown_on, "items": items})
    return {**content, "collections": collections}


def write_content(srs: str, design: str, prototype: dict) -> dict:
    """Write the items, records and texts of this business that all screens share."""
    print("Writing the sample content")
    user_input = f"{_documents(srs, design)}\n\nPLANNED PROTOTYPE:\n{_json(prototype)}"
    if prototype.get("notes"):
        user_input += f"\n\nUSER INSTRUCTIONS:\n{prototype['notes']}"
    content = _clean_content(
        ask_json(CONTENT_PROMPT, user_input), [s["id"] for s in prototype["screens"]]
    )
    if not content["collections"] and not content.get("records"):
        raise ValueError("The AI returned no sample content")
    return {**prototype, "content": content}


def _draw(srs: str, design: str, prototype: dict, ids: list[str], task: str) -> dict:
    """Ask for the content of the given screens and return the prototype with it."""
    user_input = _documents(srs, design)
    user_input += f"\n\nPROTOTYPE SO FAR:\n{_json(prototype)}\n\n{task}"
    if prototype.get("notes"):
        user_input += f"\n\nUSER INSTRUCTIONS:\n{prototype['notes']}"
    drawn = {s.get("id"): s for s in _dicts(ask_json(SCREENS_PROMPT, user_input).get("screens"))}

    screens = []
    for screen in prototype["screens"]:
        new = drawn.get(screen["id"]) if screen["id"] in ids else None
        content = {k: new[k] for k in ("title", "subtitle", "blocks") if new.get(k)} if new else {}
        screens.append({**screen, **content})
    return _clean({**prototype, "screens": screens})


def _check(srs: str, design: str, prototype: dict) -> dict[str, list[str]]:
    """Return the changes that each screen needs to match the documents, by screen id."""
    print("Checking the prototype against the design")
    changes = screen_problems(prototype)
    user_input = f"{_documents(srs, design)}\n\nPROTOTYPE:\n{_json(prototype)}"
    ids = [s["id"] for s in prototype["screens"]]
    for problem in _dicts(ask_json(CHECK_PROMPT, user_input).get("problems")):
        if problem.get("screen") in ids and problem.get("change"):
            changes.setdefault(problem["screen"], []).append(str(problem["change"]))
    return changes


def is_finished(prototype: dict) -> bool:
    """Prototypes from before the design check have no "finished" key, so look at their screens."""
    return prototype.get("finished", all(s.get("blocks") for s in prototype["screens"]))


def next_step(srs: str, design: str, prototype: dict) -> dict:
    """Do one AI call of the remaining work: write content, draw screens, check them, or fix some."""
    if "content" not in prototype:
        return write_content(srs, design, prototype)

    todo = [s["id"] for s in prototype["screens"] if not s.get("blocks")][:SCREENS_PER_CALL]
    if todo:
        print(f"Drawing screens: {', '.join(todo)}")
        task = f"DRAW THESE SCREENS: {', '.join(todo)}"
        result = _draw(srs, design, prototype, todo, task)
        if not any(s.get("blocks") for s in result["screens"] if s["id"] in todo):
            raise ValueError("The AI returned no content for these screens")
        return result

    if "changes" not in prototype:
        changes = _check(srs, design, prototype)
        return {**prototype, "changes": changes, "finished": not changes}

    batch = list(prototype["changes"])[:SCREENS_PER_CALL]
    print(f"Fixing screens: {', '.join(batch)}")
    lines = [f"- {i}: {change}" for i in batch for change in prototype["changes"][i]]
    task = f"DRAW THESE SCREENS AGAIN: {', '.join(batch)}\nKeep what is right, and make these changes:\n"
    result = _draw(srs, design, prototype, batch, task + "\n".join(lines))
    left = {i: change for i, change in prototype["changes"].items() if i not in batch}
    return {**result, "changes": left, "finished": not left}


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
    if isinstance(changes.get("content"), dict):
        content = {**(prototype.get("content") or {}), **changes["content"]}
        result["content"] = _clean_content(content, [s["id"] for s in prototype["screens"]])

    removed = changes.get("remove")
    removed = removed if isinstance(removed, list) else []
    screens = {s["id"]: s for s in prototype["screens"] if s["id"] not in removed}
    for screen in _dicts(changes.get("screens")):
        # A new screen without content would leave the prototype unfinished
        if screen.get("id") in screens or screen.get("blocks"):
            screens[screen.get("id")] = {**screens.get(screen.get("id"), {}), **screen}
    result = _clean({**result, "screens": list(screens.values())})
    return {**result, "coverage": coverage(srs, design, result["screens"])}


def render_prototype(prototype: dict, present: bool = False) -> str:
    """Return the prototype as one HTML page that works without the backend."""
    data = json.dumps({**prototype, "present": present}, ensure_ascii=False)
    # Without "<", text from the AI cannot close the script tag it is placed in
    data = data.replace("<", "\\u003c")
    return TEMPLATE.read_text(encoding="utf-8").replace("__PROTOTYPE_DATA__", data)
