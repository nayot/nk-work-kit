"""Offline tests for esign_download.py: document matching, the read-only request guard, the state check and
file naming. No network, no browser.

    python3 scripts/esign_download_test.py
"""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import esign_download as e  # noqa: E402

B = e.BASE
fails = 0


def check(cond, what):
    global fails
    if not cond:
        fails += 1
        print("FAIL", what)


rows = [
    {"name": "ที่ อว 8116-1234 ขออนุมัติเบิกค่าอาหาร", "state": "signed"},
    {"name": "ที่ อว 8116-1234 ขออนุมัติเบิกค่าอาหาร (แก้ไข)", "state": "waiting_sign"},
    {"name": "Example  report  2569", "state": "cancelled"},
    {"name": "Another report 2569", "state": "signed"},
]

# Matching: the exact name wins over names that contain it; "/" is stored as "-"; spaces collapse.
check(e.pick(rows, "ที่ อว 8116/1234 ขออนุมัติเบิกค่าอาหาร") == [rows[0]], "exact name, slash → hyphen")
check(e.pick(rows, "(แก้ไข)") == [rows[1]], "a part matching one document")
check(len(e.pick(rows, "report 2569")) == 2, "a part matching two documents is ambiguous")
check(e.pick(rows, "Example report 2569") == [rows[2]], "spaces collapse")
check(e.pick(rows, "nothing like it") == [], "no match")
check(e.pick(rows, "   ") == [], "an empty search matches nothing")
again = [{"name": "Memo 1-2569", "state": "cancelled"}, {"name": "Memo 1-2569", "state": "signed"}]
check(e.pick(again, "Memo 1-2569") == [again[1]], "cancelled and uploaded again: the live one")
check(e.pick(again[:1], "Memo 1-2569") == again[:1], "only a cancelled one: kept (then refused)")
twice = [{"name": "Memo 1-2569", "state": "signed"}, {"name": "Memo 1-2569", "state": "waiting_sign"}]
check(len(e.pick(twice, "Memo 1-2569")) == 2, "two live documents with one name stay ambiguous")

# What is typed into the server search; how many rows it found.
check(e.search_terms("Example  report  2569") == ["Example report 2569", "Example"], "then its longest word")
check(e.search_terms("memo") == ["memo"], "one word: no second try")
check(e.total_found("แสดง 1 ถึง 10 จาก 15 แถว (กรองข้อมูล จาก 3,000 แถว)") == 15, "Thai info line")
check(e.total_found("Showing 1 to 2 of 2 entries (filtered from 3,012 total entries)") == 2, "English info line")
check(e.total_found("แสดง 0 ถึง 0 จาก 0 แถว") == 0, "nothing found")
check(e.total_found("") is None, "no info line")
check(e.total_found("แสดงข้อมูล 1 ถึง 5 ของ 5 รายการ") == 5, "e-Signature's own wording (Dec 2026)")

# The guard: GET pages are fine, except the ones that change a document; only list data loads may POST.
for m, path, want in [
    ("GET", "/manageDocument", False), ("POST", "/manageDocument", False), ("POST", "/signDocument", True),
    ("GET", "/viewDocument/abc", False), ("GET", "/pdfInline/abc", False),
    ("GET", "/cancelDocument/12", True), ("GET", "/editDocument/12", True), ("GET", "/signDocument/12", True),
    ("POST", "/signMultiple", True), ("GET", "/secretDocument/1", True), ("GET", "/changeStatus/1", True),
    ("GET", "/changeCheckStatus/1", True), ("GET", "/deleteDocument/1", True), ("POST", "/insertAssign", True),
    ("POST", "/online/heartbeat", True), ("POST", "/viewDocument/abc", True), ("GET", "/staffLogout", True),
]:
    check(e.blocked(m, B + path) is want, f"guard {m} {path} → {want}")
check(e.blocked("POST", "https://sso.buu.ac.th/login") is False, "the SSO sign-in form is another host")
check(e.blocked("GET", B + "/manageDocument?action=cancel&id=1") is True, "a verb in the query string")
check(e.blocked("GET", "https://www.e-sign.buu.ac.th/cancelDocument/1") is True, "a subdomain")
check(e.blocked("GET", "https://e-sign.buu.ac.th./cancelDocument/1") is True, "a trailing dot")

# State: cancelled is always refused; not-signed only without --unsigned-ok.
for state, ok, refused in [("signed", False, False), ("waiting_sign", False, True), ("waiting_sign", True, False),
                           ("waiting_assign", False, True), ("cancelled", True, True), ("", False, True)]:
    try:
        e.check_row({"state": state, "signers": "x"}, ok)
        got = False
    except e.Refused:
        got = True
    check(got is refused, f"state {state!r} unsigned_ok={ok} refused={refused}")

# File names: no path characters, an unsigned copy says so, other content is never overwritten.
check(e.file_name("ที่ อว 8116/1234 เรื่อง", True) == "ที่ อว 8116-1234 เรื่อง.pdf", "signed file name")
check(e.file_name("a:b*c", False) == "ab-c (unsigned).pdf", "forbidden characters dropped, unsigned marked")
check(e.file_name("..", True) == "document.pdf", "never an empty or dot name")
check(not e.file_name("x" * 149 + " y", True)[:-4].endswith(" "), "no trailing space after the cut")
check(e.file_name("NUL", True) == "_NUL.pdf", "Windows device name")
with tempfile.TemporaryDirectory() as d:
    d = Path(d)
    check(e.free_path(d, "x.pdf", b"A") == d / "x.pdf", "free name")
    (d / "x.pdf").write_bytes(b"A")
    check(e.free_path(d, "x.pdf", b"A") == d / "x.pdf", "same content: same file")
    check(e.free_path(d, "x.pdf", b"B") == d / "x (2).pdf", "other content: (2)")
    (d / "x (2).pdf").write_bytes(b"C")
    check(e.free_path(d, "x.pdf", b"B") == d / "x (3).pdf", "then (3)")

print("PASS" if not fails else f"{fails} FAILED")
sys.exit(1 if fails else 0)
