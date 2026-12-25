"""Find and repair mistakes in a design document, without the AI."""

import re
from typing import NamedTuple

from design_check import name_key, navigation, screen_names

# Types in one line mean the same. The first match wins, so "timestamp" comes before "time"
TYPE_FAMILIES = [
    r"uuid|guid",
    r"bool",
    r"timestamp|datetime",
    r"date",
    r"time",
    r"json",
    r"numeric|decimal|money|float|double|real",
    r"int|serial",
    r"char|text|string|enum",
]
METHOD_AND_PATH = re.compile(r"\b(GET|POST|PUT|PATCH|DELETE)\s+`?(/[\w\-/:{}<>\[\].]*)")
ERROR_CODE = re.compile(r"\b[A-Z]+(?:_[A-Z]+)+\b")
DENIED = re.compile(r"\W*(no|none|denied|not allowed|✗|❌|-|—)?\W*(\(.*\))?\W*", re.IGNORECASE)
VIEWING = re.compile(r"\W*(view|see|read|list|search|browse|download)", re.IGNORECASE)


class Table(NamedTuple):
    heading: str
    columns: list[str]
    rows: list[list[str]]

    def column(self, *words: str) -> int | None:
        """The number of the first column with one of these words in its title."""
        for number, title in enumerate(self.columns):
            if any(word in title.lower() for word in words):
                return number
        return None


class Endpoint(NamedTuple):
    method: str
    path: str
    roles: str
    requirements: set[str]


# ---------- Repair ----------


def _fix_database_shape(match: re.Match[str]) -> str:
    # Remove every extra pair of quotes and brackets, such as [(("Orders"))] or [("("Orders")")]
    label = match.group(1).strip()
    while len(label) > 1 and label[0] + label[-1] in ('""', "()"):
        label = label[1:-1].strip()
    return '[("' + label.replace('"', "'") + '")]'


def _fix_diagram(match: re.Match[str]) -> str:
    chart = match.group(0)
    if "sequenceDiagram" in chart:
        return chart.replace(";", ",")
    if not re.search(r"^\s*(flowchart|graph)\b", chart, flags=re.MULTILINE):
        return chart
    return re.sub(r"\[\((.+?)\)\]", _fix_database_shape, chart)


def fix_text(text: str, title: str) -> str:
    """Repair the mistakes that the AI makes most often in one part."""
    text = text.strip()
    # The document adds the part title itself
    first_line, _, rest = text.partition("\n")
    if first_line.startswith("#") and name_key(first_line).endswith(name_key(title)):
        text = rest.strip()
    text = re.sub(r"```mermaid\n.*?```", _fix_diagram, text, flags=re.DOTALL)
    # LaTeX such as $\le 2.0$ does not show in our page
    text = re.sub(r"\$\s*(?:\\leq?|<=|≤)\s*([^$\n]+?)\s*\$", r"<= \1", text)
    text = re.sub(r"\$\s*(?:\\geq?|>=|≥)\s*([^$\n]+?)\s*\$", r">= \1", text)
    return re.sub(r"\$\s*([<>]\s*[\d.]+)\s*\$", r"\1", text)


# ---------- Read the document ----------


def _split_parts(document: str) -> dict[str, str]:
    pieces = re.split(r"^# Part \d+: (.*)$", document, flags=re.MULTILINE)[1:]
    return {title.strip(): body for title, body in zip(pieces[::2], pieces[1::2])}


def _tables(text: str) -> list[Table]:
    found: list[Table] = []
    heading, inside = "", False
    for line in re.sub(r"```.*?```", "", text, flags=re.DOTALL).splitlines():
        line = line.strip()
        if line.startswith("#"):
            heading = line.strip("# ")
        if not line.startswith("|"):
            inside = False
            continue
        cells = [cell.strip(" *`") for cell in re.split(r"(?<!\\)\|", line.strip("|"))]
        if not inside:
            found.append(Table(heading, cells, []))
            inside = True
        elif not all(re.fullmatch(r"[:\- ]*", cell) for cell in cells):
            # Every row gets the same number of cells as the header
            found[-1].rows.append((cells + [""] * len(found[-1].columns))[: len(found[-1].columns)])
    return found


def _diagrams(text: str, kind: str) -> list[str]:
    charts = re.findall(r"```mermaid\s*\n(.*?)```", text, flags=re.DOTALL)
    return [chart for chart in charts if re.match(rf"\s*{kind}", chart)]


def _path_key(path: str) -> str:
    """The path with every parameter as {}, so /orders/:id and /orders/{orderId} are equal."""
    path = re.sub(r"/(?::\w+|\{[^}]*\}|<[^>]*>|\[[^\]]*\]|\d+)", "/{}", path)
    return path.rstrip("/.").lower()


