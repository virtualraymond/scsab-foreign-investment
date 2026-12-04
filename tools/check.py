"""Consistency checks over the generated files of SCSAB Foreign Investment.

Run from anywhere:  python3 -I tools/check.py     (exit code 1 when a check fails)
Stdlib only; imports nothing from generate.py (the type list is parsed from its source).
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
errors = []


def read(p):
    return p.read_text(encoding="utf-8-sig")


def fail(msg):
    errors.append(msg)


def rel(p):
    return str(p.relative_to(ROOT))


txt_files = sorted((ROOT / "common").rglob("*.txt"))
gui_files = sorted((ROOT / "gui").glob("*.gui"))
loc_file = ROOT / "localization/english/zwfit_l_english.yml"
gen_src = read(ROOT / "tools/generate.py")


def strip_code(text):
    """Remove "..." strings and # comments (strings first: they may hold a #)."""
    out = []
    for line in text.splitlines():
        line = re.sub(r'"[^"\n]*"', '""', line)
        line = line.split("#", 1)[0]
        out.append(line)
    return "\n".join(out)


# 1. brace balance per file
for p in txt_files + gui_files:
    code = strip_code(read(p))
    depth = 0
    for n, line in enumerate(code.splitlines(), 1):
        for ch in line:
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth < 0:
                    fail(f"1. {rel(p)}:{n}: closing brace without opening brace")
                    depth = 0
    if depth != 0:
        fail(f"1. {rel(p)}: braces unbalanced (depth {depth} at end of file)")

# 2. localization keys used by the GUI files exist
loc_keys = set(re.findall(r"^ ([A-Za-z0-9_.]+):", read(loc_file), re.M))
for p in gui_files:
    for n, line in enumerate(read(p).splitlines(), 1):
        for m in re.finditer(r'\b(?:text|tooltip)\s*=\s*"([^"]*)"', line):
            key = m.group(1)
            if key.startswith("[") or not key.startswith("zwfit_"):
                continue
            if key not in loc_keys:
                fail(f"2. {rel(p)}:{n}: localization key {key} missing in {rel(loc_file)}")

# 3. scripted GUIs referenced by the GUI files are defined
sgui_defs = set()
for p in (ROOT / "common/scripted_guis").glob("*.txt"):
    sgui_defs |= set(re.findall(r"^(zwfit_\w+)\s*=\s*\{", read(p), re.M))
hud_text = ""
for p in gui_files:
    t = read(p)
    if p.name == "0000_zwfit_hud.gui":
        hud_text = t
    for n, line in enumerate(t.splitlines(), 1):
        for name in re.findall(r"GetScriptedGui\('(zwfit_\w+)'\)", line):
            if name not in sgui_defs:
                fail(f"3. {rel(p)}:{n}: scripted GUI {name} is not defined in common/scripted_guis")

# 4. effect calls `zwfit_x = yes` are defined (as an effect, or as a trigger when used as one)
effect_defs, trigger_defs = set(), set()
for p in (ROOT / "common/scripted_effects").glob("*.txt"):
    effect_defs |= set(re.findall(r"^(?:REPLACE:|INJECT:)?(zwfit_\w+)\s*=\s*\{", read(p), re.M))
for p in (ROOT / "common/scripted_triggers").glob("*.txt"):
    trigger_defs |= set(re.findall(r"^(zwfit_\w+)\s*=\s*\{", read(p), re.M))
for p in txt_files:
    for n, line in enumerate(strip_code(read(p)).splitlines(), 1):
        m = re.match(r"\s*(zwfit_\w+)\s*=\s*yes\b", line)
        if m and m.group(1) not in effect_defs and m.group(1) not in trigger_defs:
            fail(f"4. {rel(p)}:{n}: {m.group(1)} = yes is neither a scripted effect nor a scripted trigger")

# 5. no debug_log in prod builds
mprod = re.search(r"^PROD\s*=\s*(True|False)", gen_src, re.M)
if not mprod:
    fail("5. PROD flag not found in tools/generate.py")
elif mprod.group(1) == "True":
    for p in txt_files:
        for n, line in enumerate(read(p).splitlines(), 1):
            if line.lstrip().startswith("debug_log ="):
                fail(f"5. {rel(p)}:{n}: debug_log line in a PROD build")

# 6. per-type scripted GUIs exist and the HUD references each
mt = re.search(r'^TYPES = """(.*?)"""', gen_src, re.M | re.S)
if not mt:
    fail("6. TYPES list not found in tools/generate.py")
    types = []
else:
    types = mt.group(1).split()
for s in types:
    for kind in ("tick", "tick10", "why", "drop"):
        name = f"zwfit_{kind}_{s}"
        if name not in sgui_defs:
            fail(f"6. scripted GUI {name} is not defined")
        if f"GetScriptedGui('{name}')" not in hud_text:
            fail(f"6. gui/0000_zwfit_hud.gui does not reference {name}")

# 7. Phase B: the planner is the scripted GUI zwfit_run, run by the HUD worker zwfit_run_go
if "zwfit_run" not in sgui_defs:
    fail("7. scripted GUI zwfit_run is not defined")
if "name = zwfit_run_go" not in hud_text or "GetScriptedGui('zwfit_run')" not in hud_text:
    fail("7. gui/0000_zwfit_hud.gui has no zwfit_run_go worker calling zwfit_run")
eff_text = read(ROOT / "common/scripted_effects/zwfit_effects.txt")
sg_text = read(ROOT / "common/scripted_guis/zwfit_scripted_guis.txt")
if "zwfit_run_req" not in eff_text:
    fail("7. zwfit_effects.txt does not set zwfit_run_req")
for marker in ("zwfit_cands", "zwfit_found"):
    if marker in eff_text:
        fail(f"7. planner body ({marker}) is still in zwfit_effects.txt")
    if marker not in sg_text:
        fail(f"7. planner body ({marker}) is missing from zwfit_scripted_guis.txt")
for gone in ("zwfit_domnow", "zwfit_extra", "zwfit_sync_dom", "scope:zw_scope_wanted_construction_num"):
    for p in txt_files + gui_files:
        txt = read(p)
        # SCSAB's own railway effect (copied) legitimately reads scope:zw_scope_...; it still runs
        # in SCSAB's pulse scope. The request step in zwfit_effects.txt reads it once as well.
        if gone in txt and not (gone.startswith("scope:zw_scope") and p.name in ("zwfit_effects.txt", "zwfit_railway.txt")):
            fail(f"7. {rel(p)} still mentions {gone}")

if errors:
    print("check.py: %d problem(s)" % len(errors))
    for e in errors[:100]:
        print(" ", e)
    if len(errors) > 100:
        print("  ... %d more" % (len(errors) - 100))
    sys.exit(1)
print(f"check.py: OK ({len(txt_files)} script files, {len(gui_files)} gui files, {len(types)} building types)")
