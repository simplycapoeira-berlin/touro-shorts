"""What the friends' wall needs to match the app's Share list (sync-wall/SKILL.md).

Reads two db_list files (one JSON document per line, after a notice) and prints the poster ids to copy
and the documents to write and delete, as JSON. Changes nothing itself."""

import json
import sys


def documents(path):
    found = {}
    for line in open(path, encoding="utf-8"):
        start = line.find("{")
        if start < 0:
            continue
        try:
            doc = json.loads(line[start:])
        except json.JSONDecodeError:
            continue
        if isinstance(doc, dict) and "id" in doc and isinstance(doc.get("data"), dict):
            found[doc["id"]] = doc
    return found


def plan(app, wall):
    copy, write = [], []
    for key, doc in sorted(app.items()):
        data, there = dict(doc["data"]), wall.get(key)
        poster = data.get("thumb")
        kept = there and poster and there["data"].get("from") == poster
        if poster:
            data["from"] = poster
            data["thumb"] = there["data"]["thumb"] if kept else poster
            if not kept:
                copy.append(poster)
        if there and there["data"] == data:
            continue
        op = {"op": "set", "path": f"videos/{key}", "data": data}
        if there:
            op["ifVersion"] = there["version"]
        write.append(op)
    delete = [
        {"op": "delete", "path": f"videos/{k}", "ifVersion": d["version"]}
        for k, d in sorted(wall.items())
        if k not in app
    ]
    return {"copy": sorted(set(copy)), "write": write, "delete": delete}


if __name__ == "__main__":
    print(json.dumps(plan(documents(sys.argv[1]), documents(sys.argv[2])), indent=1, ensure_ascii=False))
