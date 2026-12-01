# Finance forms

The finance office's own Excel forms, used by the `payment-certificate` skill (`scripts/pay_cert.py`). Added
01.12.2026 from the copies Nayot was given.

| File | Original name | Form |
|---|---|---|
| `ใบรับรองการจ่ายเงิน-บ6-2-ในประเทศ.xlsx` | `32-6-2.xlsx` | บ.๖-๒ ใบรับรองการจ่ายเงิน: expense in Thailand, receipt cannot be obtained from the payee |
| `ใบรับรองการจ่ายเงิน-34-15-ต่างประเทศ.xlsx` | `34-15.xlsx` | ใบรับรองการจ่ายเงิน: payment abroad, no receipt by local law or custom, or a receipt not meeting ข้อ ๑๒ of ระเบียบมหาวิทยาลัยบูรพาว่าด้วยการจ่ายเงินและวิธีการจ่ายเงิน |

Each file is the original with one change: the author fields of its document properties (`docProps/core.xml`,
creator and last modified by) are blank, because this repository is public. Every other part, including the
sheet, styles and logo, is byte-identical to the original. When the finance office issues a new version, replace
the file the same way and check that `pay_cert.py`'s cell map (`FORMS`) still matches its rows, then run
`python3 scripts/pay_cert_test.py`.
