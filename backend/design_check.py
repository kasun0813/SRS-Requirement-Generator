"""Compare a prototype with its SRS and design document, without the AI."""

import re

# One step in a Mermaid flowchart, like Cart["Shopping Cart"] or Paid{"Payment OK?"}
STEP = re.compile(r'\b(\w+)\s*([\[({>][\[({/\\]?)\s*(?:"([^"]*)"|([^"\[\](){}|]+?))\s*[\])}/\\]{1,2}')
# An arrow with an optional label, like -->, -->|Add to cart|, -- Add to cart --> or -.->
ARROW = re.compile(r"\s*(?:--\s+[^-|>]+?\s+--+>|<?[-=.]{2,}[>xo]?)\s*(?:\|[^|]*\|)?\s*")

# Words that a button starts with, so a table cell with one of them must be a button
ACTION = re.compile(
    r"(accept|add|approve|assign|cancel|change|confirm|delete|dispatch|edit|manage|mark|open|pay|print"
    r"|reject|remove|start|track|update|view)\b",
    re.IGNORECASE,
)


def name_key(name) -> str:
    """The name in a form that ignores case, spaces and punctuation."""
    return re.sub(r"\W+", "", str(name).lower())


def screen_names(design: str) -> list[str]:
    """The first column of the screens table."""
    names, inside = [], False
    for line in design.splitlines():
        cells = [cell.strip(" *`") for cell in line.strip().strip("|").split("|")]
        if not line.strip().startswith("|"):
            inside = False
        elif inside and cells[0] and not re.fullmatch(r"[:\- ]+", cells[0]):
            names.append(cells[0])
        elif cells[0].lower() in ("screen", "screen name", "page") and len(cells) > 2:
            inside = True
    return names


def navigation(design: str) -> tuple[dict[str, str], list[tuple[str, str]]]:
    """The steps of the navigation flowchart by id, and the arrows between them."""
    match = re.search(
        r"^#+[^\n]*navigation[^\n]*\n(?:(?!^#).)*?```mermaid\s*\n\s*(?:flowchart|graph)\b[^\n]*\n(.*?)```",
        design,
        flags=re.DOTALL | re.MULTILINE | re.IGNORECASE,
    )
    steps: dict[str, str] = {}
    questions: set[str] = set()
    arrows: list[tuple[str, str]] = []
    for line in (match.group(1) if match else "").splitlines():
        line = line.strip().rstrip(";")
        if re.match(r"(subgraph|end|direction|style|classDef|class|click|linkStyle|%%)\b", line) or line.startswith("%%"):
            continue
        for step_id, shape, quoted, plain in STEP.findall(line):
            steps[step_id] = re.sub(r"<[^>]*>", " ", quoted or plain).strip()
            if shape == "{":
                questions.add(step_id)
        parts = [re.findall(r"\w+", part) for part in ARROW.split(STEP.sub(r"\1", line))]
        for sources, targets in zip(parts, parts[1:]):
            arrows += [(a, b) for a in sources for b in targets]

    # A question such as "Logged in?" is not a screen, so join the arrows around it
    for question in questions:
        before = [a for a, b in arrows if b == question and a != question]
        after = [b for a, b in arrows if a == question and b != question]
        arrows = [pair for pair in arrows if question not in pair]
        arrows += [(a, b) for a in before for b in after]
        steps.pop(question)
    return steps, list(dict.fromkeys(arrows))


def design_names(design: str) -> list[str]:
    """Every screen and navigation step that the design document names."""
    names = screen_names(design) + list(navigation(design)[0].values())
    return list({name_key(name): name for name in reversed(names) if name_key(name)}.values())[::-1]


def requirement_ids(srs: str) -> list[str]:
    return sorted(set(re.findall(r"\bFR-\d+\b", srs)))


def _listed(screen: dict, key: str) -> set[str]:
    value = screen.get(key)
    return {name_key(item) for item in value} if isinstance(value, list) else set()


def coverage(srs: str, design: str, screens: list[dict]) -> dict:
    """What the documents ask for, and what no screen shows."""
    names, ids = design_names(design), requirement_ids(srs)
    shown = set().union(*(_listed(s, "covers") for s in screens))
    met = set().union(*(_listed(s, "requirements") for s in screens))
    return {
        "design_total": len(names),
        "design_missing": [name for name in names if name_key(name) not in shown],
        "requirement_total": len(ids),
        "requirement_missing": [i for i in ids if name_key(i) not in met],
    }


