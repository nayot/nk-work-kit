---
name: payment-certificate
description: Fill in BUU's ใบรับรองการจ่ายเงิน (payment certificate) for an expense that has no receipt, or whose receipt does not meet the university's rules — form บ.6-2 for an expense in Thailand (taxi, motorcycle taxi, market stall, anyone who cannot issue a receipt; travel and training claims) and form 34-15 for a payment abroad where no receipt is issued or the receipt does not meet ข้อ 12 of BUU's payment regulation. Lists each item with its date and amount, the total and the total in Thai baht words, and the payer's name and position, as an .xlsx and a PDF to print and sign. Use when the user says "ไม่มีใบเสร็จ", "ใบเสร็จไม่สมบูรณ์", "ใบเสร็จไม่ครบ", "ใบรับรองการจ่ายเงิน", "บ.6-2", "บ.๖-๒", "แบบ 34-15", "no receipt", "the receipt is incomplete", "lost the receipt", or is putting together a travel, training or project claim with expenses that have no proper receipt.
version: 1.0.1
---

# ใบรับรองการจ่ายเงิน (no receipt / incomplete receipt)

The finance office's own two forms, filled in by one script:

```
S="${CLAUDE_PLUGIN_ROOT}/scripts/pay_cert.py"
python3 "$S" check SPEC.json                      # total, baht words, problems (JSON; exit 1 on a problem)
python3 "$S" fill  SPEC.json OUT.xlsx --pdf --png  # the filled form, OUT.pdf, and OUT-page1.png to look at
python3 "$S" words 485.50                         # สี่ร้อยแปดสิบห้าบาทห้าสิบสตางค์
python3 "$S" where                                # the two template files
```

If `CLAUDE_PLUGIN_ROOT` is not set, the script is in `<plugin-root>/scripts/`. It is stdlib Python; `--pdf` needs
LibreOffice with its spreadsheet part (Calc) and the TH SarabunPSK font, `--png` also `pdftoppm`. The SPEC schema
is in the script's docstring; `examples/pay_cert_domestic.json` and `examples/pay_cert_abroad.json` are worked
placeholder examples.

## Which form

| Situation | Form | `"form"` |
|---|---|---|
| Paid in Thailand and the payee cannot give a receipt ("ไม่อาจเรียกใบเสร็จรับเงินจากผู้รับเงินได้"): taxi, motorcycle taxi, songthaew, tolls without a slip, a market stall; travel (ไปราชการ) and training claims | **บ.6-2** (11 item rows) | `domestic` |
| Paid abroad, where law or custom issues no receipt, or the receipt does not meet ข้อ 12 of ระเบียบมหาวิทยาลัยบูรพาว่าด้วยการจ่ายเงินและวิธีการจ่ายเงิน (e.g. no payer name, no date, a ticket machine) | **34-15** (9 item rows) | `abroad` |

A proper receipt (ใบเสร็จรับเงิน that names the payee, the payer, the date, the items and the amount, signed by the
payee) needs no certificate: attach it instead. When it is not clear whether a receipt is acceptable, say what is
missing from it and let the user decide with the finance officer; do not decide for them.

## Rules

- **The person who paid signs it.** The form certifies that they paid and that it was for the university's work.
  Prepare it for them; never sign for anyone. ลงชื่อ stays blank; their name goes in the brackets below it.
- **Never invent an amount, a date or an item.** Take them from what the user tells you, their notes, a booking or
  a bank or e-wallet record they show you. If anything is missing or unclear, ask. Estimates ("about 200") are not
  amounts: ask for the figure they actually paid.
- One certificate per claim and per form: more items than rows means a second sheet, so ask how to split them.
- Amounts are in baht. For a payment abroad, ask which baht amount the claim uses (the rate on the day or the rate
  the finance office uses) and give the original currency in the item text if the user wants it (for example
  `ค่ารถไฟใต้ดิน (980 เยน)`); never convert currency yourself without a rate the user gives.
- Numerals are **Arabic by default** (BUU rule from 01.11.2569, as for memos). Use `"numerals": "thai"` only when
  the user asks for Thai numerals.
- Leave the signer `"date": null` when the user will date it on signing; the dotted date line stays.

## Steps

1. Work out which form applies (table above) and list the items with the user: date, what it was (from where to
   where for transport), amount. Item dates are ISO (`2026-11-30`), printed as `30 พ.ย. 2569`; free text such as
   `30-31 พ.ย. 69` prints as given.
2. Ask for the payer's name as it should be printed (with คำนำหน้า: นาย / นาง / นางสาว / ผศ.ดร. …) and position
   (ตำแหน่ง), and whether to print the signing date.
3. Write SPEC.json in the claim's folder (not in the plugin), with `"total"` set to the total the user expects:
   `check` then catches a typing slip. Run `check`; fix every problem with the user.
4. `fill … --pdf --png`. Look at the PNG: every item on its own row, nothing cut off at the column edge, the total
   and the words right. The script refuses (exit 1) a PDF that is not exactly one page. A `warnings` entry about a long description means: shorten the text with the
   user and fill again.
5. Give the user the PDF to print and sign (and the .xlsx if the finance office wants the file), and tell them
   what to attach behind it: whatever evidence exists (a booking, an e-wallet or bank record, a ticket, a
   photo of an incomplete receipt).

## Where it is used

- Travel in Thailand (ไปราชการ, `thai-memo` `permission-to-work.md` option 1): taxis and other fares without a
  receipt → บ.6-2.
- Overseas trips (`thai-memo` `overseas-travel.md`): local transport, tips, ticket machines, receipts without the
  payer's name → 34-15.
- Project and academic-service spending (`project-manager`, `uniserv-project`), and payments made through
  `pay-sheet` when the payee cannot issue a receipt: the transfer slip shows the payment, the certificate covers
  the missing receipt.

The templates are in `templates/finance/`; `templates/finance/README.md` records where they came from.