def _requirements(text: str) -> set[str]:
    return set(re.findall(r"\bFR-\d+\b", text))


def _endpoints(api: str) -> list[Endpoint]:
    found = []
    for table in _tables(api):
        method, path, roles = table.column("method"), table.column("path"), table.column("role")
        if method is None or path is None:
            continue
        for row in table.rows:
            allowed = row[roles] if roles is not None else ""
            # Leave out a query, such as ?month=6
            address = row[path].split("?")[0].strip("` ")
            for name in re.findall(r"[A-Z]+", row[method]):
                found.append(Endpoint(name, address, allowed, _requirements(" ".join(row))))
    return found


# ---------- Rules. Each one returns (title of the part to change, what to change) ----------

Problems = list[tuple[str, str]]


def _entity_problems(data_model: str) -> Problems:
    """The entity diagram and the field tables must describe the same fields."""
    drawn: dict[str, dict[str, str]] = {}
    for chart in _diagrams(data_model, "erDiagram"):
        for name, body in re.findall(r"^\s*(\w+)\s*\{(.*?)\}", chart, flags=re.DOTALL | re.MULTILINE):
            drawn[name] = {field: kind for kind, field in re.findall(r"^\s*(\w+)\s+(\w+)", body, re.MULTILINE)}

    written: dict[str, dict[str, str]] = {}
    for table in _tables(data_model):
        kind = table.column("type")
        if kind is not None and table.columns[0].lower() in ("field", "column", "attribute"):
            for name in drawn:
                if name.lower() in re.findall(r"\w+", table.heading.lower()):
                    written[name] = {row[0]: row[kind] for row in table.rows}

    def family(kind: str) -> int | None:
        return next((i for i, t in enumerate(TYPE_FAMILIES) if re.search(t, kind.lower())), None)

    found = []
    for name, fields in drawn.items():
        if name not in written:
            found.append(f'"{name}" is in the diagram but has no field table. Add the table.')
            continue
        others = written[name]
        for field in fields.keys() ^ others.keys():
            place = "the field table" if field in fields else "the diagram"
            found.append(f'The field {name}.{field} is missing in {place}. Add it.')
        for field in fields.keys() & others.keys():
            a, b = family(fields[field]), family(others[field])
            if a is not None and b is not None and a != b:
                found.append(
                    f"{name}.{field} is {fields[field]} in the diagram and {others[field]} in the field "
                    "table. Use the type that fits its description in both."
                )
    return [("Data Model", problem) for problem in sorted(found)]


def _endpoint_problems(parts: dict[str, str]) -> Problems:
    """Every endpoint that the document uses must be in the endpoint tables."""
    api = "API and Integrations"
    known: dict[str, set[str]] = {}
    for endpoint in _endpoints(parts.get(api, "")):
        known.setdefault(_path_key(endpoint.path), set()).add(endpoint.method)
    if not known:
        return []

    first_words = {path.split("/")[1] for path in known if path.count("/")}
    found: Problems = []
    for title, body in parts.items():
        for method, path in dict.fromkeys(METHOD_AND_PATH.findall(body)):
            key = _path_key(path)
            if key.count("/") < 1 or key.split("/")[1] not in first_words:
                continue  # The API of another service
            methods = known.get(key, set())
            if method in methods:
                continue
            if methods:
                found.append((title, f"{method} {path} does not exist. The endpoint table has "
                              f"{' and '.join(sorted(methods))} for this path. Use that."))
            else:
                found.append((api, f"{method} {path} is used in {title}, but no endpoint table has it. Add it."))

    if "password_hash" in parts.get("Data Model", "") and not re.search(
        r"password|forgot|reset", " ".join(known)
    ):
        found.append((api, "Users have a password but no endpoint resets it. Add the endpoints to ask for a "
                      "reset and to set the new password."))
    return found


