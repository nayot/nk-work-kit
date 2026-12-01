---
name: thai-memo
description: Activate this skill when the user asks to write, draft, or create a Thai official document — บันทึกข้อความ, บันทึกข้อความภายใน, หนังสือภายนอก, หนังสือราชการ, Thai government memo, Thai official letter, or any Thai administrative document, including the memos for an overseas trip (ขออนุมัติเดินทางไปต่างประเทศ, รายงานตัวกลับจากต่างประเทศ) and for permission to attend a seminar, training or meeting in Thailand (ขออนุญาตไปปฏิบัติงาน). Also activate when the user says "ร่างบันทึกข้อความ", "เขียนหนังสือ", "ขอแก้ไขเกรด" (grade correction memo), or similar Thai bureaucratic writing tasks. Also covers sending a finished PDF to BUU e-Signature (e-sign.buu.ac.th) for signing, and downloading the signed PDF afterwards ("ดาวน์โหลดเอกสารที่ลงนามแล้ว", "download the signed document from e-sign").
version: 1.7.1
---

# Thai Official Document Skill

This skill guides you through drafting Thai official documents using BUU OTT
templates and a Python build pipeline, and — for documents that need signing —
getting them into BUU e-Signature.

## Document Types

| Type | Thai name | Command |
|---|---|---|
| `nai` | บันทึกข้อความภายใน | `/draft-memo nai` |
| `nok` | หนังสือภายนอก | `/draft-memo nok` |

## When to invoke

Invoke `/draft-memo` (or follow the steps below directly) when the user asks to produce one of these document types.

## End-to-end workflow

The full path for a document that will be signed:

**draft → approve → number → build → PDF → e-sign upload → assign signer**

