#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = [
#   "playwright==1.60.0",
#   "pypdf>=5.0",
# ]
# ///
"""
esign_download.py — download a signed PDF from BUU e-Signature (e-sign.buu.ac.th).

    uv run esign_download.py "<ชื่อเอกสาร>"               save the signed PDF
    uv run esign_download.py "<part of the name>" --out DIR
    uv run esign_download.py "<ชื่อเอกสาร>" --unsigned-ok  also save a document still waiting for signers
    uv run esign_download.py "<ชื่อเอกสาร>" --json        machine-readable, for Claude

READ-ONLY. It signs in, looks the document up in จัดการเอกสาร → อัปโหลดเอกสาร
(the documents this account uploaded), and saves the PDF the document's view
page shows. It never signs, rejects, cancels, edits or deletes anything: every
request to such a page, and every non-GET request other than the list's own
data load, is aborted in the browser.

Which document: the exact name (spaces collapsed), or a part of the name that
matches exactly one document. Zero or several matches are refused with the
names found, so the caller can ask which one. A cancelled (ยกเลิก) document is
refused; one that is not fully signed is refused unless --unsigned-ok is given
(then the file is named "… (unsigned).pdf").

Saved to --out (default ~/Downloads if it exists, else the current folder) as
"<ชื่อเอกสาร>.pdf"; an existing file with other content is never overwritten
(" (2)" is added). The result gives the page count and the number of digital
signature fields (/Sig) in the PDF: e-Signature's signed copy has one per
signer and the footer "ตรวจสอบได้ที่ (https://e-sign.buu.ac.th/verify)".

CREDENTIALS — the same as check_pending.py: ESIGN_USERNAME / ESIGN_PASSWORD,
falling back to EDOC_USERNAME / EDOC_PASSWORD, from ~/.config/nk-work-kit/.env
(see scripts/.env.example) or the environment.

HARD-WON DETAILS — do not "simplify" these away:
  * The อัปโหลดเอกสาร list holds thousands of rows (≈3,000 seen Dec 2026) and
    shows one page at a time, so a document is found by typing into the
    DataTables search box, which POSTs /manageDocument; wait for that response,
    not for the table (the old rows are still there while it loads).
  * Each row's state is `.doc-filter-marker[data-doc-filter]`: signed |
    waiting_sign | waiting_assign | cancelled. The signers column says
    "(ลงนามแล้ว)" per signer.
  * The cancel link (ยกเลิก) in every row is a plain GET, so opening the wrong
    link cancels a document: the guard aborts any path in DENY even by GET.
  * `a.title-document` opens /viewDocument/<token>, which embeds
    /pdfInline/<token>; that URL, fetched with the signed-in context's request
    API, returns application/pdf (the signed copy once everyone has signed).
  * e-Signature shows an SSO "Authorize" button on first login only; it is
    clicked through .evaluate() because an overlay intercepts a normal click
    (as in check_pending.py).
"""
import argparse
import asyncio
import hashlib
import json
import os
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

BASE = "https://e-sign.buu.ac.th"
HOST = "e-sign.buu.ac.th"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
# ชื่อเอกสาร cannot hold these (thai-memo skill); a "/" in a document number is stored as "-".
FORBIDDEN = ',"\';=?&#\\%:+'
# The only non-GET request allowed on e-sign: the อัปโหลดเอกสาร list's own DataTables data load (read-only).
ALLOWED_POSTS = {"/manageDocument"}
# Blocked as expected on every run, so not logged: the keep-alive ping and the landing page's รอลงนาม list load.
QUIET = {"/online/heartbeat", "/signDocument"}
# Pages never opened, even by GET (the cancel link is a plain GET link in each row); matched on path and query.
DENY = re.compile(r"cancel|delete|destroy|remove|reject|signMultiple|secretDocument|changeStatus|"
                  r"changeCheckStatus|updateAssign|AssignGroup|editDocument|insert|logout|signDocument/", re.I)
STATES = {"signed": "ลงนามครบแล้ว", "waiting_sign": "รอลงนาม", "waiting_assign": "ยังไม่มีผู้ลงนาม",
          "cancelled": "ยกเลิก"}

EXIT_OK, EXIT_FAIL, EXIT_CONFIG = 0, 1, 3


class Refused(Exception):
    """A clear answer that is not a download (no match, several, cancelled, not signed)."""
    def __init__(self, msg, **extra):
        super().__init__(msg)
        self.extra = extra


# ---------------------------------------------------------------- config (copy of check_pending.py's lookup)