def _role_problems(parts: dict[str, str]) -> Problems:
    """An endpoint must not allow a role that the permission table denies."""
    # role -> FR -> is viewing -> is the role denied in every such row?
    denied: dict[str, dict[tuple[str, bool], bool]] = {}
    for table in _tables(parts.get("Roles and Screens", "")):
        if not table.columns[0].lower().startswith("action"):
            continue
        for row in table.rows:
            viewing = bool(VIEWING.match(row[0]))
            for role, cell in zip(table.columns[1:], row[1:]):
                for requirement in _requirements(" ".join(row)):
                    key = (requirement, viewing)
                    rules = denied.setdefault(role, {})
                    rules[key] = rules.get(key, True) and bool(DENIED.fullmatch(cell))
    found = []
    for endpoint in _endpoints(parts.get("API and Integrations", "")):
        allowed = {name_key(role) for role in re.split(r",|/|;|\band\b|\(.*?\)", endpoint.roles)}
        for role, rules in denied.items():
            answers = [rules.get((r, endpoint.method == "GET")) for r in endpoint.requirements]
            if name_key(role) in allowed and answers and all(answers):
                found.append((
                    "API and Integrations",
                    f"{endpoint.method} {endpoint.path} allows {role}, but the Permissions table says No for "
                    f"{', '.join(sorted(endpoint.requirements))}. Follow the Permissions table.",
                ))
    return found


def _error_code_problems(parts: dict[str, str]) -> Problems:
    """Every error code that a flow returns must be in the error table."""
    api = "API and Integrations"
    defined = set()
    for table in _tables(parts.get(api, "")):
        if table.column("code") is not None and table.column("path") is None:
            defined |= {cell for row in table.rows for cell in row if ERROR_CODE.fullmatch(cell)}
    if not defined:
        return []
    used = set()
    for line in "\n".join(parts.values()).splitlines():
        if re.search(r"\b[45]\d\d\b", line):
            used |= set(ERROR_CODE.findall(line))
    return [(api, f"The error code {code} is used but is not in the error table. Add it.")
            for code in sorted(used - defined)]


def _screen_problems(parts: dict[str, str]) -> Problems:
    """The navigation and the screen actions must use the screens of the Screens table."""
    title, api = "Roles and Screens", "API and Integrations"
    screens = {_screen_key(name): name for name in screen_names(parts.get(title, ""))}
    if not screens:
        return []
    found: Problems = []
    steps = {_screen_key(name): name for name in navigation(parts.get(title, ""))[0].values()}
    if steps:
        found += [(title, f'The navigation has "{steps[key]}", but the Screens table has no screen with this name. '
                   "Add the screen, or use the exact name of the right one.") for key in steps.keys() - screens.keys()]
        found += [(title, f'The screen "{screens[key]}" is not in the navigation. Add it.')
                  for key in screens.keys() - steps.keys()]

    for table in _tables(parts.get(api, "")):
        number = next((i for i, name in enumerate(table.columns) if name.lower() == "screen"), None)
        if table.columns[0].lower() == "screen action" and number is not None:
            used = " ".join(_screen_key(row[number]) for row in table.rows)
            found += [(api, f'The Screen Actions table has no row for the screen "{screens[key]}". Add its lists '
                       "and buttons, and any endpoint they need.") for key in screens if key not in used]
    return sorted(found)


def _screen_key(name: str) -> str:
    # "Login Screen \n (All Roles)" is the screen "Login"
    name = re.sub(r"\(.*?\)|\\n.*", " ", name)
    return re.sub(r"(screen|page)$", "", name_key(name))


def _status_problems(parts: dict[str, str]) -> Problems:
    """Something must set every status, and the field tables must allow it."""
    data, api = "Data Model", "API and Integrations"
    fields = {name_key(word) for table in _tables(parts.get(data, "")) for row in table.rows
              for word in re.findall(r"\w+", " ".join(row))}
    changes = [table for table in _tables(parts.get(api, "")) if table.column("from") is not None
               and "to" in [name.lower() for name in table.columns]]
    set_by_something = {
        name_key(word) for table in changes for row in table.rows
        for word in re.findall(r"\w+", row[[name.lower() for name in table.columns].index("to")])
    }
    found: Problems = []
    for chart in _diagrams(parts.get(data, ""), "stateDiagram"):
        states = {state for pair in re.findall(r"^\s*(\w+|\[\*\])\s*-->\s*(\w+|\[\*\])", chart, re.MULTILINE)
                  for state in pair if state != "[*]"}
        for state in sorted(states):
            if fields and name_key(state) not in fields:
                found.append((data, f'The status "{state}" is in a status diagram but not in a field table. '
                              "Use the same status values in both."))
            if changes and name_key(state) not in set_by_something:
                found.append((api, f'Nothing sets the status "{state}". Add it to the Status Changes table '
                              "with the endpoint or job that sets it."))
    return found


def find_problems(document: str) -> Problems:
    """Return (title of the part to change, what to change) for every mistake that code can find."""
    parts = _split_parts(document)
    problems = _entity_problems(parts.get("Data Model", ""))
    for rule in (_endpoint_problems, _role_problems, _error_code_problems, _screen_problems, _status_problems):
        problems += rule(parts)
    return list(dict.fromkeys(problems))
