import importlib.util
from pathlib import Path
from lxml import etree

spec = importlib.util.spec_from_file_location("x2j", Path(__file__).parent / "00_xml2json.py")
x2j = importlib.util.module_from_spec(spec)
spec.loader.exec_module(x2j)

here = Path(__file__).parent
big = here / "Komplettes Modulhandbuch SWF - alle EXA-Prüfungsordnungen.xml"

root = x2j.load_xml(big)
print("root tag:", root.tag)

seqs = root.xpath("//fo:page-sequence", namespaces=x2j.NS)
print("num page-sequence:", len(seqs))
refs = [s.get("master-reference") for s in seqs]
print("refs:", refs)

cover_txt = " ".join(" ".join(seqs[0].itertext()).split())
print("\n--- COVER TEXT (first 3000 chars) ---")
print(cover_txt[:3000])

for i in [1, 2, 3, 40, 41]:
    txt = " ".join(" ".join(seqs[i].itertext()).split())
    print(f"\n--- mainPart[{i}] first 600 chars ---")
    print(txt[:600])

print("\n--- attributes of page-sequence elements ---")
for i, s in enumerate(seqs):
    print(i, dict(s.attrib))

print("\n--- all distinct attribute keys across doc ---")
keys = set()
for el in root.iter():
    keys.update(el.keys())
print(sorted(keys))

print("\n--- sample id= values ---")
ids = root.xpath("//*[@id]", namespaces=x2j.NS)
print("count with id:", len(ids))
for el in ids[:20]:
    print(etree.QName(el).localname, "id=", el.get("id"))

print("\n--- sample internal-destination values ---")
dests = root.xpath("//*[@internal-destination]", namespaces=x2j.NS)
print("count with internal-destination:", len(dests))
for el in dests[:20]:
    print(etree.QName(el).localname, "dest=", el.get("internal-destination"), "text=", "".join(el.itertext())[:60])

print("\n--- id values near start of each mainPart (first id in flow) ---")
for i, s in enumerate(seqs):
    first_id_el = s.xpath(".//*[@id][1]", namespaces=x2j.NS)
    if first_id_el:
        print(i, s.get("master-reference"), "->", first_id_el[0].get("id"))

print("\n--- modules per mainPart via structural grouping (single pass, document order) ---")
cur_idx = -1
groups = {}
cur = None
label = None
for el in root.iter():
    tag = etree.QName(el).localname if isinstance(el.tag, str) else None
    if tag == "page-sequence":
        cur_idx += 1
        continue
    if tag != "table-row":
        continue
    cells = el.xpath("./fo:table-cell", namespaces=x2j.NS)
    if not cells:
        continue
    first = x2j.clean(" ".join(x2j.block_lines(cells[0])))
    if x2j.is_label(cells[0]):
        if first == "Modultitel":
            cur = {}
            groups.setdefault(cur_idx, []).append(cur)
            continue
        if cur is None:
            continue
        label = first
        vals = [x2j.block_lines(c) for c in cells[1:] if not x2j.is_label(c)]
        cur.setdefault(label, [])
        if vals:
            cur[label].append(vals)
    elif cur is not None:
        vals = [x2j.block_lines(c) for c in cells]
        if "Modultitel" not in cur:
            cur["Modultitel"] = [vals[:1]]
            cur["Modulnummer"] = [vals[1:2]]
            label = None
        elif label:
            cur[label].append(vals)

for si in sorted(groups):
    mods_in_group = groups[si]
    m0 = mods_in_group[0]
    title0 = x2j.text_of(m0, "Modultitel", " ")
    numm0 = x2j.text_of(m0, "Modulnummer", " ")
    zu0 = x2j.text_of(m0, "Zuordnung zum Studiengang", " ")
    print(f"{si:3} n={len(mods_in_group):3} title0={title0!r} modulnr={numm0!r} zuordnung={zu0!r}")

print("\n--- a later, more distinctive module per group (skip generic boilerplate) ---")
for si in sorted(groups):
    mods_in_group = groups[si]
    # pick a module further in, skipping generic Kolloquium/Arbeit/Praxisphase
    pick = None
    for m in mods_in_group:
        t = x2j.text_of(m, "Modultitel", " ") or ""
        if t not in ("Kolloquium",) and "arbeit" not in t.lower() and "praxisphase" not in t.lower():
            pick = m
            break
    if pick is None:
        continue
    t = x2j.text_of(pick, "Modultitel", " ")
    nr = x2j.text_of(pick, "Modulnummer", " ")
    zu = x2j.text_of(pick, "Zuordnung zum Studiengang", " ")
    print(f"{si:3} title={t!r} modulnr={nr!r} zuordnung={zu!r}")

print("\n--- match each group against individual 00_modulliste_xml files by module-title set ---")
xml_dir = here / "00_modulliste_xml"
file_titlesets = {}
for f in sorted(xml_dir.glob("*.xml")):
    r2 = x2j.load_xml(f)
    mods2 = x2j.parse_modules(r2)
    titles = set()
    for m in mods2:
        t = x2j.text_of(m, "Modultitel", " ")
        if t:
            titles.add(t)
    file_titlesets[f.name] = titles
    print(f"{f.name}: {len(mods2)} modules, {len(titles)} distinct titles")

print("\n--- sanity check: does the bug also affect individual 00_modulliste_xml files? ---")
for fname in [
    "Modulhandbuch SWF Bachelor Angewandte Informatik Version 26.xml",
    "Modulhandbuch SWF Master Elektrotechnik 3-sem. Version 26.xml",
]:
    fp = xml_dir / fname
    r3 = x2j.load_xml(fp)
    cov = x2j.cover_info(r3)
    print(fname, "-> cover:", cov)
    mods3 = x2j.parse_modules(r3)
    for m in mods3[:3]:
        print("   ", x2j.text_of(m, "Modultitel", " "), "| zuordnung=", x2j.text_of(m, "Zuordnung zum Studiengang", " "))