def config_files() -> list[Path]:
    bases = []
    if xdg := os.environ.get("XDG_CONFIG_HOME"):
        bases.append(Path(xdg))
    if appdata := os.environ.get("APPDATA"):       # Windows
        bases.append(Path(appdata))
    bases.append(Path.home() / ".config")          # Linux and macOS
    return [b / "nk-work-kit" / ".env" for b in bases] + [
        Path(__file__).resolve().parent / ".env"]


def load_env() -> None:
    """Read KEY=VALUE from the first config file found. Real env vars win."""
    for env_file in config_files():
        if not env_file.is_file():
            continue
        for line in env_file.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))
        return


# ---------------------------------------------------------------- pure helpers (tested offline)

def clean_name(name: str) -> str:
    """The name as e-Signature stores it: "/" → "-", forbidden characters dropped, spaces collapsed."""
    n = (name or "").replace("/", "-")
    n = "".join(ch for ch in n if ch not in FORBIDDEN)
    return re.sub(r"\s+", " ", n).strip()


def pick(rows: list[dict], want: str) -> list[dict]:
    """The rows with exactly that name, else every row whose name contains `want`. Among exact matches a
    cancelled row gives way to a live one (a document cancelled and uploaded again under its name); a part of a
    name never skips a cancelled document, since that one may be the document meant."""
    w = clean_name(want)
    exact = [r for r in rows if clean_name(r["name"]) == w]
    live = [r for r in exact if r.get("state") != "cancelled"]
    if live:
        return live
    return exact or [r for r in rows if w and w in clean_name(r["name"])]


def search_terms(want: str) -> list[str]:
    """What to type into the list's server-side search: the cleaned name, then (if that finds nothing, e.g. a
    stored name with double spaces) its longest word."""
    w = clean_name(want)
    longest = max(w.split(), key=len, default="")
    return [w] + ([longest] if longest and longest != w else [])


def total_found(info: str) -> int | None:
    """Rows the search found, from DataTables' info line ("แสดง 1 ถึง 10 จาก 15 แถว (กรองข้อมูล จาก 3,000 แถว)",
    "Showing 1 to 10 of 15 entries (filtered …)"): its third number; None if it cannot be read."""
    nums = [int(n.replace(",", "")) for n in re.findall(r"\d[\d,]*", info or "")]
    return nums[2] if len(nums) >= 3 else (0 if len(nums) == 1 and nums[0] == 0 else None)


def blocked(method: str, url: str) -> bool:
    """True for a request the read-only guard must abort."""
    u = urlparse(url)
    host = (u.hostname or "").rstrip(".")
    if host != HOST and not host.endswith("." + HOST):
        return False
    return bool(DENY.search(u.path + "?" + u.query)) or (method != "GET" and u.path not in ALLOWED_POSTS)


def check_row(row: dict, unsigned_ok: bool) -> None:
    state = row.get("state", "")
    if state == "cancelled":
        raise Refused("that document was cancelled (ยกเลิก) in e-Signature", state=state, signers=row.get("signers"))
    if state != "signed" and not unsigned_ok:
        raise Refused(f"not fully signed yet ({STATES.get(state, state or 'unknown state')}); "
                      "add --unsigned-ok only if the current, unsigned copy is wanted",
                      state=state, signers=row.get("signers"))


def file_name(name: str, signed: bool) -> str:
    base = re.sub(r'[\\/:*?"<>|\x00-\x1f]', "-", clean_name(name))[:150].strip(" .") or "document"
    if base.split(".")[0].upper() in {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1, 10)),
                                      *(f"LPT{i}" for i in range(1, 10))}:
        base = "_" + base                          # Windows device names
    return f"{base}{'' if signed else ' (unsigned)'}.pdf"


def free_path(folder: Path, fname: str, body: bytes) -> Path:
    """`fname` in `folder`, or "… (2).pdf" etc. when a file with other content is already there."""
    p, stem, n = folder / fname, fname[:-4], 2
    while p.exists() and p.read_bytes() != body:
        p, n = folder / f"{stem} ({n}).pdf", n + 1
    return p


def default_out() -> Path:
    d = Path.home() / "Downloads"
    return d if d.is_dir() else Path.cwd()


# ---------------------------------------------------------------- browser

