"""Offline tests for pay_cert.py: amounts, checks, Thai words and numerals, and that a filled form changes only
the cells it should (every other part of the template byte-identical, the XML well-formed).

    python3 scripts/pay_cert_test.py
"""
import json
import re
import sys
import tempfile
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pay_cert as pc  # noqa: E402

NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
fails = 0


def check(cond, what):
    global fails
    if not cond:
        fails += 1
        print("FAIL", what)


def cells(xlsx: Path) -> dict:
    """Cell → text for inline strings and numbers; shared strings resolved."""
    z = zipfile.ZipFile(xlsx)
    shared = ["".join(t.text or "" for t in si.iter(f"{{{NS['m']}}}t"))
              for si in ET.fromstring(z.read("xl/sharedStrings.xml")).findall("m:si", NS)]
    out = {}
    for c in ET.fromstring(z.read(pc.SHEET)).iter(f"{{{NS['m']}}}c"):
        if c.get("t") == "inlineStr":
            out[c.get("r")] = "".join(t.text or "" for t in c.iter(f"{{{NS['m']}}}t"))
        elif c.get("t") == "s":
            out[c.get("r")] = shared[int(c.find("m:v", NS).text)]
    return out


# Amounts: whole satang, never floats.
check(pc.satang("1,850.5") == 185050 and pc.satang(0.1) == 10 and pc.satang("245.50") == 24550, "satang")
for bad in ("-5", "0", "1.234", "abc", "", "1,85", "1,2.5", "12,34,567"):
    try:
        pc.satang(bad)
        check(False, f"satang({bad!r}) should be refused")
    except ValueError:
        pass
check(pc.money(185050) == ("1,850", "50") and pc.money(100) == ("1", "00"), "money")
check(pc.baht_words(485.5) == "สี่ร้อยแปดสิบห้าบาทห้าสิบสตางค์", "baht words with satang")
check(pc.baht_words(1593.25) == "หนึ่งพันห้าร้อยเก้าสิบสามบาทยี่สิบห้าสตางค์", "baht words")
check(pc.item_date("2026-11-30") == "30 พ.ย. 2569" and pc.item_date("30-31 พ.ย. 69") == "30-31 พ.ย. 69", "item dates")
check(pc.sign_date("2026-12-02") == "2  /  ธันวาคม  /  2569" and pc.sign_date(None) is None, "signing date")

# Checks: never fill a form that does not add up or lacks what only the user can give.
ex = json.loads((HERE.parent / "examples" / "pay_cert_domestic.json").read_text(encoding="utf-8"))
r = pc.check(ex)
check(r["problems"] == [] and r["total"] == ("485", "50"), f"domestic example is clean: {r['problems']}")
for change, needle in [
    ({"total": 500}, "≠ the sum"), ({"form": "other"}, '"form"'), ({"items": []}, "no items"),
    ({"items": [{"date": "2026-11-30", "description": "x", "amount": 1}] * 12}, "use a second form"),
    ({"items": [{"date": "2026-02-30", "description": "x", "amount": 1}]}, "not a real date"),
    ({"items": [{"date": "", "description": "x", "amount": 1}]}, "no date"),
    ({"items": [{"date": "2026-11-30", "description": "", "amount": 1}]}, "no description"),
    ({"items": [{"date": "2026-11-30", "description": "x", "amount": -1}]}, "item 1"),
    ({"signer": {"name": "x", "position": ""}}, "signer position"),
    ({"signer": {"name": "x", "position": "y", "date": "1 ธ.ค."}}, "signer date"),
    ({"numerals": "roman"}, "numerals"),
]:
    probs = pc.check({**ex, **change}, )["problems"]
    check(any(needle in p for p in probs), f"{change} → {needle!r} in {probs}")
check(pc.check({**ex, "total": None})["problems"] == [], "total is optional")
be = pc.check({**ex, "items": [{"date": "2569-11-30", "description": "x", "amount": 1}], "total": None})["problems"]
check(any("Christian-era" in p and "2026-11-30" in p for p in be), f"a Buddhist-era year is refused: {be}")
be = pc.check({**ex, "signer": {"name": "x", "position": "y", "date": "2569-12-02"}})["problems"]
check(any("Christian-era" in p for p in be), "a Buddhist-era signing year is refused")
cc = pc.check({**ex, "items": [{"date": "2026-11-30", "description": "taxi\x0bA", "amount": 1}], "total": None})
check(any("control character" in p for p in cc["problems"]), "control characters are refused")
big = pc.check({**ex, "items": [{"date": "2026-11-30", "description": "x", "amount": "1,777,777.77"}], "total": None})
check(any("in words" in w for w in big["warnings"]), "a long amount in words warns")
check(any("date is long" in w for w in pc.check({**ex, "items": [{"date": "30 พฤศจิกายน - 1 ธันวาคม 2569",
      "description": "x", "amount": 1}], "total": None})["warnings"]), "a long free-text date warns")
check(pc.check(ex)["warnings"] == [], "the example descriptions fit")
long = {**ex, "items": [{"date": "2026-11-30", "description": "ก" * 41, "amount": 1}], "total": None}
check(pc.check(long)["warnings"] and not pc.check(long)["problems"], "a long description warns, does not refuse")
check(pc.printed_chars("ค่าแท็กซี่") == 6, "Thai marks take no width")