def add_design_links(design: str, screens: list[dict]) -> None:
    """Give the screens every link that the navigation flowchart has."""
    steps, arrows = navigation(design)
    showing = {i: [s for s in screens if name_key(name) in _listed(s, "covers")] for i, name in steps.items()}
    for source, target in arrows:
        pairs = [
            (a, b) for a in showing.get(source, []) for b in showing.get(target, []) if a is not b
        ]
        # One login step can be a separate screen for each role, so stay inside the role
        same_role = [(a, b) for a, b in pairs if a["role"] == b["role"]]
        for role in dict.fromkeys(a["role"] for a, _ in same_role or pairs[:1]):
            group = [(a, b) for a, b in same_role or pairs[:1] if a["role"] == role]
            # Several screens can share one step, and one of them opening the next step is enough
            if not any(b["id"] in a["links_to"] for a, b in group):
                group[0][0]["links_to"].append(group[0][1]["id"])


def _buttons(block: dict) -> list[dict]:
    """Every button in a block, including the ones in table cells."""
    found = [block["button"]] if isinstance(block.get("button"), dict) else []
    if block.get("type") == "buttons" and isinstance(block.get("items"), list):
        found += block["items"]
    for row in block.get("rows") or []:
        found += [cell for cell in row if isinstance(cell, dict)] if isinstance(row, list) else []
    return [button for button in found if isinstance(button, dict) and button.get("label")]


def item_named(content: dict | None, title) -> dict | None:
    """The sample item with this title. "2 x Chicken Kottu" is the item "Chicken Kottu"."""
    items = [item for c in (content or {}).get("collections", []) for item in c["items"]]
    found = [item for item in items if name_key(item["name"]) and name_key(title).endswith(name_key(item["name"]))]
    return max(found, key=lambda item: len(str(item["name"])), default=None)


def _texts(value) -> str:
    """Every text inside a block or a list of blocks."""
    if isinstance(value, dict):
        return " ".join(_texts(v) for v in value.values())
    if isinstance(value, list):
        return " ".join(_texts(v) for v in value)
    return str(value)


def _missing_items(prototype: dict, screen: dict) -> list[str]:
    """The items that a list screen should show but does not."""
    text = name_key(_texts(screen.get("blocks") or []))
    problems = []
    for collection in (prototype.get("content") or {}).get("collections", []):
        names = [item["name"] for item in collection["items"] if name_key(item["name"]) not in text]
        if screen["id"] in collection["shown_on"] and names:
            problems.append(f'Keep the items that are there, and also show: {", ".join(map(str, names))}.')
    return problems


def screen_problems(prototype: dict) -> dict[str, list[str]]:
    """Mistakes that code can find: missing items, and buttons and items that lead nowhere."""
    ids = {screen["id"] for screen in prototype["screens"]}
    problems: dict[str, list[str]] = {}
    for screen in prototype["screens"]:
        found = _missing_items(prototype, screen)
        for block in screen.get("blocks") or []:
            for button in _buttons(block):
                if button.get("to") not in ids and block.get("type") != "choice":
                    found.append(f'The button "{button["label"]}" opens nothing. Give it the right screen in "to", or remove it.')
            columns = block.get("columns") if isinstance(block.get("columns"), list) else []
            rows = block.get("rows") if isinstance(block.get("rows"), list) else []
            for number, column in enumerate(columns):
                cells = [row[number] for row in rows if isinstance(row, list) and len(row) > number]
                if re.search(r"\bactions?\b", str(column), re.IGNORECASE) and (
                    any(isinstance(cell, str) and ACTION.match(cell) for cell in cells)
                    or any(cells) and not any(isinstance(cell, dict) for cell in cells)
                ):
                    found.append(f'The table column "{column}" has actions as text. Make each action a BUTTON.')
            items = block.get("items") if block.get("type") in ("cards", "list", "categories") else []
            if any(isinstance(i, dict) and i.get("to") == screen["id"] for i in items or []):
                found.append(f'Items in the {block["type"]} block open the screen they are on. Open the detail screen instead, or leave "to" out.')
        if found:
            problems[screen["id"]] = found
    return problems
