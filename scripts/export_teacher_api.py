"""Offline, deterministic teacher handoff. Run with PYTHONPATH=backend."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
METHODS = {"get", "post", "put", "patch", "delete", "head", "options", "trace"}
SENSITIVE = {"email", "password", "captcha_token", "code_challenge"}


def load_openapi():
    # Settings normally reads backend/.env. Override before importing main;
    # clear inherited environment too so exports cannot depend on machine secrets.
    with patch.dict(os.environ, {}, clear=True):
        from app.core.config import Settings, get_settings
        with patch("app.core.config.get_settings", return_value=Settings(_env_file=None)):
            from app.main import app
            schema = app.openapi()
        get_settings.cache_clear()
    return schema


def resolve(schema, spec):
    while "$ref" in spec:
        node = schema
        for part in spec["$ref"].removeprefix("#/").split("/"):
            node = node[part.replace("~1", "/").replace("~0", "~")]
        spec = node
    return spec


def example(schema, spec, field="", depth=0):
    if field in SENSITIVE:
        return "{{" + field + "}}"
    spec = resolve(schema, spec)
    if depth > 12:
        return None
    if field.endswith("_url"):
        return "{{imageUrl}}"
    if field.endswith("_id"):
        return "{{" + field + "}}"
    for key in ("example", "default", "const"):
        if key in spec and spec[key] is not None:
            return spec[key]
    if spec.get("examples"):
        return spec["examples"][0]
    for key in ("anyOf", "oneOf"):
        if key in spec:
            return example(schema, next(s for s in spec[key] if s.get("type") != "null"), field, depth + 1)
    if "allOf" in spec:
        merged = {}
        for s in spec["allOf"]:
            merged.update(example(schema, s, depth=depth + 1))
        return merged
    if "enum" in spec:
        return spec["enum"][0]
    kind = spec.get("type")
    if kind == "object" or "properties" in spec:
        return {k: example(schema, v, k, depth + 1) for k, v in spec.get("properties", {}).items()}
    if kind == "array":
        return [example(schema, spec["items"], depth=depth + 1)] * max(1, spec.get("minItems", 0))
    if kind in {"integer", "number"}:
        return spec.get("minimum", 1)
    if kind == "boolean":
        return False
    formats = {"date": "{{eventDate}}", "date-time": "{{eventDateTime}}", "uuid": "{{uuid}}", "uri": "{{imageUrl}}"}
    if spec.get("format") in formats:
        return formats[spec["format"]]
    pattern = spec.get("pattern", "")
    if pattern == "^(approve|reject)$":
        return "approve"
    if pattern == "^(light|dark)$":
        return "light"
    if pattern.startswith("^#"):
        return "#336699"
    return "Example".ljust(spec.get("minLength", 1), "x")[:spec.get("maxLength", 100)]


def event(when, source):
    return {"listen": when, "script": {"type": "text/javascript", "exec": source.splitlines()}}


def build(schema):
    variables = {k: "" for k in (
        "baseUrl", "accessToken", "volunteerToken", "organizerToken", "adminToken",
        "email", "password", "captcha_token", "code_challenge", "eventDate", "eventDateTime", "uuid", "imageUrl",
        "allowRequest", "captureLoginAs")}
    folders, inventory = {}, []
    for path, path_spec in sorted(schema["paths"].items()):
        for method, op in sorted(path_spec.items()):
            if method not in METHODS:
                continue
            name = f"{method.upper()} {path}"
            inventory.append((method.upper(), path))
            tag = next(iter(op.get("tags", [])), "untagged")
            params = [resolve(schema, p) for p in path_spec.get("parameters", []) + op.get("parameters", [])]
            url = "{{baseUrl}}" + re.sub(r"\{([^}]+)\}", lambda m: "{{" + m[1] + "}}", path)
            query = []
            for p in params:
                if p["in"] == "path":
                    variables.setdefault(p["name"], "")
                elif p["in"] == "query":
                    value = example(schema, p.get("schema", {}), p["name"])
                    if p["name"].endswith("_id"):
                        variables.setdefault(p["name"], "")
                        value = "{{" + p["name"] + "}}"
                    query.append({"key": p["name"], "value": str(value).lower() if isinstance(value, bool) else str(value), "disabled": not p.get("required", False)})
            public_auth = path.rsplit("/", 1)[-1] in {"login", "register", "recover"}
            token = "adminToken" if "/admin/" in path else "organizerToken" if "/organizer/" in path else "volunteerToken" if "/me/" in path or path.endswith("/apply") else "accessToken"
            req = {"method": method.upper(), "header": [], "url": {"raw": url + (("?" + "&".join(p["key"] + "=" + p["value"] for p in query if not p["disabled"])) if any(not p["disabled"] for p in query) else ""), "host": ["{{baseUrl}}"], "path": url.removeprefix("{{baseUrl}}/").split("/"), "query": query},
                   "auth": {"type": "noauth"} if public_auth else {"type": "bearer", "bearer": [{"key": "token", "value": "{{" + token + "}}", "type": "string"}]},
                   "description": op.get("description", "") + "\nManual staging request. Review schema, ownership, state and examples before sending. Auth provider returns raw JSON for login/register/recover (recover currently {}). Supply tokens only in a private Postman environment. No automatic seed."}
            content = resolve(schema, op["requestBody"]).get("content", {}) if "requestBody" in op else {}
            if "application/json" in content:
                media = content["application/json"]
                body = media.get("example", example(schema, media.get("schema", {})))
                req["header"].append({"key": "Content-Type", "value": "application/json"})
                req["body"] = {"mode": "raw", "raw": json.dumps(body, ensure_ascii=False, indent=2), "options": {"raw": {"language": "json"}}}
            elif "multipart/form-data" in content:
                spec = resolve(schema, content["multipart/form-data"]["schema"])
                req["body"] = {"mode": "formdata", "formdata": [{"key": k, "type": "file", "src": []} if resolve(schema, v).get("format") == "binary" else {"key": k, "type": "text", "value": str(example(schema, v, k))} for k, v in spec.get("properties", {}).items()]}
            for placeholder in re.findall(r"\{\{([A-Za-z_][A-Za-z_0-9]*)\}\}", json.dumps(req)):
                variables.setdefault(placeholder, "")
            statuses = [int(s) for s in op.get("responses", {}) if s.isdigit() and 200 <= int(s) < 300] or [200]
            tests = f"pm.test('Route success status', () => pm.expect(pm.response.code).to.be.oneOf({json.dumps(statuses)}));\n"
            media_type = "text/csv" if path.endswith(("export-csv", "audit-logs/export")) else "application/pdf" if path.endswith("/pdf") else None
            if media_type:
                tests += f"if (pm.response.code === 200) pm.test('Download content type', () => pm.expect(pm.response.headers.get('Content-Type')).to.include('{media_type}'));\n"
                tests += "if (pm.response.code === 200) pm.test('Download has bytes', () => pm.expect(pm.response.responseSize).to.be.above(0));\n"
            elif 204 not in statuses:
                tests += "if (pm.response.code >= 200 && pm.response.code < 300) pm.test('JSON response', () => pm.response.json());\n"
            if 204 in statuses:
                tests += "if (pm.response.code === 204) pm.test('Empty 204 body', () => pm.expect(pm.response.text()).to.equal(''));\n"
            if path.endswith("/auth/login"):
                tests += """if (pm.response.code === 200) {
  const account = pm.variables.get('captureLoginAs');
  const body = pm.response.json();
  pm.test('Raw provider access token', () => pm.expect(body.access_token).to.be.a('string'));
  if (['volunteer', 'organizer', 'admin'].includes(account) && body.access_token) {
    pm.variables.set(account + 'Token', body.access_token);
  }
}
"""
            events = [event("test", tests)]
            # PDF reads can upload a cache object and update its DB metadata.
            if method not in {"get", "head", "options"} or (method == "get" and path == "/api/v1/certificates/{code}/pdf"):
                events.insert(0, event("prerequest", "if (pm.variables.get('allowRequest') !== " + json.dumps(name) + ") {\n  pm.execution.skipRequest();\n}"))
            folders.setdefault(tag, []).append({"name": name, "request": req, "event": events, "response": []})
    collection = {"info": {"name": "Teacher API handoff", "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json", "description": "Generated offline from app.main.app.openapi(). Writes require allowRequest equal to the exact request name; use individual Send only. Requires Postman with pm.execution.skipRequest support. Never run this collection blindly."}, "item": [{"name": tag, "item": items} for tag, items in sorted(folders.items())]}
    environment = {"name": "Teacher staging - blank private values", "values": [{"key": k, "value": v, "enabled": True, "type": "secret" if "token" in k.lower() or k == "password" else "default"} for k, v in sorted(variables.items())], "_postman_variable_scope": "environment"}
    return collection, environment, inventory


def export(output):
    schema = load_openapi()
    collection, environment, inventory = build(schema)
    output.mkdir(parents=True, exist_ok=True)
    for name, value in (("teacher.postman_collection.json", collection), ("teacher.postman_environment.json", environment), ("openapi.json", schema)):
        (output / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (output / "endpoint-inventory.md").write_text("# Endpoint inventory\n\nGenerated from local OpenAPI; not a live acceptance result.\n\nOperations: " + str(len(inventory)) + "\n\n| Method | Path |\n| --- | --- |\n" + "".join(f"| {method} | `{path}` |\n" for method, path in inventory), encoding="utf-8")
    return len(inventory)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "docs" / "api")
    args = parser.parse_args()
    print(f"Exported {export(args.output)} operations into {args.output}")