with tempfile.TemporaryDirectory() as d:
    d = Path(d)
    for form, words_ref, total_row in (("domestic", "B21", 19), ("abroad", "B19", 17)):
        spec = json.loads((HERE.parent / "examples" / f"pay_cert_{form}.json").read_text(encoding="utf-8"))
        out = d / f"{form}.xlsx"
        res = pc.fill(spec, out)
        check(res["ok"], f"{form}: filled")
        tpl, got = zipfile.ZipFile(pc.TEMPLATES / pc.FORMS[form]["file"]), zipfile.ZipFile(out)
        check(tpl.namelist() == got.namelist(), f"{form}: same parts")
        changed = [n for n in tpl.namelist() if tpl.read(n) != got.read(n)]
        check(sorted(changed) == sorted([pc.SHEET, "xl/styles.xml"]), f"{form}: only sheet and styles change: {changed}")
        for part in (pc.SHEET, "xl/styles.xml"):
            ET.fromstring(got.read(part))                     # well-formed, or this raises
        st = got.read("xl/styles.xml").decode()
        m = re.search(r'<cellXfs count="(\d+)">(.*?)</cellXfs>', st, re.S)
        check(int(m.group(1)) == len(re.findall(r"<xf ", m.group(2))), f"{form}: cellXfs count matches")
        c = cells(out)
        it = spec["items"]
        check(c["A8"] == pc.item_date(it[0]["date"]) and c["B8"] == it[0]["description"], f"{form}: row 8")
        check(c["C10"] == pc.money(pc.satang(it[2]["amount"]))[0], f"{form}: row 10 baht")
        check((c[f"C{total_row}"], c[f"D{total_row}"]) == pc.money(pc.satang(spec["total"])), f"{form}: total")
        check(c[words_ref].endswith("(" + pc.baht_words(spec["total"]) + ")"), f"{form}: words")
        check(c["B27"].strip() == f"({spec['signer']['name']})", f"{form}: name")
        check(c["B28"].strip() == f"ตำแหน่ง {spec['signer']['position']}", f"{form}: position")
        check("ลงชื่อ...." in c["B26"], f"{form}: ลงชื่อ left for the signature")
        check(("2569" in c["B29"]) == bool(spec["signer"]["date"]), f"{form}: signing date or dots")
        check("A11" not in c or c.get("A11", "") == "", f"{form}: unused rows stay empty")
        sheet = got.read(pc.SHEET).decode()
        style = lambda ref: re.search(rf'<c r="{ref}" s="(\d+)"', sheet).group(1)
        check(style("B8") == style("B10"), f"{form}: every description in the same 16 pt style")
        check('<pageSetUpPr fitToPage="1"/></sheetPr>' in sheet and
              re.search(r'<pageSetup fitToWidth="1" fitToHeight="1" paperSize="9"[^>]*r:id="rId1"/>', sheet),
              f"{form}: printed on one page, the rest of pageSetup kept")
    # A base style with another child (protection) and applyAlignment="0" still gives well-formed, aligned copies.
    st = ('<styleSheet xmlns="%s"><cellXfs count="1"><xf numFmtId="0" fontId="0" applyAlignment="0" '
          'applyProtection="1"><alignment horizontal="left"/><protection locked="0"/></xf></cellXfs></styleSheet>' % pc.MAIN)
    out, a, b = pc.add_styles(st, "0")
    xs = ET.fromstring(out).find("m:cellXfs", NS)
    check((a, b, xs.get("count"), len(xs)) == ("1", "2", "3", 3), "styles appended and counted")
    check([c.tag.split("}")[1] for c in xs[1]] == ["alignment", "protection"] and xs[1].get("applyAlignment") == "1"
          and xs[2].find("m:alignment", NS).get("horizontal") == "center", "alignment first, applied, protection kept")
    # One-page printing whatever the sheetPr looks like, and never twice.
    for before, want in [('<worksheet x="1"><dimension/>', '<worksheet x="1"><sheetPr><pageSetUpPr fitToPage="1"/></sheetPr>'),
                         ('<sheetPr codeName="a"/>', '<sheetPr codeName="a"><pageSetUpPr fitToPage="1"/></sheetPr>'),
                         ('<sheetPr><pageSetUpPr autoPageBreaks="0" fitToPage="0"/></sheetPr>',
                          '<sheetPr><pageSetUpPr fitToPage="1" autoPageBreaks="0"/></sheetPr>')]:
        got = pc.fit_one_page(before + '<pageSetup paperSize="9" fitToHeight="0"/></worksheet>')
        check(want in got and got.count('fitToHeight="1"') == 1 and 'fitToHeight="0"' not in got, f"fit {before}")
    # Thai numerals on request: dates, amounts and the signing date, nothing left in Arabic in the filled cells.
    res = pc.fill({**ex, "numerals": "thai"}, d / "thai.xlsx")
    c = cells(d / "thai.xlsx")
    check(c["A8"] == "๓๐ พ.ย. ๒๕๖๙" and c["C19"] == "๔๘๕" and c["D19"] == "๕๐", "Thai numerals")
    check(not re.search(r"\d", c["B29"].translate(str.maketrans("", "", "๐๑๒๓๔๕๖๗๘๙"))), "Thai signing date")
    try:                                   # a spec with problems never writes a file
        pc.fill({**ex, "total": 1}, d / "bad.xlsx")
        check(False, "bad spec filled")
    except SystemExit:
        check(not (d / "bad.xlsx").exists(), "no file for a bad spec")

print("PASS" if not fails else f"{fails} FAILED")
sys.exit(1 if fails else 0)
