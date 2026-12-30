#!/usr/bin/env python3
"""Finds LLM Gateway model names in docs, SDKs, skills and MCP code that are gone or about to be retired.

  python3 check_model_names.py assemblyai-skill assemblyai-python-sdk llms-full.txt

Compares them with GET /v1/models, which needs no key, so this can run in CI without a secret.
A name counts when it is in code or a table near a mention of the LLM Gateway. Tests
and lines that already say a model was removed are skipped.
Exit code 1 if a name is gone. A name with a retirement_date is only a warning.
"""
import datetime, json, os, re, sys, urllib.request

URL = "https://llm-gateway.assemblyai.com/v1/models"
EXT = (".md", ".mdx", ".py", ".ts", ".tsx", ".js", ".mjs", ".txt", ".ipynb")
SKIP = re.compile(r"(^|/)(\.git|node_modules|dist|tests?|__tests__|CHANGELOG[^/]*|superpowers|[\w-]*-workspace)(/|$)")
NOTED = re.compile(r"removed|retired|sunset|deprecated|no longer", re.I)  # the line already tells the reader
GATEWAY = re.compile(r"llm[-_ ]?gateway|fallbacks|service_tier", re.I)


def files(paths):
    for path in paths:
        if not os.path.exists(path): sys.exit(f"No such file or folder: {path}")
        if os.path.isfile(path): yield path
        for root, _, names in os.walk(path):
            yield from (f for f in (os.path.join(root, n) for n in names) if f.endswith(EXT) and not SKIP.search(f))


with urllib.request.urlopen(URL, timeout=30) as response:
    live = {m["id"]: m.get("retirement_date") or 0 for m in json.load(response)["data"]}
# Families come from the live list, plus a few that could disappear from it completely. AssemblyAI's speech models are not on it.
families = {re.match(r"[a-z]+", name)[0] for name in live if not name.startswith("assemblyai-")} | {"assemblyai-gemma", "claude", "deepseek", "gemini", "gemma", "gpt", "grok", "kimi", "mistral", "qwen"}
FAMILY = r"((?:" + "|".join(sorted(families)) + r")(?=[\w.-]*\d)[\d-][\w.-]*)"
IN_CODE = re.compile(r"""\bmodel["']?\s*[=:]\s*\\?["']""" + FAMILY)
IN_TABLE = re.compile("`" + FAMILY + "`")
gone, retiring, read = {}, {}, 0
for path in files(sys.argv[1:]):
    read += 1
    lines = open(path, encoding="utf-8", errors="ignore").read().split("\n")
    for i, line in enumerate(lines):
        names = IN_CODE.findall(line) + (IN_TABLE.findall(line) if line.startswith("|") else [])
        if not names or NOTED.search(line) or not GATEWAY.search(path + "\n".join(lines[max(0, i - 40):i + 6])): continue
        for name in names:
            if name not in live: gone.setdefault(name, []).append(f"{path}:{i + 1}")
            elif live[name]: retiring.setdefault(name, []).append(f"{path}:{i + 1}")
if not read: sys.exit("No files to read. Pass the folders or files to check.")
for name, where in sorted(gone.items()): print(f"GONE {name}\n  " + "\n  ".join(where))
for name, where in sorted(retiring.items()):
    print(f"RETIRES {datetime.datetime.fromtimestamp(live[name], datetime.timezone.utc):%Y-%m-%d} {name}\n  " + "\n  ".join(where))
print(f"{read} files read, {sum(map(len, gone.values()))} places with a name that is gone, {sum(map(len, retiring.values()))} with one that is being retired")
sys.exit(bool(gone))
