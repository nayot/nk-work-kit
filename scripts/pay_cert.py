#!/usr/bin/env python3
"""
pay_cert.py — fill in BUU's ใบรับรองการจ่ายเงิน (payment certificate) for expenses without a proper receipt.

    python3 pay_cert.py check SPEC.json               amounts, total, baht words, problems (prints JSON)
    python3 pay_cert.py fill SPEC.json OUT.xlsx [--pdf] [--png]
                                                      the filled form; --pdf also OUT.pdf (LibreOffice),
                                                      --png also OUT-page1.png (pdftoppm) to check it;
                                                      exit 1 if the PDF is not exactly one page
    python3 pay_cert.py words 1850.50                 Thai baht words
    python3 pay_cert.py where                         the template files

Two forms, in templates/finance/ (the finance office's own .xlsx files; only their author fields blanked):

  "domestic"  บ.๖-๒ ใบรับรองการจ่ายเงิน: an expense in Thailand for which no receipt can be obtained from the
              payee ("ไม่อาจเรียกใบเสร็จรับเงินจากผู้รับเงินได้"), e.g. a taxi, motorcycle taxi or market stall;
              its note cites the 2553 travel and training expense announcement. 11 item rows.
  "abroad"    ใบรับรองการจ่ายเงิน (34-15): a payment abroad where local law or custom issues no receipt, or the
              receipt does not meet ข้อ ๑๒ of BUU's payment regulation. 9 item rows.

SPEC.json (examples/pay_cert_domestic.json, examples/pay_cert_abroad.json):

    {"form": "domestic" | "abroad",
     "items": [{"date": "2026-11-30" | "<as written>", "description": "...", "amount": 120.5}, ...],
     "total": 120.5,                      optional: when given it must equal the sum of the items
     "signer": {"name": "...", "position": "...", "date": "2026-12-01" | null},
     "numerals": "arabic" | "thai"}       default arabic (BUU rule from 01.11.2569; see build_memo.py)

The person who paid signs the form by hand: ลงชื่อ stays blank. A signer date of null leaves the date line's
dots for the date of signing. Item dates in ISO form print as "30 พ.ย. 2569"; anything else prints as given.

Writes only OUT.xlsx (and OUT.pdf / OUT-page1.png). Stdlib only. The template is edited at the XML level: the
sheet's cells are replaced in place, four cell styles are appended (items and total: right-aligned and centred), the
sheet is set to print on one page (34-15 is wider than A4 portrait at its margins), and
every other part of the file (logo, borders, page set-up) is copied unchanged.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
import zipfile
import xml.etree.ElementTree as ET
from copy import deepcopy
from datetime import date
from pathlib import Path
from xml.sax.saxutils import escape, unescape

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from edu_claim import baht_words  # noqa: E402  (the same Thai baht words as the education claim forms)

TEMPLATES = HERE.parent / "templates" / "finance"
# Widths in points at TH SarabunPSK 16 pt, estimated from the column widths (Tahoma 11 default font, 7 px per
# unit + 5 px) with a margin: column A (item date), B (description), B to D (the baht-words line).
FORMS = {
    "domestic": {"file": "ใบรับรองการจ่ายเงิน-บ6-2-ในประเทศ.xlsx", "rows": range(8, 19), "total": 19,
                 "words": "B21", "name": "B27", "position": "B28", "date": "B29",
                 "date_pt": 78, "desc_pt": 212, "words_pt": 340},
    "abroad": {"file": "ใบรับรองการจ่ายเงิน-34-15-ต่างประเทศ.xlsx", "rows": range(8, 17), "total": 17,
               "words": "B19", "name": "B27", "position": "B28", "date": "B29",
               "date_pt": 78, "desc_pt": 242, "words_pt": 355},
}
MAIN = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
BAD_XML = re.compile("[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]")      # not allowed in XML 1.0
SHEET = "xl/worksheets/sheet1.xml"
MONTHS = ["มกราคม", "กุมภาพันธ์", "มีนาคม", "เมษายน", "พฤษภาคม", "มิถุนายน", "กรกฎาคม", "สิงหาคม", "กันยายน",
          "ตุลาคม", "พฤศจิกายน", "ธันวาคม"]
MONTHS_SHORT = ["ม.ค.", "ก.พ.", "มี.ค.", "เม.ย.", "พ.ค.", "มิ.ย.", "ก.ค.", "ส.ค.", "ก.ย.", "ต.ค.", "พ.ย.", "ธ.ค."]
THAI_DIGITS = str.maketrans("0123456789", "๐๑๒๓๔๕๖๗๘๙")


# ---------------------------------------------------------------- amounts and text

def satang(v) -> int:
    """An amount as whole satang; refuses negative, zero, more than two decimals and commas that are not
    thousands separators ("1,85" is refused, not read as 185)."""
    s = str(v).strip()
    if not re.fullmatch(r"(\d{1,3}(,\d{3})+|\d+)(\.\d{1,2})?", s):
        raise ValueError(f"amount {v!r} is not a positive number with at most two decimals")
    baht, _, st = s.replace(",", "").partition(".")
    n = int(baht) * 100 + int((st + "00")[:2])
    if n <= 0:
        raise ValueError(f"amount {v!r} must be more than zero")
    return n


def money(n: int) -> tuple[str, str]:
    """Satang → ("1,850", "50")."""
    b, s = divmod(n, 100)
    return f"{b:,}", f"{s:02d}"


def iso(v):
    """A Christian-era YYYY-MM-DD date, or None (a Buddhist-era year such as 2569 is not one: see check)."""
    try:
        d = date.fromisoformat(v) if isinstance(v, str) and re.fullmatch(r"\d{4}-\d\d-\d\d", v) else None
    except ValueError:
        return None
    return d if d and 1950 <= d.year <= 2200 else None


def date_problem(v):
    if not (isinstance(v, str) and re.fullmatch(r"\d{4}-\d\d-\d\d", v)) or iso(v):
        return None
    if int(v[:4]) >= 2400:
        return f"{v}: write the Christian-era year (YYYY-MM-DD, e.g. {int(v[:4]) - 543}{v[4:]}); it prints in พ.ศ."
    return f"{v} is not a real date"


def item_date(v) -> str:
    d = iso(v)
    return f"{d.day} {MONTHS_SHORT[d.month - 1]} {d.year + 543}" if d else str(v or "").strip()


def sign_date(v):
    d = iso(v)
    return f"{d.day}  /  {MONTHS[d.month - 1]}  /  {d.year + 543}" if d else None


def printed_chars(text: str) -> int:
    """Characters that take width: Thai vowel and tone marks above and below (Mn) take none."""
    return sum(1 for c in text if unicodedata.category(c) != "Mn")


# TH SarabunPSK 16 pt advance widths in points (measured with fontTools): space, dot, other printed characters.
PT_SPACE, PT_DOT, PT_CHAR = 3.46, 2.59, 5.7


def width(text: str) -> float:
    return sum(PT_SPACE if c == " " else PT_DOT if c == "." else PT_CHAR
               for c in text if unicodedata.category(c) != "Mn")


WORDS_LABEL = "จำนวนเงิน (ตัวอักษร)  ("


def check(spec: dict) -> dict:
    """Everything the form will show, plus a list of problems (an empty list = ready to fill)."""
    probs, warn = [], []
    form = FORMS.get(spec.get("form"))
    if not form:
        return {"problems": ['"form" must be "domestic" (บ.6-2) or "abroad" (34-15)'], "warnings": []}
    items = spec.get("items") or []
    if not items:
        probs.append("no items")
    if len(items) > len(form["rows"]):
        probs.append(f"{len(items)} items, the form has {len(form['rows'])} rows: use a second form")
    rows, total = [], 0
    for i, it in enumerate(items, 1):
        try:
            n = satang(it.get("amount"))
        except ValueError as e:
            probs.append(f"item {i}: {e}")
            n = 0
        if not str(it.get("description") or "").strip():
            probs.append(f"item {i}: no description")
        if not str(it.get("date") or "").strip():
            probs.append(f"item {i}: no date")
        elif p := date_problem(it.get("date")):
            probs.append(f"item {i}: {p}")
        if width(str(it.get("description") or "").strip()) > form["desc_pt"]:
            warn.append(f"item {i}: the description is long and may not fit its row: shorten it or check the PDF")
        if width(item_date(it.get("date"))) > form["date_pt"]:
            warn.append(f"item {i}: the date is long and may not fit its column: check the PDF")
        total += n
        rows.append({"date": item_date(it.get("date")), "description": str(it.get("description") or "").strip(),
                     "amount": money(n)})
    if spec.get("total") is not None:
        try:
            if satang(spec["total"]) != total:
                probs.append(f"total {spec['total']} ≠ the sum of the items {total / 100:,.2f}")
        except ValueError as e:
            probs.append(f"total: {e}")
    signer = spec.get("signer") or {}
    for k in ("name", "position"):
        if not str(signer.get(k) or "").strip():
            probs.append(f"signer {k} is missing (the person who paid)")
    if signer.get("date") and not iso(signer["date"]):
        probs.append(date_problem(signer["date"]) or
                     'signer date must be "YYYY-MM-DD" or null (left blank for the date of signing)')
    texts = [str(it.get(k) or "") for it in items for k in ("date", "description")]
    texts += [str(signer.get(k) or "") for k in ("name", "position")]
    if any(BAD_XML.search(x) for x in texts):
        probs.append("a text holds a control character (e.g. a pasted tab or line break): retype it")
    if total and width(WORDS_LABEL + baht_words(total / 100) + ")") > form["words_pt"]:
        warn.append("the amount in words is long and may run past the form's edge: check the PDF")
    if spec.get("numerals", "arabic") not in ("arabic", "thai"):
        probs.append('"numerals" must be "arabic" or "thai"')
    return {"form": spec.get("form"), "template": form["file"], "items": rows, "total": money(total),
            "total_baht": total / 100, "words": baht_words(total / 100) if total else "",
            "problems": probs, "warnings": warn}


# ---------------------------------------------------------------- the sheet XML

def set_cell(xml: str, ref: str, text: str, style: str | None = None) -> str:
    """Replace cell `ref` with an inline string, keeping its style unless `style` is given."""
    m = re.search(rf'<c r="{ref}"(?P<attrs>[^>]*?)(?:/>|>.*?</c>)', xml, re.S)
    if not m:
        raise ValueError(f"cell {ref} not found in the template")
    s = style or (re.search(r's="(\d+)"', m.group("attrs")) or [None, None])[1]
    cell = (f'<c r="{ref}"' + (f' s="{s}"' if s else "") + ' t="inlineStr"><is><t xml:space="preserve">'
            + escape(text) + "</t></is></c>")
    return xml[:m.start()] + cell + xml[m.end():]


def add_styles(styles: str, base: str) -> tuple[str, str, str]:
    """Append two copies of cell style `base` (right-aligned, centred); returns the new XML and their ids.
    Only the <cellXfs> block is parsed and rewritten (with ElementTree), so the rest of styles.xml is untouched."""
    m = re.search(r"<cellXfs\b[^>]*>.*?</cellXfs>", styles, re.S)
    ET.register_namespace("", MAIN)
    block = ET.fromstring(m.group(0).replace("<cellXfs", f'<cellXfs xmlns="{MAIN}"', 1)
                          if "xmlns=" not in m.group(0)[:60] else m.group(0))
    xfs = block.findall(f"{{{MAIN}}}xf")
    n = len(xfs)
    for h in ("right", "center"):
        x = deepcopy(xfs[int(base)])
        for a in x.findall(f"{{{MAIN}}}alignment"):
            x.remove(a)
        x.set("applyAlignment", "1")
        x.insert(0, ET.Element(f"{{{MAIN}}}alignment", {"horizontal": h}))   # schema order: alignment first
        block.append(x)
    block.set("count", str(n + 2))
    out = ET.tostring(block, encoding="unicode").replace(f' xmlns="{MAIN}"', "", 1)
    return styles[:m.start()] + out + styles[m.end():], str(n), str(n + 1)


def centred(old: str, new: str) -> str:
    """`new` centred on the template line's dotted part (e.g. the name under ลงชื่อ), with spaces in front."""
    lead = old[:len(old) - len(old.lstrip(" "))]
    pad = max(0, round((width(old.strip()) - width(new)) / 2 / PT_SPACE))
    return lead + " " * pad + new


