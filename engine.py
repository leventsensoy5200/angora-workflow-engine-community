"""Offline, deterministic planning only. No execution, credentials or network."""
import argparse
import heapq
import json
import re
import sys
from pathlib import Path

MAX_BYTES = 16 * 1024 * 1024
ID = re.compile(r"[a-z0-9][a-z0-9-]{0,79}\Z")

class PlanError(ValueError):
    pass

def fail(reason):
    raise PlanError(reason)

def parse_pairs(pairs):
    value = {}
    for key, item in pairs:
        if key in value:
            fail("DUPLICATE_JSON_KEY")
        value[key] = item
    return value

def load_json(path):
    try:
        with Path(path).open("rb") as stream:
            raw = stream.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            fail("INPUT_TOO_LARGE")
        return json.loads(raw.decode("utf-8"), object_pairs_hook=parse_pairs,
                          parse_constant=lambda _: fail("INVALID_JSON"))
    except (OSError, UnicodeError, json.JSONDecodeError, RecursionError) as exc:
        raise PlanError("INVALID_INPUT") from exc

def fields(value, required):
    if not isinstance(value, dict) or set(value) != set(required):
        fail("INVALID_FIELDS")

def version(value):
    if type(value) is not int or value != 1:
        fail("SCHEMA_VERSION")

def identifier(value):
    if not isinstance(value, str) or not ID.fullmatch(value):
        fail("INVALID_ID")
    return value

def description(value):
    if not isinstance(value, str) or not value.strip() or len(value) > 4096:
        fail("INVALID_TEXT")
    return value

def items(value, check, maximum=5000, minimum=0):
    if not isinstance(value, list) or not minimum <= len(value) <= maximum:
        fail("INVALID_LIST")
    result = [check(x) for x in value]
    if len(set(result)) != len(result):
        fail("DUPLICATE_LIST_ITEM")
    return result

def topological(skills, selected):
    # Sort unrelated nodes by id. Dependencies always precede their users.
    edges = {i: [] for i in selected}
    incoming = {i: 0 for i in selected}
    for i in selected:
        for dependency in skills[i]["requires"]:
            if dependency not in selected:
                fail("UNKNOWN_SKILL")
            edges[dependency].append(i)
            incoming[i] += 1
    ready = [i for i, n in incoming.items() if n == 0]
    heapq.heapify(ready)
    ordered = []
    while ready:
        i = heapq.heappop(ready)
        ordered.append(i)
        for dependent in edges[i]:
            incoming[dependent] -= 1
            if incoming[dependent] == 0:
                heapq.heappush(ready, dependent)
    if len(ordered) != len(selected):
        fail("CYCLE")
    return ordered

def build_plan(catalog, brief):
    fields(catalog, ("schema_version", "skills", "recipes"))
    fields(brief, ("schema_version", "project_type", "tags"))
    version(catalog["schema_version"])
    version(brief["schema_version"])
    project = identifier(brief["project_type"])
    tags = set(items(brief["tags"], identifier, 100, 1))
    if not isinstance(catalog["skills"], list) or not 1 <= len(catalog["skills"]) <= 5000:
        fail("INVALID_LIST")
    skills = {}
    for skill in catalog["skills"]:
        fields(skill, ("id", "title", "requires", "conflicts", "deliverable", "acceptance", "provenance"))
        i = identifier(skill["id"])
        if i in skills:
            fail("DUPLICATE_SKILL")
        description(skill["title"])
        description(skill["deliverable"])
        items(skill["requires"], identifier, 200)
        items(skill["conflicts"], identifier, 200)
        items(skill["acceptance"], description, 100, 1)
        p = skill["provenance"]
        fields(p, ("author", "source", "rights_status"))
        description(p["author"])
        description(p["source"])
        if p["rights_status"] not in ("original-example", "user-asserted-permission"):
            fail("UNCONFIRMED_RIGHTS_METADATA")
        skills[i] = skill
    for skill in skills.values():
        for target in skill["requires"] + skill["conflicts"]:
            if target not in skills:
                fail("UNKNOWN_SKILL")
    topological(skills, set(skills))
    if not isinstance(catalog["recipes"], list) or not 1 <= len(catalog["recipes"]) <= 5000:
        fail("INVALID_LIST")
    recipes = {}
    matches = []
    for recipe in catalog["recipes"]:
        fields(recipe, ("id", "project_type", "tags", "skills"))
        i = identifier(recipe["id"])
        if i in recipes:
            fail("DUPLICATE_RECIPE")
        recipes[i] = recipe
        rtype = identifier(recipe["project_type"])
        needed_tags = set(items(recipe["tags"], identifier, 100, 1))
        targets = items(recipe["skills"], identifier, 500, 1)
        if any(t not in skills for t in targets):
            fail("UNKNOWN_SKILL")
        if rtype == project and needed_tags <= tags:
            matches.append(recipe)
    if not matches:
        fail("NO_RECIPE")
    if len(matches) != 1:
        fail("AMBIGUOUS_RECIPE")
    recipe = matches[0]
    pending = list(recipe["skills"])
    chosen = set()
    while pending:
        i = pending.pop()
        if i not in chosen:
            chosen.add(i)
            pending.extend(skills[i]["requires"])
    for i in chosen:
        if chosen.intersection(skills[i]["conflicts"]):
            fail("CONFLICT")
    stages = []
    for i in topological(skills, chosen):
        s = skills[i]
        stages.append({"id": i, "title": s["title"], "requires": sorted(s["requires"]),
                       "deliverable": s["deliverable"], "acceptance": s["acceptance"],
                       "provenance": s["provenance"]})
    return {"schema_version": 1, "recipe": recipe["id"], "project_type": project,
            "execution": "not-executed", "stages": stages}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("catalog")
    parser.add_argument("brief")
    args = parser.parse_args()
    try:
        plan = build_plan(load_json(args.catalog), load_json(args.brief))
        print(json.dumps(plan, ensure_ascii=True, indent=2, sort_keys=True))
    except PlanError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    return 0

if __name__ == "__main__":
    sys.exit(main())