async def sign_in(p, username, password):
    from playwright.async_api import TimeoutError as PwTimeout
    browser = await p.chromium.launch(headless=True)
    ctx = await browser.new_context(viewport={"width": 1600, "height": 1000}, user_agent=UA,
                                    service_workers="block")   # a service worker's requests would skip the guard

    async def guard(route):
        if blocked(route.request.method, route.request.url):
            if urlparse(route.request.url).path not in QUIET:
                print(f"esign_download: blocked {route.request.method} {urlparse(route.request.url).path}",
                      file=sys.stderr)
            return await route.abort()
        await route.continue_()
    await ctx.route("**/*", guard)
    page = await ctx.new_page()
    page.on("dialog", lambda d: asyncio.ensure_future(d.dismiss()))
    await page.goto(BASE, wait_until="domcontentloaded")
    await page.locator('[name="username"]').fill(username)
    await page.locator('[name="password"]').fill(password)
    await page.locator("button[type='submit']").click()
    await page.wait_for_load_state("networkidle")
    auth = page.locator("xpath=//button[contains(text(),'Authorize')] | //a[contains(text(),'Authorize')]")
    try:
        await auth.first.wait_for(state="visible", timeout=3000)
        await auth.first.evaluate("el => el.click()")
        await page.wait_for_load_state("networkidle")
    except PwTimeout:
        pass
    try:
        await page.wait_for_selector('a[href*="/manageDocument"]', state="attached", timeout=30000)
    except PwTimeout:
        await browser.close()
        raise RuntimeError("sign-in did not reach the e-Signature page — check ESIGN_USERNAME / "
                           f"ESIGN_PASSWORD (landed on {page.url})")
    await page.wait_for_load_state("networkidle")
    return browser, page


ROWS_JS = """() => [...document.querySelectorAll('#manageDocument tbody tr')].map(tr => {
    const t = tr.querySelector('a.title-document'); if (!t) return null;
    const m = tr.querySelector('.doc-filter-marker'); const td = tr.querySelectorAll('td');
    return {name: t.innerText.trim(), view: t.href, state: m ? m.dataset.docFilter : '',
            signers: (td[2]?.innerText || '').trim()};
}).filter(Boolean)"""


INFO_JS = "() => document.querySelector('#manageDocument_info')?.innerText || ''"


def list_load(r) -> bool:
    return urlparse(r.url).path == "/manageDocument" and r.request.method == "POST"


async def redrawn(page, before: str) -> None:
    """Wait for the table to show the new data (the old rows stay while it loads)."""
    from playwright.async_api import TimeoutError as PwTimeout
    try:
        await page.wait_for_function(f"() => ({INFO_JS})() !== {json.dumps(before)}", timeout=10000)
    except PwTimeout:
        pass                                       # same info text: the same rows are the answer
    await page.wait_for_timeout(500)


async def find_rows(page, search: str):
    """The rows the list's search finds for `search`, as many per page as the list allows, and its info line."""
    await page.goto(f"{BASE}/manageDocument", wait_until="networkidle")
    # Show the most rows per page the list offers, so a search with several results is read whole.
    biggest = await page.evaluate("""() => { const s = document.querySelector('select[name="manageDocument_length"]');
        if (!s) return null; const o = [...s.options].map(o => o.value).filter(v => +v > 0 || v === '-1');
        return o.sort((a, b) => (b === '-1') - (a === '-1') || +b - +a)[0] || null; }""")
    if biggest:
        try:
            async with page.expect_response(list_load, timeout=30000):
                await page.select_option('select[name="manageDocument_length"]', biggest)
        except Exception:
            pass
    before = await page.evaluate(INFO_JS)
    box = page.locator('input[type="search"][aria-controls="manageDocument"]')
    async with page.expect_response(list_load, timeout=30000):
        await box.fill(search)
    await redrawn(page, before)
    return await page.evaluate(ROWS_JS), await page.evaluate(INFO_JS)