def fit_one_page(xml: str) -> str:
    """Print the sheet on one page: 34-15's columns (83 characters) are wider than A4 portrait at its margins,
    and LibreOffice spills column D and the end of the words line onto a second page (the untouched template
    does the same). Sets fitToPage in sheetPr and fitToWidth/Height="1" on pageSetup, in the filled copy only."""
    if re.search(r"<pageSetUpPr\b", xml):
        xml = re.sub(r'<pageSetUpPr\b([^>]*?)\s*fitToPage="[^"]*"', r"<pageSetUpPr\1", xml)
        xml = re.sub(r"<pageSetUpPr\b", '<pageSetUpPr fitToPage="1"', xml, count=1)
    elif re.search(r"<sheetPr\b[^>]*/>", xml):
        xml = re.sub(r"<sheetPr\b([^>]*)/>", r'<sheetPr\1><pageSetUpPr fitToPage="1"/></sheetPr>', xml, count=1)
    elif "<sheetPr" in xml:
        # Schema order inside sheetPr: tabColor, outlinePr, pageSetUpPr.
        xml = xml.replace("</sheetPr>", '<pageSetUpPr fitToPage="1"/></sheetPr>', 1)
    else:
        xml = re.sub(r"(<worksheet\b[^>]*>)", r'\1<sheetPr><pageSetUpPr fitToPage="1"/></sheetPr>', xml, count=1)
    m = re.search(r"<pageSetup\b[^>]*?/?>", xml)
    if not m:
        raise SystemExit("template has no <pageSetup>: cannot set one-page printing")
    tag = re.sub(r'\s(fitToWidth|fitToHeight)="[^"]*"', "", m.group(0))
    tag = tag.replace("<pageSetup", '<pageSetup fitToWidth="1" fitToHeight="1"', 1)
    return xml[:m.start()] + tag + xml[m.end():]


