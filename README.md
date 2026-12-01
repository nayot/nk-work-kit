# nk-work-kit

A [Claude Code](https://claude.ai/code) plugin for everyday work in the Faculty of
Engineering, Burapha University.

| Skill | What it does |
|---|---|
| `draft-memo` / `thai-memo` | Draft **บันทึกข้อความภายใน** (`nai`, internal memo) and **หนังสือภายนอก** (`nok`, external letter) from LibreOffice OTT templates, exported to ODT/PDF |
| `doc-number` | Request, list or cancel document numbers in the faculty's **ระบบขอเลขเอกสารอัตโนมัติ** |
| `thai-memo` (e-Signature) | Upload a finished PDF to **BUU e-Signature** and assign a signer; download the **signed PDF** afterwards (read-only, `esign_download.py`) |
| `pending-docs` | Report what is still waiting in **eDoc** (หนังสือค้างรับ) and **e-Signature** (รอลงนาม) — read-only |
| `edoc-digest` | Fetch unread **eDoc** documents and their PDFs, **ลงรับ** them, and write a summary report with important ones flagged and linked to their PDFs — never signs |
| `e-leave` | Check leave balance and status in **BUU e-Leave**, and submit (ยื่นใบลา) or cancel leave requests with evidence attached — shows the rendered ใบลา and submits only after you approve it |
| `transcribe` | Turn a meeting recording into a Markdown transcript — Thai, English or mixed |
| `project-manager` | Track ongoing projects as notes in an **Obsidian** vault: a generated dashboard with links to the notes, updates while you work, and an optional email digest of upcoming and overdue items |
| `business-card` | Turn a photo of a business card (นามบัตร) into a **Google Contact** (updating an existing one) and a Gmail **draft** greeting that shares your vCard link, and files the photo in your Drive **Business Cards** folder |
| `triage` | One short **Act / Read / FYI** list from Gmail, **eDoc**/**e-Signature** and WhatsApp — read-only; optionally emailed to yourself on weekday mornings and afternoons |
| `meet-attendees` | Who is, or was, in a **Google Meet** call: names, emails where Google shows them, join/leave times and who was on the invite, grouped as you ask — read-only |
| `exam-paper` | A multiple-choice exam end to end: the **paper**, a machine-readable **bubble answer sheet**, the department's **ใบปะหน้าข้อสอบ** / **ใบนำส่ง** and **ใบเซ็นชื่อเข้าสอบ** per room, then **marking** the scanned sheets with unclear marks listed for review |
| `pay-sheet` | A payment request (ค่าตอบแทนกรรมการ, วิทยากร …) into a one-page sheet with a **PromptPay QR per payee**, amount pre-filled, that becomes the **payment record**: each transfer slip read, filed and ticked with the bank's reference number, the slip images appended, and the reply to the requester drafted |
| `personal-finance` | **BUU Personnel Finance**: keep income, spending, advances, budget, mortgage, tax and a retirement projection in your own private **Google Sheet**, imported from Krung Thai and UOB statements, with an Obsidian or HTML dashboard |
| `tqf3` | Fill in a **มคอ.3** (TQF 3 course specification) in tqf.buu.ac.th from a spec JSON — objectives, CLOs per TQF domain, the week table, measurement per CLO, grade scale, resources, review — in your own browser, with the rendered result checked; you press ส่ง มคอ.3 yourself |
| `edu-claim` | Child-education claims (**ค่าเล่าเรียนบุตร**): from a school receipt, how much each channel pays, the government form **แบบ 7223** and the **BUU welfare-fund** form filled in, and each submission pack assembled in finance's order with every copy marked สำเนาถูกต้อง — plus the notes to write on the receipt by hand |
| `payment-certificate` | **ใบรับรองการจ่ายเงิน** for an expense without a proper receipt: the finance office's **บ.6-2** (in Thailand) or **34-15** (abroad) filled in with each item, the total and the Thai baht words, the payer's name and position, as .xlsx and PDF to print and sign |
| `uniserv-project` | Budget of an **academic-service project** (โครงการบริการวิชาการ): the **ค่าธรรมเนียมบริการวิชาการ** (university 7% + faculty share of the *expenditure*, each part rounded up to the ten), fixed revenue split into expenditure + fee, the ข้อ 19 cap on committee pay, Thai baht words, and the proposal's structure and approval route — from ระเบียบ ม.บูรพา พ.ศ. 2565, text included |
| `reg-grades` | Set up score items and enter marks for every section in **reg.buu.ac.th** (บันทึกคะแนน), matched to student IDs in your own browser — checked before each save and read back after; new items stay hidden from students until you switch them on |

Ask Claude in your own words, or use the slash commands below.

## Requirements

- [Claude Code](https://claude.ai/code) CLI
- Python 3 with `lxml` (`pip install lxml`)
- LibreOffice (for PDF export)
- For the `transcribe` skill only: [`uv`](https://docs.astral.sh/uv/), `ffmpeg`,
  an [OpenRouter](https://openrouter.ai/keys) API key, and optionally
  [`rclone`](https://rclone.org/) with a Google Drive remote (to file the
  recordings and transcripts) — see
  [Audio transcription](#audio-transcription).
- For the `pending-docs` skill only: [`uv`](https://docs.astral.sh/uv/) and
  Chromium for Playwright — see [Pending documents](#pending-documents).
- For the `e-leave` skill only: [`uv`](https://docs.astral.sh/uv/) and Chromium
  for Playwright, as for `pending-docs` — see [e-Leave](#e-leave).
- For the `project-manager` skill only: [`uv`](https://docs.astral.sh/uv/) and an
  Obsidian vault — see [Project manager](#project-manager).
- For the `business-card` skill only: [`uv`](https://docs.astral.sh/uv/), the
  Gmail connector, the Google Cloud CLI (`gcloud`) signed in with the
  contacts scope, and [`rclone`](https://rclone.org/) with a Google Drive
  remote (to file the card photos) — see
  [Business cards](#business-cards).
- For the `triage` skill only: [`uv`](https://docs.astral.sh/uv/); each source
  is optional — the Gmail connector, the `pending-docs` setup for eDoc, a
  WhatsApp MCP server; for the emailed brief, the `project-manager` mail setup
  (`PM_NOTIFY_TO`, `auth-gmail`) and bash — see [Triage](#triage).
- For the `meet-attendees` skill only: [`uv`](https://docs.astral.sh/uv/) and a
  one-time Google sign-in — see [Meet attendees](#meet-attendees).
- For the `exam-paper` skill only: [`uv`](https://docs.astral.sh/uv/), XeLaTeX
  (TeX Live) with the **Sarabun** font, `pdftoppm` (poppler) and LibreOffice —
  see [Exam paper](#exam-paper).
- For the `pay-sheet` skill only: XeLaTeX (TeX Live) with the **Sarabun** font and
  `qrencode` — see [Payment sheet](#payment-sheet).
- For the `edu-claim` skill only: XeLaTeX with the **TH SarabunPSK** font, `qpdf` and
  `pdfinfo` (poppler); `EDU_CLAIM_DIR` set to a private folder — see [Child-education claims](#child-education-claims).
- For the `payment-certificate` skill only: `python3`; for the PDF, LibreOffice with Calc and the
  **TH SarabunPSK** font, and `pdftoppm` (poppler) for the page preview — see [Payment certificates](#payment-certificates).
- For the `tqf3` skill only: Claude in Chrome, signed in to tqf.buu.ac.th by you.
- For the `reg-grades` skill only: Claude in Chrome, signed in to reg.buu.ac.th by you;
  `python3` for the helper.
- For the `personal-finance` skill only: [`uv`](https://docs.astral.sh/uv/),
  `pdftotext` (poppler) and a BUU Google account; optionally Obsidian and
  [`rclone`](https://rclone.org/) — see [Personal finance](#personal-finance).

## Install

The plugin is published through the `nayot-buu` marketplace, which lives in this
same repository. Add the marketplace once, then install from it:

```bash
claude plugin marketplace add nayot/nk-work-kit
claude plugin install nk-work-kit@nayot-buu
```

No authentication needed — the repository is public.

Inside a running Claude Code session the same two steps are available from the
`/plugin` menu.

Or clone first and add the marketplace from the local path:

```bash
git clone https://github.com/nayot/nk-work-kit
claude plugin marketplace add ./nk-work-kit
claude plugin install nk-work-kit@nayot-buu
```

Check what got installed with `claude plugin list` and
`claude plugin marketplace list`.

## Configuration

Everything the plugin needs from you lives in **one file**:

```bash
mkdir -p ~/.config/nk-work-kit
cp scripts/.env.example ~/.config/nk-work-kit/.env
chmod 600 ~/.config/nk-work-kit/.env      # Linux/macOS; skip on Windows
```

On Windows the file goes to `%APPDATA%\nk-work-kit\.env` instead (`~/.config`
still works if you prefer it).

| Variable | Used by | Notes |
|---|---|---|
| `OPENROUTER_API_KEY` | `transcribe` | From <https://openrouter.ai/keys> |
| `TRANSCRIBE_RCLONE_DEST` | `transcribe` | rclone `remote:path` (e.g. `GDrive:Recordings`) that the audio and its `.md` transcript are **moved** to after transcription. Empty: ask on first run. `none`: keep both local |
| `EDOC_USERNAME` / `EDOC_PASSWORD` | `pending-docs` | BUU login |
| `EDOC_INBOX` | `pending-docs` | Optional. Comma-separated inbox names; **leave empty to check them all** |
| `EDOC_DIGEST_INBOX` | `edoc-digest` | Required. Comma-separated inbox names to fetch and ลงรับ — no "all" default |
| `ESIGN_USERNAME` / `ESIGN_PASSWORD` | `pending-docs` | Optional — defaults to the `EDOC_` pair |
| `ELEAVE_USERNAME` / `ELEAVE_PASSWORD` | `e-leave` | Optional — defaults to the `EDOC_` pair |
| `TRIAGE_NAMES` | `triage` | Optional. Names, nicknames and role titles to watch for in WhatsApp groups; empty: inferred each run |
| `TRIAGE_TO` | `triage` | Optional. Your own address for the emailed brief; defaults to `PM_NOTIFY_TO` |

Lookup order is: real environment variables, then
`$XDG_CONFIG_HOME/nk-work-kit/.env`, then `%APPDATA%\nk-work-kit\.env` on
Windows, then `~/.config/nk-work-kit/.env`, then a `.env` beside the scripts. **Keep it in `~/.config`.** A plugin installs into a
version-pinned directory —
`~/.claude/plugins/cache/nayot-buu/nk-work-kit/<version>/` — so a `.env` left
beside the scripts is orphaned the moment you upgrade. The script-local path
remains as a fallback for running from a clone.

The `doc-number` skill stores no credentials; it keeps a signed-in Chromium
profile at `~/.local/share/buu-docnum/profile`, already outside the plugin.

## Platform support

| Skill | Linux | macOS | Windows |
|---|---|---|---|
| `pending-docs` | tested | should work | should work |
| `edoc-digest` | should work | tested | should work |
| `e-leave` | tested (cancel not yet) | should work | should work |
| `transcribe` | tested | should work | should work |
| `triage` | prototype tested (plugin version not yet) | should work (schedule via cron) | interactive only (the runner is bash) |
| `business-card` | script tested (full flow not yet) | should work | should work |
| `meet-attendees` | should work | ended meeting tested (live call and Calendar not yet) | should work |
| `personal-finance` | tested (Google sign-in step not yet) | should work | should work (`aisync` needs bash) |
| `exam-paper` | tested on synthetic scans (real scans not yet) | should work | should work |
| `pay-sheet` | should work | tested (macOS) | should work |
| `edu-claim` | tested (one claim, Nov 2026) | should work | should work |
| `uniserv-project` | should work | tested (macOS, Nov 2026) | should work |
| `payment-certificate` | form filling tested; PDF not yet (no Calc on the test server) | should work | should work |
| `doc-number` | tested | should work | needs a graphical session |
| `draft-memo` / `thai-memo` | tested | check the LibreOffice path | check the LibreOffice path |

Only Linux is actually tested. Nothing in the Python is platform-specific —
paths go through `pathlib`, config resolution understands `%APPDATA%`, and
stdout is forced to UTF-8 so Thai text survives a Windows console code page —
but macOS and Windows have not been exercised end to end. Two things to know:

- **LibreOffice** is invoked as `libreoffice` in these docs, which is the Linux
  name. On macOS it is
  `/Applications/LibreOffice.app/Contents/MacOS/soffice`, on Windows
  `soffice.exe`. Substitute accordingly when converting to PDF.
- The scripts carry a `#!/usr/bin/env -S uv run --script` shebang, which
  Windows ignores. That is fine — every documented invocation is
  `uv run <script>`, which works the same on all three platforms.

## Usage

### Slash command

```
/draft-memo nai    # บันทึกข้อความภายใน
/draft-memo nok    # หนังสือภายนอก
```

Claude will guide you through collecting all required fields, then generate the document.

### Model-invoked

The skill also activates automatically when you describe a Thai memo task:

> "ร่างบันทึกข้อความถึงหัวหน้าภาควิชาเพื่อขอแก้ไขเกรด"

Same for transcription — no slash command needed, just describe the task:

> "Transcribe this meeting recording for me" (with an audio file path or attachment)
> "ช่วยถอดเสียงไฟล์นี้หน่อย"

### Direct script

```bash
python3 scripts/build_memo.py examples/grade_correction_nai.json
# → /tmp/memo_grade_correction.odt

libreoffice --headless --convert-to pdf /tmp/memo_grade_correction.odt
```

## JSON schema

See [`examples/grade_correction_nai.json`](examples/grade_correction_nai.json) for a full example.

| Field | Type | `nai` | `nok` | Description |
|---|---|---|---|---|
| `type` | string | ✓ | ✓ | `"nai"` or `"nok"` |
| `department` | string | ✓ | — | ส่วนงาน |
| `phone` | string | optional | — | โทร. |
| `from_org` | string | — | ✓ | ชื่อหน่วยงานผู้ส่ง |
| `from_address` | string[] | — | optional | ที่อยู่ (list of lines) |
| `doc_number` | string | optional | ✓ | เลขที่หนังสือ |
| `date` | string | ✓ | ✓ | วันที่ (Thai Buddhist Era string) |
| `subject` | string | ✓ | ✓ | เรื่อง |
| `to` | string | ✓ | ✓ | เรียน |
| `references` | string[] | — | optional | อ้างถึง (one line each, before สิ่งที่ส่งมาด้วย) |
| `enclosures` | string[] | — | optional | สิ่งที่ส่งมาด้วย |
| `body` | string[] | ✓ | ✓ | เนื้อความ (one string per paragraph) |
| `table` | object | optional | optional | `{ headers, rows }` |
| `attachments` | string[] | optional | optional | สิ่งที่แนบ (numbered list) |
| `signer_name` | string | ✓ | ✓ | ชื่อผู้ลงนาม |
| `signer_roles` | string[] | ✓ | ✓ | ตำแหน่ง (one string per line) |
| `endorsers` | object[] | optional | — | `{ name, roles }` each, signing below the signer (e.g. ผู้บังคับบัญชาขั้นต้น); empty `name` leaves a dotted line |
| `contact_box` | string[] | — | ✓ | ส่วนราชการเจ้าของเรื่อง / โทร / อีเมล — one string per line, printed in a borderless text box right after the signature block. Always emitted; without it the box shows `from_org` only, with a warning |
| `numerals` | string | optional | optional | `"arabic"` (default) or `"thai"` — see below |
| `output` | string | optional | optional | Output `.odt` path |

**Numerals.** From 01.11.2569 BUU official letters and memos to any unit, inside
or outside the university, use Arabic numerals (`ที่ อว 8116/1411`,
`8 ตุลาคม 2569`); Thai numerals (๐–๙) are only for documents addressed to
สำนักพระราชวัง. Thai month names and the Buddhist-era year stay. Source: BUU
administrative committee meeting 10/2569 (06.10.2569, agenda 5.4.5), circular
อว 8100/ว 13719 (22.10.2569). With the default `"numerals": "arabic"`,
`build_memo.py` writes generated numbers (default date, attachment list) in
Arabic digits and converts any Thai digit in the document to Arabic, with a note
on stderr; it warns if `to` names สำนักพระราชวัง. `"numerals": "thai"` writes the
generated numbers in Thai digits and leaves the given text as written, so the
JSON must then carry Thai digits itself.

## Templates

The `templates/` directory contains OTT files for Burapha University (BUU). To use with another institution's templates, replace the `.ott` files — the script will pick them up automatically as long as filenames match.

The bundled templates carry the BUU letterhead, page styles and paragraph
styles only — the body is intentionally empty, since `build_memo.py` replaces
it with the document's own content.

## Signed documents from e-Signature

`scripts/esign_download.py` (used by the `thai-memo` skill) saves the signed PDF of a document you uploaded to
**BUU e-Signature**. It signs in with the same `.env` login as `pending-docs`, finds the document in จัดการเอกสาร →
อัปโหลดเอกสาร by its name (or a part matching exactly one document), and is read-only: pages that sign, cancel or
edit are blocked in its browser. A document not yet fully signed is refused unless `--unsigned-ok` is given.

```bash
uv run scripts/esign_download.py "<ชื่อเอกสาร>" [--out DIR] [--unsigned-ok] [--json]   # default folder: ~/Downloads
python3 scripts/esign_download_test.py                                              # offline tests
```

## Pending documents

The `pending-docs` skill wraps `scripts/check_pending.py`, which signs in to
**eDoc** and **BUU e-Signature** and counts what is waiting. It is strictly
read-only — it never opens, receives or signs a document, because opening a
document in eDoc marks it read.

Setup: fill in `EDOC_USERNAME` / `EDOC_PASSWORD` in
[`~/.config/nk-work-kit/.env`](#configuration) (e-Signature reuses them by
default), then install the browser once:

```bash
uv run --with playwright==1.60.0 playwright install chromium
```

Direct use:

```bash
uv run scripts/check_pending.py            # report
uv run scripts/check_pending.py --json     # machine-readable
uv run scripts/check_pending.py --only esign
```

An eDoc account usually has several inboxes — personal, faculty, department,
and any role the user holds. The script discovers them at run time and reports
each one separately, so leave `EDOC_INBOX` empty unless you want to narrow the
check. An `EDOC_INBOX` name that is not on eDoc's ทางลัด tab is reported as
"not listed (likely no new documents)" rather than an error — an inbox with
nothing new can drop off the tab — together with the names that are listed,
so a typo still shows. The same applies to `EDOC_DIGEST_INBOX` in
`edoc-digest`.

Two eDoc numbers are reported per inbox and they are not the same: documents
marked **ใหม่/ยังไม่ได้อ่าน** (the actionable count) and the full
**รายการหนังสือค้างรับ** list, which on a shared inbox is a years-deep backlog
and is capped by the server at 500 rows.

The Playwright logic began as a port of the eDoc and e-Sign checkers in
[eDashboard](https://github.com/nayot/NKAutomationAI); the eDoc half has since
been rewritten around multi-inbox discovery.

## eDoc digest

The `edoc-digest` skill wraps `scripts/edoc_digest.py`. For each unread
document in the inboxes named by `EDOC_DIGEST_INBOX` it saves the detail page,
downloads every attachment, extracts the PDF text layer, and — with
`--receive` — ลงรับ the document once all of that is on disk. Claude then
reads the result and writes a report: important documents (urgent, deadlines,
action needed from you, money/people/legal) flagged at the top with links to
their PDFs, the rest in an FYI table.

It never signs. ลงรับ uses "ไม่ออกเลข" or "ใช้หมายเลขเดิม" only; if the dialog
would issue a new เลขรับ from a number book, the document is left unreceived.
A document whose attachments failed to download is also left unreceived.

Output goes to `~/.local/share/nk-work-kit/edoc/<YYYY-MM-DD>/`
(`%LOCALAPPDATA%\nk-work-kit\edoc\` on Windows): `manifest.json`, one
folder per document with its PDFs and extracted text, and Claude's
`report-<HHMM>.md`.

Direct use:

```bash
uv run scripts/edoc_digest.py --json                 # fetch only, no ลงรับ
uv run scripts/edoc_digest.py --receive --json       # fetch + ลงรับ
uv run scripts/edoc_digest.py --all --receive        # also rows already read but not received
```

Opening a document marks it read in eDoc, so a second run finds nothing
unread; `--all` picks up anything still in ค้างรับ.

## e-Leave

The `e-leave` skill wraps `scripts/eleave.py`, which signs in to
**https://e-leave.buu.ac.th** through BUU SSO with the eDoc account.

```bash
uv run scripts/eleave.py balance                   # วันลาคงเหลือ, leave taken
uv run scripts/eleave.py status [--year 2569]      # สถานะการลา + approvers
uv run scripts/eleave.py types                     # leave types, which are automated
uv run scripts/eleave.py fields ไปราชการ            # form fields of one type
uv run scripts/eleave.py request spec.json         # fill + review page only
uv run scripts/eleave.py request spec.json --confirm <preview_id>   # submit
uv run scripts/eleave.py cancel --start 2026-11-18 [--confirm]
```

`request` takes a JSON spec (type, dates, half days, reason, evidence files;
see the script's docstring or `skills/e-leave/SKILL.md`). Without `--confirm`
it fills the form, stops at e-Leave's own review page and prints the rendered
ใบลา with a `preview_id`; `--confirm <preview_id>` submits, and refuses if the
ใบลา differs from the previewed one. Submitting and cancelling e-mail the
approvers, so Claude always shows the preview and waits for your yes.
Evidence must be .pdf/.jpg/.jpeg/.png under 5 MB. ลากิจ, ลาป่วย, ลาพักผ่อน,
ไปราชการ and the two ไปต่างประเทศ types are automated; the rare long forms
(อุปสมบท, ช่วยเหลือภริยาคลอดบุตร, ติดตามคู่สมรส, ฟื้นฟูสมรรถภาพ) are left to
the website. Review-page screenshots go to `~/.local/share/nk-work-kit/eleave/`.

Submitting has been verified with a real request; the cancel step follows the
official manual and has not yet been exercised.

## Project manager

The `project-manager` skill wraps `scripts/projects.py` and uses an Obsidian
vault as both database and dashboard. Each project is a **hub note** (by
convention in `Projects/`) with `type: project` frontmatter — `status`,
`priority`, `next_action`, `next_action_due`, `waiting_on`, `waiting_since`, `updated` — plus
Tasks-plugin checkboxes (`- [ ] … 📅 YYYY-MM-DD`). Hub notes link to your
existing meeting notes instead of replacing them; a task in any other note
counts for a project when its line links the hub.

While you work, Claude updates the hub notes (ticks tasks, logs meetings,
moves the next action) and regenerates `Projects/Dashboard.md`. The dashboard
leads with **Dataview** views: loose tasks (from `Projects/To-do.md`, ranked
by ⏫/🔽 priority, then due date), a focus list of overdue and due-in-14-days
items, one row per project with open/late task counts and a stale flag, and
waiting-on-others, one row per party with the working days each has waited
(Mon–Fri minus Thai government holidays; `projects.py waiting [--days N] [--json]`
lists those over N, default 2; the email digest repeats them). `waiting_on` is
one string or a YAML list of parties, each a string or `{who, what, since}`. A loose task can later be turned into a project. They are live: they update
the moment a note changes, and ticking a task in the dashboard ticks it in its
note. The views need the Dataview plugin, and the dashboard explains how to
install it.

Optional: with `PM_KANBAN=1`, each dashboard rebuild also writes
`Projects/Kanban.md`, a board for the Obsidian Kanban plugin with one card per
project in 🔴 Overdue, 🟡 This week, ⏳ Waiting on others and 🟢 On track
(idea/on-hold in a folded last column). It is regenerated from the hub notes,
so cards dragged by hand go back on the next rebuild.

The dashboard links to a bilingual (English/Thai) **user manual**,
`Projects/User Manual.md`. A `SessionStart` hook writes it in the first Claude
Code session after the plugin is installed or updated. The hook does nothing
until project tracking is set up, and `projects.py manual --force` rewrites the
manual by hand.

Setup: run `/project-manager setup`, or ask "set up project tracking". Claude
finds your vault, surveys it without changing anything, suggests 5–8 active
projects from recent notes (and from email and calendar if those connectors
are on), pre-fills a status card for each one for you to correct, then creates
the hub notes and the first dashboard. You can also set it up by hand in
[`~/.config/nk-work-kit/.env`](#configuration):

```
OBSIDIAN_VAULT=/path/to/your/vault
```

Direct use:

```bash
uv run scripts/projects.py list [--json]
uv run scripts/projects.py dashboard
uv run scripts/projects.py kanban                # Kanban board alone (PM_KANBAN=1 adds it to dashboard)
uv run scripts/projects.py manual [--force]      # bilingual user manual note
uv run scripts/projects.py digest --days 14
uv run scripts/projects.py new "Project name" --area X --due 2026-12-15
uv run scripts/projects.py notify --dry-run
uv run scripts/projects.py scan-inbox --dry-run  # needs auth-gmail --scan
uv run scripts/projects_test.py                  # offline tests: Kanban board
```

**Inbox scan (optional).** `scan-inbox` reads new Gmail (not Promotions, Social or Updates) and
upcoming Calendar events, asks `claude -p` (no tools, JSON output only) which
of them are tasks for a tracked project, validates the answer, and appends each
task, linked to its email or event, to the hub's `## Suggested from inbox`
section. Run `projects.py auth-gmail --scan` once to grant read-only Gmail and
Calendar access. Email content is sent to Anthropic through Claude Code.

**Email digest (optional).** `notify` emails `PM_NOTIFY_TO` only when something
is overdue or due within `PM_NOTIFY_DAYS`, or someone has been waited on for more
than `PM_WAITING_DAYS` working days; each item links to its note with an
`obsidian://` URL. Send via the Gmail API (`PM_MAIL_METHOD=gmail-oauth`, the
default): run `projects.py auth-gmail` once and sign in with your BUU Google
account. No Google Cloud setup is needed: the plugin ships its own OAuth client
(Internal to the BUU Workspace); to use your own Desktop-app client instead,
save it as `~/.config/nk-work-kit/credentials.json`. The bundled client file is public
on purpose: Google treats a desktop app's client secret as non-confidential, and
only BUU accounts can use it. What *is* secret is your own
`~/.config/nk-work-kit/gmail-token.json`: never share or commit it. Or send via SMTP (`PM_MAIL_METHOD=smtp`, e.g. a
Gmail app password), or via gcloud ADC (`PM_MAIL_METHOD=gmail-api`, often
blocked by Google for Gmail scopes). Schedule it with a systemd user timer,
cron, launchd or Task Scheduler — see
[`skills/project-manager/SKILL.md`](skills/project-manager/SKILL.md). An always-on
server can send it instead: a git clone plus the config files is enough, no
plugin or Claude Code needed, and it runs `notify` only when it sees a one-way
copy of the vault. The skill page walks through it. Without
an always-on machine, skip the schedule and ask Claude "what's due?", or use a
Claude cloud routine that writes a Gmail draft.

## Audio transcription

The `transcribe` skill wraps `scripts/transcribe.py` — a single-file CLI
(vendored from [autoTranscribe](https://github.com/nayot/autoTranscribe),
which remains the source of truth) that sends audio to an audio-capable LLM
via OpenRouter and writes a Markdown transcript: summary, then
`[MM:SS]`-timestamped, speaker-labeled, verbatim text in the original
language — Thai, English, or mixed, never translated.

Setup: paste your OpenRouter key into
[`~/.config/nk-work-kit/.env`](#configuration) as `OPENROUTER_API_KEY=`.

When the transcript looks right, Claude **moves the recording and its `.md`
transcript** to a Google Drive folder with [`rclone`](https://rclone.org/), so
the pair stays together. The folder is `TRANSCRIBE_RCLONE_DEST` (an rclone `remote:path`).
Claude asks for it on the first run and saves it to the `.env`. Set it to
`none` to keep both local. The script itself never uploads anything, so
running it directly leaves both files in place.

For a meeting, Claude then **fills in the meeting note** in your Obsidian vault
(`OBSIDIAN_VAULT`). If you prepared a note beforehand (agenda, invited
attendees), it fills that note in place and keeps what you wrote. Otherwise it
creates one from your vault's meeting template, dated for the meeting, with a
link back to the recording and transcript.

Direct use:

```bash
uv run scripts/transcribe.py path/to/recording.m4a --model google/gemini-2.5-flash --yes
# → path/to/recording.md
```

Ask Claude instead and it will pick a model, run it, and summarize the result
in chat — see [`skills/transcribe/SKILL.md`](skills/transcribe/SKILL.md) for
the model catalog and the long-file chunking behavior.

## Business cards

Send Claude a photo of a business card (or say "here's a card" with the image)
and the `business-card` skill reads it — Thai and English sides kept as they
are, phones normalised to `+66`, unsure characters flagged with "(?)" — and
shows the fields as a table. It then:

1. **Saves the contact.** It searches your Google Contacts first. An existing
   contact is updated and a new one is created with `scripts/gcontacts.py`
   (People API), since the Contacts connector is search-only. If that can't
   sign in, a new contact becomes a `.vcf` file, built by `scripts/make_vcf.py`, in `~/Downloads/`,
   for you to import at contacts.google.com or open on your phone.
2. **Files the photo** in your Google Drive "Business Cards" folder with
   `rclone`, named `<First> <Last> - <Org> <date>`. It copies the photo, so the
   local file stays, and never overwrites a file of the same name. It needs an
   rclone Google Drive remote, and is skipped if there isn't one.
3. **Drafts a greeting email** in Gmail — English, or Thai for Thai
   counterparts — thanking them and linking your vCard. It is a draft; nothing
   is sent.

Setup, once: sign gcloud's Application Default Credentials in with the
contacts scope. `gcontacts.py` stores nothing itself.

```bash
gcloud auth application-default login \
  --scopes=https://www.googleapis.com/auth/contacts,https://www.googleapis.com/auth/cloud-platform
```

Direct use:

```bash
uv run scripts/gcontacts.py search "Somchai"
uv run scripts/gcontacts.py create contact.json        # refuses an email already on a contact; --force overrides
uv run scripts/gcontacts.py update people/c123 --add-phone "+66 81 234 5678"
python3 scripts/make_vcf.py contact.json Somchai_Jaidee.vcf
```

The JSON fields are listed in
[`skills/business-card/SKILL.md`](skills/business-card/SKILL.md).

## Personal finance

The `personal-finance` skill (**BUU Personnel Finance**) keeps your money in a
private Google Sheet that it builds for you: transactions, budget, card
statements, advances owed back by the university (เงินทดรองจ่าย, ค่าเล่าเรียนบุตร),
mortgage, tax, investments and a retirement projection to your plan age.
`scripts/pf.py` imports **Krung Thai** account and home-loan statements and
**UOB** credit-card e-statements (PDF). Each statement is checked against the
totals the bank printed on it before anything is written, re-importing never
duplicates rows, and locked PDFs are opened with a password you type at import
time — it is never stored. The dashboard (Obsidian Markdown, or `--html` for a
browser) shows totals only.

User manual: [Thai](templates/personal-finance-manual.th.md) ·
[English](templates/personal-finance-manual.en.md).

Setup, once — or just tell Claude "set up personal finance tracking":

```bash
uv run scripts/pf.py auth                                  # BUU Google sign-in, Sheets access only
uv run scripts/pf.py setup --dob 1980-01-15 --save         # creates the sheet, saves PF_SHEET_ID
uv run scripts/pf.py init-folder ~/Finance --save          # Statements/, Tax/, Insurance/, saves PF_DIR
```

Then each month:

```bash
uv run scripts/pf.py import --dry-run && uv run scripts/pf.py import
uv run scripts/pf.py dashboard [--html]
```

`auth` uses the plugin's bundled OAuth client (Internal to the BUU Workspace) or
your own `credentials.json` in `~/.config/nk-work-kit/`; the token is saved as
`pf-token.json` there. If gcloud Application Default Credentials already carry
the spreadsheets scope, they are used instead.

Optional sync across machines: `scripts/aisync` runs `rclone bisync` between a
folder under `AISYNC_ROOT` (default `~/aiSpace`) and the same path on Google
Drive; `pf.py init-folder <dir> --sync` adds Claude Code hooks that run it at
the start and end of each session in that folder. It needs rclone 1.66 or
newer: Ubuntu 24.04's apt package (1.60) is too old, so install the official
binary (for example into `~/.local/bin`). On a first run or after an error it
resyncs, which never deletes; where a file differs, the newer copy wins.

## Exam paper

The `exam-paper` skill takes a multiple-choice exam from questions to marks. One
JSON spec per exam ([`examples/exam_spec.json`](examples/exam_spec.json)) holds
the course, date, number of questions, choices (4 or 5), ID digits, parts and
rooms; every script reads it. Keep the filled-in spec, questions, key, roster and
outputs with the course, not in this repository.

```bash
python3 scripts/exam_paper.py check spec.json questions.tex key.txt   # key balance, length cues, option order
python3 scripts/exam_paper.py build spec.json questions.tex --out out/
python3 scripts/exam_omr_sheet.py spec.json --out out/                # bubble answer sheet (print at 100 %)
uv run scripts/exam_omr_test.py --spec spec.json --sheet out/answer_sheet.pdf --work /tmp/omr
python3 scripts/exam_cover_form.py spec.json --out out/               # ใบปะหน้าข้อสอบ
python3 scripts/exam_transmittal.py spec.json --roster roster.csv --out out/   # ใบนำส่ง
python3 scripts/exam_signin.py spec.json roster.csv --out out/        # ใบเซ็นชื่อเข้าสอบ per room
uv run scripts/exam_omr_read.py --spec spec.json --key key.txt scans.pdf --out marks/ --roster roster.csv
```

The answer sheet fits 1–75 questions, 4–5 choices and 4–13 ID digits, and prints
a layout code and a fingerprint row; the reader refuses a sheet that doesn't
match the spec rather than reading it shifted. Marks it can't be sure of
(double, faint, half-erased, unknown ID) are never guessed: they go to
`review.csv` with a cropped image each, and your decisions go back in through
`overrides.csv`. The blank faculty forms are in `templates/exam/`.

## Payment sheet

The `pay-sheet` skill handles a transfer request end to end. Paste or point Claude
at the request (an email listing people, amounts and PromptPay numbers or bank
accounts) and it writes one `payments.json`
([`examples/payments.json`](examples/payments.json)) in the project's finance folder
and builds a one-page sheet: a row per payee with a **PromptPay QR that carries the
amount** on PromptPay rows (bank rows show the account number only), the status,
reference and slip columns empty. You scan each QR with your bank app, check the
recipient's name, confirm — and send Claude the slips. It reads each one, matches it
to its row by name, amount and the last digits, files it as `receipts/NN-REF.jpg`,
marks the row paid with the bank's reference number, appends the slip images as
extra pages, and drafts the reply to the requester with every reference listed.
Transfers that went out from the wrong account and were reimbursed are recorded as
a correction with the net amount that left the project account.

```bash
python3 scripts/pay_sheet.py check dir/                                   # totals, refs, slips present
python3 scripts/pay_sheet.py build dir/                                   # payments.json → PDF (+ qr/)
python3 scripts/pay_sheet.py mark dir/ 2 --ref A0000000000000000 --date "1 ม.ค. 2570 09:00" --slip ~/Downloads/slip.jpg
python3 scripts/pay_sheet.py payload 081-234-5678 1200                    # the PromptPay payload, to check
```

Claude never makes a transfer or types a number into a bank app; the JSON, QR
images and slips carry account and phone numbers, so keep the folder with the
project's private finance records.

## Triage

Ask "anything I need to act on?" (or `/triage`) and the `triage` skill reads
what arrived since its last brief — or the last 24 hours — in **Gmail**,
**eDoc**/**e-Signature** (through `check_pending.py`, so nothing is opened or
received) and **WhatsApp**, and answers with one short list:

- 🔴 **Act** — needs your reply, decision, signature or attendance, sorted by
  deadline;
- 🟡 **Read** — worth knowing, nothing to do;
- ⚪ **FYI** — counts only.

The same matter arriving by email, WhatsApp and eDoc is one item. Each source
is optional and skipped with a one-line note when it isn't set up: Gmail needs
the Gmail connector, eDoc the [pending-docs](#pending-documents) login, and
WhatsApp a WhatsApp MCP server. In group chats only messages that name you
count; the names come from `TRIAGE_NAMES` or are inferred from your eDoc inbox
name, and the brief says which ones it watched.

It is strictly read-only: it never replies, drafts, labels or marks anything
read, never ลงรับs (it never uses `edoc-digest`), and never signs.

**Emailed brief (optional).** Run `/triage setup`. Claude checks the sources,
confirms your names and your own address (`PM_NOTIFY_TO`, the same mail setup
as the [project digest](#project-manager)), sends one test brief, then installs
a systemd user timer (`nk-triage.timer`, weekdays 07:30 and 13:30; cron on
macOS). The timer runs `scripts/triage_run`, which calls
`claude -p "/nk-work-kit:triage --email"` with only read tools allowed and
every send/reply/forward/draft/label/mark-read tool denied. The brief is sent
by `scripts/triage_send.py`, which has no recipient option: it mails only
`TRIAGE_TO`/`PM_NOTIFY_TO`, a single address, and refuses one that isn't the
signed-in account whenever it can tell. Briefs and logs go to
`~/.local/state/nk-work-kit/triage/`.

```bash
uv run scripts/triage_send.py --show-config        # window + non-secret settings
uv run scripts/triage_send.py --subject "Test" --html brief.html --dry-run
scripts/triage_run --dry-run                        # print the headless command
systemctl --user list-timers nk-triage.timer        # next scheduled brief
```

## Meet attendees

Ask "who's here?" (or "ใครอยู่ในห้องบ้าง") during a Google Meet call and the
`meet-attendees` skill lists who is in it, and who has left; ask about an
ended meeting (Meet keeps records about 30 days) by its code or link. It can
group them by organisation, by invited vs not invited (including invitees who
never joined), or by still here vs left. Times are Asia/Bangkok.

Emails come from the BUU directory and your Google Contacts; for other people
Google shows only a name, and the skill fills in the email from the calendar
invite only when the name matches exactly one invitee — by the invitee's name,
or, when the invite has only an address, by its form (`kerwin_hing@`,
`schalam@`, `petchtinnabal@`) — marked "from invite". A one-letter name such as
"Gloria H" is never matched to an address.
Meet shows an **ended** meeting only to its organiser; a **live** one to anyone
in it.

Setup, once: sign in with your BUU Google account. It uses the plugin's own
Google sign-in (no `gcloud`), asks for read-only Meet, directory, contacts and
calendar access, and keeps its token in `~/.config/nk-work-kit/meet-token.json`.

```bash
uv run scripts/meet_attendees.py auth                 # opens a browser; --no-browser prints a link
uv run scripts/meet_attendees.py                      # the meeting on your calendar now
uv run scripts/meet_attendees.py abc-mnop-xyz --json  # by code or meet.google.com link
uv run scripts/meet_attendees.py recent               # your recent meetings
```

## TQF 3 (มคอ.3)

The `tqf3` skill enters a course specification into BUU's TQF system
(https://tqf.buu.ac.th) in your own signed-in Chrome. You write the content once
as a spec JSON (`examples/tqf3_spec.json` shows the schema: section-1 texts and
objectives, CLOs with TQF domain and PLO codes, the week table, measurement per
CLO, components, grade scale, resources, review); the helper checks it and
prints what each page needs:

```bash
python3 scripts/tqf3.py check spec.json                 # weights, hours, CLO links, unsupported characters
python3 scripts/tqf3.py text  spec.json --section 32    # texts to paste
python3 scripts/tqf3.py js    spec.json --section 31    # page script for the week table (adds --no-save to dry-run)
```

Known quirks of the system, handled by the skill: a course appears only after
"ปรับปรุงรายวิชาจากระบบทะเบียน"; the course may be mapped to another department's
curriculum PLOs (the skill shows you the system's list before adding CLOs);
CLOs can't be edited, only deleted; the database stores Greek letters and math
symbols as "?" (write them as words). The skill saves section by section and
reads the rendered มคอ.3 back; it never presses ส่ง มคอ.3.

## Child-education claims

The `edu-claim` skill turns a school receipt into the claim packs for both channels a BUU staff member may have:
the government form **แบบ 7223** (ข้าราชการ, or staff who keep ข้าราชการบำนาญ rights) and the **BUU welfare-fund**
form (กองทุนสวัสดิการมหาวิทยาลัยบูรพา). Both forms are rebuilt from scans of the printed originals and match them
line for line. The packs follow the order finance has approved before, with the สำเนาถูกต้อง blocks and the
"for this claim only" line on certificates; you sign the printout.

```bash
python3 scripts/edu_claim.py check examples/edu_claim_welfare.json                  # amounts add up, words match
python3 scripts/edu_claim.py fill  examples/edu_claim_welfare.json /tmp/edu_claim_welfare.pdf
python3 scripts/edu_claim.py fill  examples/edu_claim_gov.json /tmp/edu_claim_gov.pdf
python3 scripts/edu_claim.py pack  examples/edu_claim_pack.json                      # form + certified copies
python3 scripts/edu_claim.py blank /tmp/form_7223.pdf --form gov                     # empty form
python3 scripts/edu_claim.py words 20500                                             # สองหมื่นห้าร้อยบาทถ้วน
```

Your details (names, titles, children, document paths and the amounts approved before) live in
`$EDU_CLAIM_DIR/profile.json`, with one folder per claim; keep that folder private. The skill never invents a
claim rate: it uses your approved precedents, and asks when a receipt is new. The receipt itself is not
printed into the pack — the skill gives you the notes to write on it by hand.

## Payment certificates

The `payment-certificate` skill fills in the finance office's **ใบรับรองการจ่ายเงิน** when an expense has no
proper receipt: **บ.6-2** for an expense in Thailand where the payee cannot give a receipt (taxis, motorcycle taxis,
market stalls; travel and training claims) and **34-15** for a payment abroad where no receipt is issued, or the
receipt does not meet ข้อ 12 of BUU's payment regulation. The forms are the finance office's own .xlsx files
(`templates/finance/`); the script writes only the item, total, baht-words and signer cells and leaves the rest
untouched. The person who paid signs the printout.

```bash
python3 scripts/pay_cert.py check examples/pay_cert_domestic.json
python3 scripts/pay_cert.py fill  examples/pay_cert_domestic.json /tmp/pay_cert.xlsx --pdf --png
python3 scripts/pay_cert.py words 485.50                    # สี่ร้อยแปดสิบห้าบาทห้าสิบสตางค์
python3 scripts/pay_cert_test.py                            # offline tests
```

## Academic-service project budgets

The `uniserv-project` skill does the arithmetic of a โครงการบริการวิชาการ under ระเบียบมหาวิทยาลัยบูรพา ว่าด้วยการบริหาร
โครงการบริการวิชาการ พ.ศ. 2565 (full text in `skills/uniserv-project/regulation-2565.md`):

```bash
python3 scripts/uniserv_budget.py solve 195600              # → expenditure 170,080 + fee 25,520 (11,910 + 13,610)
python3 scripts/uniserv_budget.py check examples/uniserv_budget.json
```

The fee is reckoned on the project's **expenditure** (ข้อ 16–17: university ≥ 7%, faculty ≥ 5%, each part rounded up
to the ten; the Faculty of Engineering uses 7% + 8% = 15%), so with fixed revenue it is not 15% of the revenue.
`check` also tests every qty × unit product, the revenue/expenditure balance and the ข้อ 19 cap on committee pay.

## License

MIT