async def download(want: str, unsigned_ok: bool, out_dir: Path, username: str, password: str) -> dict:
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        browser, page = await sign_in(p, username, password)
        try:
            for term in search_terms(want):
                rows, info = await find_rows(page, term)
                if rows:
                    break
            found = total_found(info)
            if found is not None and found > len(rows):
                raise Refused(f"the search found {found} documents and only {len(rows)} can be read at once: "
                              "give more of the name", list_info=info)
            m = pick(rows, want)
            if len(m) != 1:
                raise Refused("no document matched" if not m else
                              f"{len(m)} documents matched: give the exact name",
                              matches=[{k: r[k] for k in ("name", "state")} for r in m[:15]], list_info=info)
            row = m[0]
            check_row(row, unsigned_ok)
            if not row["view"].startswith(f"{BASE}/viewDocument/"):
                raise RuntimeError("could not find the document's view link")
            await page.goto(row["view"], wait_until="networkidle", timeout=60000)
            src = await page.evaluate("() => document.querySelector('embed, iframe')?.src || "
                                      "document.querySelector('object')?.data || ''")
            if not src.startswith(f"{BASE}/pdfInline/"):
                raise RuntimeError("the view page did not show the PDF (pdfInline)")
            r = await page.context.request.get(src, timeout=120000, max_redirects=0)   # not under the route guard
            body = await r.body()
            if r.status != 200 or not body.startswith(b"%PDF"):
                raise RuntimeError(f"download failed (HTTP {r.status}, {r.headers.get('content-type')})")
        finally:
            await browser.close()
    signed = row["state"] == "signed"
    out_dir.mkdir(parents=True, exist_ok=True)
    dest = free_path(out_dir, file_name(row["name"], signed), body)
    tmp = dest.with_name(dest.name + ".part")
    tmp.write_bytes(body)
    tmp.replace(dest)
    pages, sigs, pdf_error = None, None, None
    try:
        from pypdf import PdfReader
        rd = PdfReader(str(dest))
        pages = len(rd.pages)
        sigs = sum(1 for v in (rd.get_fields() or {}).values() if v.get("/FT") == "/Sig")
    except Exception as e:
        pdf_error = f"{type(e).__name__}: {e}"
    res = {"ok": True, "name": row["name"], "state": row["state"], "signers": row["signers"], "pdf": str(dest),
           "pages": pages, "signature_fields": sigs, "bytes": len(body),
           "sha256": hashlib.sha256(body).hexdigest()}
    if pdf_error:
        res["pdf_check_error"] = pdf_error         # saved, but pages and signature fields could not be read
    elif signed and not sigs:
        res["warning"] = "e-Signature lists it as signed, but the PDF has no digital signature field: check it"
    return res


def main() -> int:
    for stream in (sys.stdout, sys.stderr):     # Thai text on piped stdout (Windows code pages)
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    ap = argparse.ArgumentParser(description="Download a signed PDF from BUU e-Signature. Read-only.")
    ap.add_argument("name", help="ชื่อเอกสาร, or a part of it that matches exactly one document")
    ap.add_argument("--out", type=Path, help="folder to save into (default ~/Downloads, else the current folder)")
    ap.add_argument("--unsigned-ok", action="store_true", help="also save a document that is not fully signed")
    ap.add_argument("--json", action="store_true", help="print JSON instead of a report")
    ap.add_argument("--timeout", type=int, default=300, help="seconds allowed (default 300)")
    a = ap.parse_args()

    def report(res: dict, code: int) -> int:
        if a.json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        elif res.get("ok"):
            print(f"saved: {res['pdf']}\n  {res['name']}\n  state {res['state']}, {res['pages']} pages, "
                  f"{res['signature_fields']} signature field(s)\n  signers: {res['signers']}")
            if res.get("warning"):
                print(f"  ! {res['warning']}")
        else:
            print(f"not downloaded: {res['error']}")
            if res.get("signers"):
                print(f"  signers: {res['signers']}")
            for m in res.get("matches", []):
                print(f"  - {m['name']}  ({m['state']})")
        return code

    if not clean_name(a.name):
        return report({"ok": False, "error": "give the document name (ชื่อเอกสาร)"}, EXIT_CONFIG)
    load_env()
    user = os.environ.get("ESIGN_USERNAME") or os.environ.get("EDOC_USERNAME", "")
    pw = os.environ.get("ESIGN_PASSWORD") or os.environ.get("EDOC_PASSWORD", "")
    if not user or not pw:
        return report({"ok": False, "error": "ESIGN_USERNAME / ESIGN_PASSWORD (or the EDOC_ pair) not set"},
                      EXIT_CONFIG)
    try:
        from playwright.async_api import async_playwright  # noqa: F401
    except ImportError:
        return report({"ok": False, "error": "playwright is not installed: run this script with `uv run`"},
                      EXIT_CONFIG)
    try:
        res = asyncio.run(asyncio.wait_for(download(a.name, a.unsigned_ok, a.out or default_out(), user, pw),
                                           a.timeout))
    except Refused as e:
        return report({"ok": False, "error": str(e), **e.extra}, EXIT_FAIL)
    except asyncio.TimeoutError:
        return report({"ok": False, "error": f"timed out after {a.timeout}s"}, EXIT_FAIL)
    except Exception as e:
        return report({"ok": False, "error": f"{type(e).__name__}: {e}"}, EXIT_FAIL)
    return report(res, EXIT_OK)


if __name__ == "__main__":
    sys.exit(main())