def keep_prefix(old: str, new: str, cut: str) -> str:
    """The template line's leading spaces (and label up to `cut`) followed by `new`."""
    lead = old[:len(old) - len(old.lstrip(" "))]
    return lead + (cut if cut else "") + new


def fill(spec: dict, out: Path) -> dict:
    res = check(spec)
    if res["problems"]:
        raise SystemExit(json.dumps({"ok": False, **res}, ensure_ascii=False, indent=1))
    form = FORMS[spec["form"]]
    thai = spec.get("numerals", "arabic") == "thai"
    t = (lambda s: s.translate(THAI_DIGITS)) if thai else (lambda s: s)
    src = TEMPLATES / form["file"]
    zin = zipfile.ZipFile(src)
    xml, styles = zin.read(SHEET).decode("utf-8"), zin.read("xl/styles.xml").decode("utf-8")
    shared = re.findall(r"<si>.*?</si>", zin.read("xl/sharedStrings.xml").decode("utf-8"), re.S)

    def template_text(ref):
        """A label cell's text (shared or inline string); a template without it is refused, not half-filled."""
        m = re.search(rf'<c r="{ref}"[^>]*t="s"[^>]*><v>(\d+)</v>', xml)
        if m:
            raw = "".join(re.findall(r"<t[^>]*>(.*?)</t>", shared[int(m.group(1))], re.S))
        else:
            m = re.search(rf'<c r="{ref}"[^>]*t="inlineStr"[^>]*>(.*?)</c>', xml, re.S)
            raw = "".join(re.findall(r"<t[^>]*>(.*?)</t>", m.group(1), re.S)) if m else ""
        if not raw.strip():
            raise SystemExit(f"template {form['file']}: no label text in {ref}; the form's layout changed, "
                             "check FORMS in pay_cert.py")
        return unescape(raw)

    # Every item cell takes the style of the first description cell (TH SarabunPSK 16 pt): in the templates
    # rows 8-9 are 16 pt and the rest 18 pt, which would print later items larger and clip them.
    item_style = re.search(rf'<c r="B{form["rows"][0]}" s="(\d+)"', xml).group(1)
    total_style = re.search(rf'<c r="C{form["total"]}" s="(\d+)"', xml).group(1)
    styles, right, center = add_styles(styles, item_style)
    styles, tright, tcenter = add_styles(styles, total_style)
    for r, it in zip(form["rows"], res["items"]):
        xml = set_cell(xml, f"A{r}", t(it["date"]), center)
        xml = set_cell(xml, f"B{r}", t(it["description"]), item_style)
        xml = set_cell(xml, f"C{r}", t(it["amount"][0]), right)
        xml = set_cell(xml, f"D{r}", t(it["amount"][1]), center)
    xml = set_cell(xml, f"C{form['total']}", t(res["total"][0]), tright)
    xml = set_cell(xml, f"D{form['total']}", t(res["total"][1]), tcenter)
    words_line = template_text(form["words"])
    if "(ตัวอักษร)" not in words_line:
        raise SystemExit(f"template {form['file']}: {form['words']} is not the amount-in-words line")
    xml = set_cell(xml, form["words"], words_line.split("(ตัวอักษร)")[0] + "(ตัวอักษร)  (" + res["words"] + ")")
    signer = spec["signer"]
    name_line = template_text(form["name"])
    xml = set_cell(xml, form["name"], centred(name_line, t(f"({signer['name'].strip()})")))
    pos_line = template_text(form["position"])
    xml = set_cell(xml, form["position"], keep_prefix(pos_line, " " + t(signer["position"].strip()), "ตำแหน่ง"))
    d = sign_date(signer.get("date"))
    if d:
        xml = set_cell(xml, form["date"], centred(template_text(form["date"]), t(d)))

    xml = fit_one_page(xml)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_name(out.name + ".part")
    with zipfile.ZipFile(tmp, "w") as zout:
        for i in zin.infolist():
            data = zin.read(i.filename)
            if i.filename == SHEET:
                data = xml.encode("utf-8")
            elif i.filename == "xl/styles.xml":
                data = styles.encode("utf-8")
            zout.writestr(i, data, compress_type=i.compress_type)
    tmp.replace(out)
    return {"ok": True, "xlsx": str(out), **{k: res[k] for k in ("form", "total_baht", "words", "warnings")}}


