"""Rebase the Arabic locres onto game build 26640691 (2026-11-17 patch: Bardic Infusion lute tarstone, photo-mode hide toggles, Harden tutorial; +14/-1 keys, 1 changed).

Same method as 171_update_b26315250.py: new stock en/Game.locres is the source; Arabic comes from
NEW (new_strings_b26640691.json), then the corpus row for the same key with unchanged English, then
same-English reuse. Validates tag/placeholder parity, imports, and rewrites 04_final_corpus.jsonl.
"""
import csv, json, re, subprocess, sys, io, os, collections
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
W = r"C:\Users\Faisal\Ai\Mods Dev\MortalShell2\localization_workspace"
NB = W + r"\b26640691_inputs"      # en.csv/en.locres = stock en Game.locres of build 26640691
L = os.path.join(W, "scripts", "_tools", "UnrealLocres.exe")
with open(NB + r"\en.csv", encoding="utf-8-sig", newline="") as f:
    r = csv.reader(f); next(r); en = {row[0]: row[1] for row in r if row}
cp = W + r"\04_final_corpus.jsonl"
corp = {}
for l in open(cp, encoding="utf-8"):
    x = json.loads(l); corp[x["key"]] = x
norm = lambda s: re.sub(r"\s+", " ", s.translate({0x2018: "'", 0x2019: "'", 0x201C: '"', 0x201D: '"'})).strip()
by_text = collections.defaultdict(collections.Counter)
for x in corp.values(): by_text[norm(x["source_en"])][x["ar"]] += 1

OV = {}
_nw = NB + r"\new_strings_b26640691.json"
NEW = json.load(open(_nw, encoding="utf-8")) if os.path.exists(_nw) else {}
OV.update(NEW)
missing = [k for k in OV if k not in en]
assert not missing, f"override keys not in the game's locres: {missing[:3]}"

tok = lambda s: sorted(re.findall(r"<[^>]*>|\{[^}]*\}|%[sd]", s))
rows, bad, src = [], [], collections.Counter()
for k, e in en.items():
    if k in OV: t, how = OV[k], "override"
    elif k in corp and norm(corp[k]["source_en"]) == norm(e): t, how = corp[k]["ar"], "same key"
    elif by_text[norm(e)]: t, how = by_text[norm(e)].most_common(1)[0][0], "same text"
    else: src["english (untranslated)"] += 1; continue
    src[how] += 1
    if tok(e) != tok(t): bad.append((k, f"token mismatch en={tok(e)} ar={tok(t)}"))
    rows.append((k, e, t))
print("keys", len(en), dict(src), "parity problems", len(bad))
for b in bad[:15]: print("  ", b[0][-50:], b[1][:140])
# Cutscene VO subtitles are drawn by the engine's canvas renderer (LTR, no bidi): ship them pre-shaped.
sys.path.insert(0, W + r"\scripts")
from arabic_visual import to_visual
ENGINE_SUBTITLE_TABLES = ("ST_WakeUpLevelSequence/", "ST_ShellKeeperIntroLevelSequence/")
with open(NB + r"\ar_new.csv", "w", encoding="utf-8", newline="") as fh:
    w = csv.writer(fh, lineterminator="\n"); w.writerow(["key", "source", "target"])
    for k, e, t in rows:
        w.writerow([k, e, to_visual(t) if k.startswith(ENGINE_SUBTITLE_TABLES) else t])
res = subprocess.run([L, "import", "en.locres", "ar_new.csv", "-o", "ar_new.locres"], capture_output=True, text=True, cwd=NB)
print(res.stdout[-120:], res.stderr[-300:])

with open(cp, "w", encoding="utf-8", newline="\n") as fh:
    for k, e, t in rows: fh.write(json.dumps({"key": k, "source_en": e, "ar": t}, ensure_ascii=False) + "\n")
print("corpus rows", len(rows))