1. **Identify type** from the user's request.
2. **Collect fields** — see the table in `/draft-memo` skill. Ask only for missing required fields; infer defaults where obvious (e.g. today's date in Thai Buddhist Era).
3. **Show the draft in chat and get approval** before building anything. Ask for the เลขที่หนังสือ at the same time: the user may already have one, or may want you to request one (step 4).
4. **Request the document number** with the `doc-number` skill, using the approved เรื่อง and เรียน. Requesting consumes a real sequence number — never do it without the user's agreement in that turn.
5. **Write JSON data file** to `/tmp/memo_data_<timestamp>.json`.
6. **Find build script**: locate `build_memo.py` in the `scripts/` directory alongside this plugin.
7. **Run**: `python3 <plugin>/scripts/build_memo.py /tmp/memo_data_<timestamp>.json`
8. **Convert to PDF**: `libreoffice --headless --convert-to pdf <output.odt> --outdir <dir>` — on macOS the binary is `/Applications/LibreOffice.app/Contents/MacOS/soffice`; plain `soffice` is not on PATH.
9. **Look at the rendered PDF** before reporting it as finished (render a page to PNG and inspect it). Check the ที่ line, the sender block, คำลงท้าย, the signature block and (for `nok`) the contact box at the bottom left.
10. **Upload to e-Signature** if the user asks — see below.

## Template locations

Templates are bundled at `<plugin-root>/templates/`:
- `แบบหนังสือภายใน.ott` — for `nai`
- `แบบหนังสือภายนอก.ott` — for `nok`

The build script resolves templates relative to its own location automatically.

## Numerals: Arabic by default, Thai only for สำนักพระราชวัง

From **1 November 2569** BUU writes all official letters and memos — to units
inside and outside the university — with **Arabic numerals (0–9)**: dates,
document numbers (`ที่ อว 8116/1411`), phone numbers, course codes, amounts,
list numbers. **Thai numerals (๐–๙) are used only for documents addressed to
สำนักพระราชวัง** (the Royal Household Bureau). Thai month names and the
Buddhist-era year stay. Source: BUU administrative committee meeting 10/2569
(06.10.2569, agenda 5.4.5), circular อว 8100/ว 13719 (22.10.2569).

- Default: write every number in the JSON with Arabic digits. `build_memo.py`
  (`"numerals": "arabic"`, the default) also turns any stray Thai digit in the
  document into an Arabic one and says so on stderr.
- **If the addressee (`to`) is, or the document goes to, สำนักพระราชวัง, stop and
  flag it to the user**: confirm, then set `"numerals": "thai"` and write all
  numbers in the JSON with Thai digits (the script then writes the default date
  and the attachment list in Thai digits too, and leaves the rest as given).
  The script warns when `to` names สำนักพระราชวัง but numerals are Arabic.
- `"numerals": "thai"` is also the choice when re-issuing, unchanged, a
  document first dated before 01.11.2569 — ask the user rather than assume.

## Thai date conversion

Gregorian → Buddhist Era: add 543 to the year.  
Use Arabic digits (Thai digits only for สำนักพระราชวัง, see above) and Thai month names.

- บันทึกข้อความ (`nai`): `8 ตุลาคม พ.ศ. 2569`
- หนังสือภายนอก (`nok`): `8 ตุลาคม 2569` — **no พ.ศ.** in the document date. `build_memo.py` removes it if present.

(Inside the body text, a date may still be written with พ.ศ.)

## Layout rules the build script already handles

Do not re-implement these by hand or post-process the ODT — `build_memo.py` emits them, matching the signed หนังสือภายนอก precedent:

- **`doc_number` renders inline** on the ที่ line: `ที่ อว 8116 / XXXX`, with the tab jumping to the sender block on the right. Pass only the part after `อว` — the script writes the `ที่ อว` prefix itself.
- **คำลงท้าย** (`ขอแสดงความนับถือ`) is emitted automatically for `nok`, centred on the `ลงชื่อ` tab stop after one blank line, with two blank lines before the signer's name, as in the faculty's แบบหนังสือภายนอก.dotx. Do **not** put it in `body[]` — it would appear twice. Pass `"closing": ""` to suppress it, or a different string to replace it.
- **Contact box** (`contact_box`, list of lines — ส่วนราชการเจ้าของเรื่อง, โทร, ไปรษณีย์อิเล็กทรอนิกส์, email) is always emitted for `nok` as a borderless text box at the left margin **right after the signature block** (one line + 8pt below the signer's last line, as in the template), its lines in the template's `หน่วยงานเจ้าของเรื่อง` style. When the page is full, the last body paragraph (จึงเรียนมาเพื่อ…), the closing, the signature and the box move to the next page together (Nayot's rule, 02.11.2026). Check the page count and tell the user when a letter runs to two pages. Always collect it; without it the box shows `from_org` only and the script warns.
- **Signature and role lines** get a leading tab so they land on the centre tab stop of the `ลงชื่อ` style.
- **Both types follow the faculty's .dotx templates** (แบบหนังสือภายนอก.dotx, แบบหนังสือภายใน-TH Sarabun.dotx): a long เรื่อง wraps under the subject, double spaces in the JSON are kept, and on a full page the last body paragraph (จึงเรียนมาเพื่อ…) moves to the next page with the signature block, never the signature alone. Check the page count in the rendered PDF.
- **`content.xml` is written with `pretty_print` off.** lxml's indentation between sibling spans is rendered by ODF as a visible space — that is what once produced `( ผู้ช่วยศาสตราจารย์ ... )` instead of `(ผู้ช่วยศาสตราจารย์ ...)`. Keep it off.

## Signer's name in brackets

The name sits tight inside the brackets — `(ผู้ช่วยศาสตราจารย์ ดร. ชื่อ  นามสกุล)` — with no space after `(` or before `)`. Check this on the rendered PDF, not only in the JSON.

## Tips

- For grade correction memos, `type = nai`, `to = หัวหน้าภาควิชา...`, body explains the error and includes a comparison table.
- For formal external letters, `type = nok`; include `from_org`, `from_address`, and optionally `references` (อ้างถึง) and `enclosures`. Several items print the label once, then a numbered list (1., 2., …), so don't number them yourself.
- Tables are optional; include only when the user provides structured data to compare.
- **Overseas trips** (ขออนุมัติเดินทางไปปฏิบัติงาน ณ ต่างประเทศ, รายงานตัวกลับ, the trip report): read `overseas-travel.md` in this skill's folder first. It records the Faculty of Engineering guide (fields, the required urgent-measures paragraph, attachments, two signature blocks); `examples/overseas_travel_nai.json` is a worked request memo.
- **Permission to work off-site in Thailand** (ขออนุญาตไปปฏิบัติงาน: seminar, training, meeting elsewhere): read `permission-to-work.md` first. It records the faculty form (the request paragraph, the two expense options — ask which one — the standard 10% clause, ความเห็นผู้บังคับบัญชาขั้นต้น); `examples/permission_to_work_nai.json` is a worked memo.
- `endorsers` adds signature blocks below the signer (e.g. ผู้บังคับบัญชาขั้นต้น / หัวหน้าภาควิชา) on a `nai` memo. An endorser's `"comment": "ความเห็นผู้บังคับบัญชาขั้นต้น"` prints that label flush left with dotted write-in lines to the margin above the signature.
- `attachments` become a numbered list (1. 2. 3.; ๑. ๒. ๓. with `"numerals": "thai"`) at the end of the body, before คำลงท้าย.

---

# BUU e-Signature (e-sign.buu.ac.th)

Use this when the user asks to upload a finished PDF for signing ("อัปโหลดขึ้น e-sign", "ส่งลงนาม", "upload to e-sign"), or to download a signed one (see **Download the signed copy** below).

Drive it with the **Chrome extension tools** (`mcp__claude-in-chrome__*`), not Playwright — the user's Chrome already holds the SSO session. Invoke the `claude-in-chrome` skill first.

## Sign-in

`https://e-sign.buu.ac.th` redirects to `sso.buu.ac.th`. **Never type the user's username or password.** Open the tab, ask the user to sign in themselves, and wait for them to say they are done.

## Upload

Path: **จัดการเอกสาร → อัปโหลดเอกสาร → เพิ่มเอกสาร** (`/addDocument`).

| Field | What to do |
|---|---|
| ชื่อเอกสาร | document number + เรื่อง |
| อัปโหลดเอกสาร | the PDF |
| สถานะเอกสาร (ด่วน) | **ask the user** — it changes the signing queue |
| ข้อความท้ายเอกสาร | leave the default tick on (adds the e-sign verification footer) |

Two gotchas, both of which otherwise cost a round trip:

- **`ชื่อเอกสาร` rejects special characters**: `, " ' ; = ? & # \ / % : +`
  Write the document number with a hyphen — `ที่ อว 8116-XXXX ...` — as on the PDF (`ที่ อว 8116 / XXXX`) but with a hyphen for the slash. The validation message appears inline and shifts the form down, so re-read the page before clicking anything after a failed submit.
- **`file_upload` only accepts paths the session may read.** A PDF sitting outside the session's shared paths is rejected — copy it into the session scratchpad first and upload from there.

Use `file_upload` with the file input's `ref`; never click a file input, which opens a native picker you cannot see.

## Assign the signer

From the document list, click the person-plus icon in the **ผู้ลงนาม** column (`/manageAssign/<id>`) → **เพิ่มผู้ลงนาม** → search with **ชื่อ and นามสกุล in separate fields** → green `+` on the matching row.

The assignment saves immediately — there is no submit button. The document then shows as **รอลงนาม** with the signer's name.

## Download the signed copy

When the user asks for the signed PDF ("ดาวน์โหลดเอกสารที่ลงนามแล้ว", "เอาไฟล์ที่เซ็นแล้ว", "download the signed document"), use the script, not the browser. It signs in with the plugin's `.env` login (`ESIGN_USERNAME`/`ESIGN_PASSWORD`, else the `EDOC_` pair, as `pending-docs`), finds the document in **จัดการเอกสาร → อัปโหลดเอกสาร** (documents this account uploaded) and saves the PDF. It is read-only: it never signs, cancels or edits, and blocks those pages in its browser.

```bash
uv run "${CLAUDE_PLUGIN_ROOT}/scripts/esign_download.py" "<ชื่อเอกสาร>" --json [--out DIR] [--unsigned-ok]
```

If `CLAUDE_PLUGIN_ROOT` is not set, the script sits at `<plugin-root>/scripts/esign_download.py`.

- The name: the exact ชื่อเอกสาร (a `/` in a document number may be typed; e-Signature stores it as `-`), or a part of it that matches **exactly one** document. Several matches come back as `matches` with their names: ask the user which one, then run again with the exact name. Never pick one yourself.
- Saved to `--out`, default `~/Downloads`, as `<ชื่อเอกสาร>.pdf`; an existing file with other content is never overwritten.
- A document that is not fully signed is refused with its `state` and `signers` (รอลงนาม: say who has not signed yet). Use `--unsigned-ok` only when the user wants the current, unsigned copy; that file is named `… (unsigned).pdf`. A cancelled (ยกเลิก) document is always refused.
- Report the file, `pages` and `signature_fields`: the signed copy has one digital signature field per signer and the footer "ตรวจสอบได้ที่ (https://e-sign.buu.ac.th/verify)". A `warning` means e-Signature lists it as signed but the PDF has no signature field: say so.
- Exit 3 is missing login settings (see `pending-docs` for the `.env`); exit 1 is a refusal or an error, quoted in `error`.

## What not to do

- **Never click ลงนาม or ปฏิเสธการลงนาม.** Signing is the user's own act; stop once the document is queued and tell them it is waiting.
- Do not use **อัปโหลดเอกสาร (ลับ)** unless the user says the document is confidential.
- Do not delete or cancel documents in the list without being asked.