# ---------------------------------------------------------------- PDF and PNG

def soffice() -> str:
    for c in ("soffice", "libreoffice"):
        if p := shutil.which(c):
            return p
    mac = "/Applications/LibreOffice.app/Contents/MacOS/soffice"
    if os.path.exists(mac):
        return mac
    raise SystemExit("LibreOffice (soffice) not found: install it, or open the .xlsx and print it to PDF")


def to_pdf(xlsx: Path) -> Path:
    # A throwaway profile: works next to a running LibreOffice and with a read-only home folder.
    with tempfile.TemporaryDirectory() as prof:
        subprocess.run([soffice(), f"-env:UserInstallation={Path(prof).as_uri()}", "--headless",
                        "--convert-to", "pdf", "--outdir", str(xlsx.parent), str(xlsx)],
                       check=True, capture_output=True, timeout=180)
    pdf = xlsx.with_suffix(".pdf")
    if not pdf.is_file():
        raise SystemExit("LibreOffice did not write the PDF")
    return pdf


def to_png(pdf: Path) -> Path:
    stem = pdf.with_name(pdf.stem + "-page1")
    subprocess.run(["pdftoppm", "-png", "-r", "100", "-f", "1", "-l", "1", "-singlefile", str(pdf), str(stem)],
                   check=True, capture_output=True, timeout=60)
    return stem.with_suffix(".png")


