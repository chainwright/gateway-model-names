#!/usr/bin/env python3
"""Finds LLM Gateway model names in docs, SDKs, skills and MCP code that are gone or about to be retired.

  python3 check_model_names.py assemblyai-skill assemblyai-python-sdk llms-full.txt
  python3 check_model_names.py --write gpt-5.6-luna --within 30 assemblyai-skill

Compares them with GET /v1/models, which needs no key, so this can run in CI without a secret.
A name counts when it is in code or a table near a mention of the LLM Gateway. Tests
and lines that already say a model was removed are skipped.
Exit code 1 if a name is gone. A name with a retirement_date is only a warning.

--write MODEL edits the files: in code the name becomes MODEL, in a table the row or the entry is removed.
--within DAYS treats a name that retires within that many days as gone.
"""
import argparse, datetime, json, os, re, sys, time, urllib.request

args = argparse.ArgumentParser()
args.add_argument("paths", nargs="*")
args.add_argument("--write", metavar="MODEL")
args.add_argument("--within", type=int, metavar="DAYS")
args = args.parse_args()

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
if args.write and (args.write not in live or live[args.write]): sys.exit(f"{args.write} is not on the live list, or it is being retired. Nothing was changed.")
soon = time.time() + args.within * 86400 if args.within is not None else 0


def without(line, name):
    """A table line without this name, or None when the whole row is about it."""
    cells = line.split("|")
    for i, cell in enumerate(cells):
        entries = re.split(r",\s*", cell.strip())
        kept = [e for e in entries if f"`{name}`" not in e]
        if len(kept) == len(entries): continue
        if not kept: return None
        cells[i] = " " + ", ".join(kept) + " "
    return "|".join(cells)


gone, retiring, read, edited, same = {}, {}, 0, [], []
for path in files(args.paths):
    read += 1
    out = {}
    lines = open(path, encoding="utf-8", errors="surrogateescape", newline="").read().split("\n")
    for i, line in enumerate(lines):
        names = IN_CODE.findall(line) + (IN_TABLE.findall(line) if line.startswith("|") else [])
        if not names or NOTED.search(line) or not GATEWAY.search(path + "\n".join(lines[max(0, i - 40):i + 6])): continue
        for name in names:
            if name not in live or 0 < live[name] < soon:
                gone.setdefault(name, []).append(f"{path}:{i + 1}")
                now = out.get(i, line)
                if now is None: continue
                out[i] = without(now, name) if line.startswith("|") else re.sub(r"(?<![\w.-])" + re.escape(name) + r"(?![\w.-])", args.write or name, now)
            elif live[name]: retiring.setdefault(name, []).append(f"{path}:{i + 1}")
    if args.write and out:
        new = [out.get(i, line) or "" for i, line in enumerate(lines)]
        for i in out:
            near = "\n".join(new[max(0, i - 8):i + 9])
            if "fallbacks" in near and not lines[i].startswith("|") and IN_CODE.findall(near).count(args.write) > 1: same.append(f"{path}:{i + 1}")
        with open(path, "w", encoding="utf-8", errors="surrogateescape", newline="") as f:
            f.write("\n".join(l for l in (out.get(i, line) for i, line in enumerate(lines)) if l is not None))
        edited.append(path)
if not read: sys.exit("No files to read. Pass the folders or files to check.")
for name, where in sorted(gone.items()): print(f"GONE {name}\n  " + "\n  ".join(where))
for name, where in sorted(retiring.items()):
    print(f"RETIRES {datetime.datetime.fromtimestamp(live[name], datetime.timezone.utc):%Y-%m-%d} {name}\n  " + "\n  ".join(where))
print(f"{read} files read, {sum(map(len, gone.values()))} places with a name that is gone, {sum(map(len, retiring.values()))} with one that is being retired")
if same: print("CHECK a fallback may now be the same model as the one it backs up\n  " + "\n  ".join(same))
if args.write: print("\n  ".join([f"{len(edited)} files edited. Read the diff: text around a name is not rewritten."] + edited))
sys.exit(bool(gone) and not args.write)