def pdf_pages(pdf: Path):
    try:
        info = subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True, timeout=30).stdout
        return int(re.search(r"Pages:\s+(\d+)", info).group(1))
    except Exception:
        return None


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    a = sys.argv[1:]
    if not a or a[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    cmd = a[0]
    if cmd == "where":
        print(json.dumps({k: str(TEMPLATES / v["file"]) for k, v in FORMS.items()}, ensure_ascii=False, indent=1))
        return 0
    if cmd == "words" and len(a) == 2:
        print(baht_words(satang(a[1]) / 100))
        return 0
    if cmd in ("check", "fill") and len(a) >= 2:
        spec = json.loads(Path(a[1]).read_text(encoding="utf-8"))
        if cmd == "check":
            res = check(spec)
            print(json.dumps({"ok": not res["problems"], **res}, ensure_ascii=False, indent=1))
            return 0 if not res["problems"] else 1
        if len(a) < 3 or not a[2].endswith(".xlsx"):
            print("fill needs OUT.xlsx", file=sys.stderr)
            return 2
        res = fill(spec, Path(a[2]))
        if "--pdf" in a or "--png" in a:
            pdf = to_pdf(Path(a[2]))
            res["pdf"], res["pages"] = str(pdf), pdf_pages(pdf)
            if res["pages"] != 1:
                print(json.dumps({**res, "ok": False, "error": f"the PDF has {res['pages']} pages, the form is "
                                  "one: do not use it; check the descriptions and the template"},
                                 ensure_ascii=False, indent=1))
                return 1
            if "--png" in a:
                res["png"] = str(to_png(pdf))
        print(json.dumps(res, ensure_ascii=False, indent=1))
        return 0
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
