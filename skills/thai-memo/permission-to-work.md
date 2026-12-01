# ขออนุญาตไปปฏิบัติงาน (permission to work off-site, in Thailand): the Faculty of Engineering form

Use this when a staff member asks the คณบดี for permission to attend a seminar, workshop, training or
meeting **inside Thailand** (สัมมนา, อบรม, ประชุม at another venue). For a trip abroad use
`overseas-travel.md` instead. Recorded from two signed faculty memos (Civil Eng. and Electrical Eng.,
November 2569) that went through e-Signature and were approved.

It is a separate step from e-Leave: the ไปราชการ request in e-Leave records the absence, while this memo
is what the faculty approves (and, under option 1, what commits the expense). Do both.

## Fields

| Field | Value |
|---|---|
| ส่วนงาน | `คณะวิศวกรรมศาสตร์ ภาควิชา…` and the department phone |
| ที่ | `อว 8116.<dept>/` — department number book; often written by hand |
| เรื่อง | `ขออนุญาตไปปฏิบัติงาน` |
| เรียน | `คณบดีคณะวิศวกรรมศาสตร์` |
| Urgency | one sample was marked ด่วนที่สุด because the event was the next day; leave it off otherwise |

## Body, in order

1. **The request**, one paragraph, following the printed form:
   `ด้วยข้าพเจ้า <ชื่อ> สังกัด ภาควิชา… [พร้อมด้วย <ผู้ร่วมเดินทาง>] มีความประสงค์ขออนุญาตไปปฏิบัติงาน
   เกี่ยวกับ<การเข้าร่วม…/การอบรม… “ชื่องาน”> ณ <สถานที่> ในวันที่ <d เดือน พ.ศ.> เวลา <hh.mm> น.
   ถึงวันที่ <d เดือน พ.ศ.> เวลา <hh.mm> น. ซึ่งการขออนุญาตไปปฏิบัติงานในครั้งนี้มีวัตถุประสงค์เพื่อให้เกิดประโยชน์
   เกี่ยวกับ <ประโยชน์> ในการนี้จึงมีความประสงค์ขออนุญาต และขอความเห็นชอบ`
   Times are written `08.30 น.` (dot, not colon).
2. **The two options**, as two paragraphs; tick one with `/` (both samples): 
   - `(   ) 1 ขออนุญาตไปปฏิบัติงานตามวัน เวลาดังกล่าว และขอความเห็นชอบในหลักการเกี่ยวกับค่าใช้จ่ายการไปปฏิบัติงาน (กรณีเกิดประโยชน์ต่อส่วนงาน หรือมหาวิทยาลัย)`
   - `(   ) 2 ขออนุญาตไปปฏิบัติงานตามวัน เวลาดังกล่าว โดยไม่เบิกค่าใช้จ่ายการไปปฏิบัติงาน`
   **Ask the user which one.** Option 1 (claim) needs a budget table (ค่าลงทะเบียน, ที่พัก, เบี้ยเลี้ยง,
   พาหนะ, …) signed by the requester and, for a private car, the route map (Google Maps, distance
   × rate) as attachments; the head of department then states the amount in the ความเห็น line.
3. **The standard clause**, verbatim (Arabic numerals since 01.11.2569):
   `ทั้งนี้ หากภายหลังได้รับการสนับสนุนค่าใช้จ่ายในการปฏิบัติงานจากหน่วยงานอื่นจะไม่ขอเบิกค่าใช้จ่ายในการเดินทางกับคณะฯ
   และหากได้รับค่าตอบแทนจากหน่วยงานอื่น ข้าพเจ้าจะดำเนินการหักนำส่งให้มหาวิทยาลัย 10% ตามประกาศมหาวิทยาลัยบูรพา
   เรื่อง การไปปฏิบัติงานบริการวิชาการภายนอกมหาวิทยาลัย ลงวันที่ 30 เมษายน พ.ศ. 2552 และที่แก้ไขเพิ่มเติม`
4. Optionally one line naming what is attached (the samples attach without listing).
5. `จึงเรียนมาเพื่อโปรดพิจารณา`

## Signatures

The requester (name in brackets, `ตำแหน่ง`), then **ความเห็นผู้บังคับบัญชาขั้นต้น** with dotted lines for the
head of department's handwritten opinion and signature. In the JSON:

```json
"endorsers": [{"comment": "ความเห็นผู้บังคับบัญชาขั้นต้น", "name": "", "roles": ["หัวหน้าภาควิชา…"]}]
```

`comment` prints the label flush left with a dotted write-in line to the margin, plus one more dotted line.
If the requester *is* the head of department, the faculty's own approver writes in that space instead
(one sample: the head signed as requester and the dean's office annotated beneath).

## Attachments

- The invitation, or the organiser's confirmation email (export it to PDF), and the programme (กำหนดการ).
- Option 1 only: the budget table, and the route map for a private car.

The faculty's e-Signature copy carries the verification footer on every page; upload the memo and its
attachments as one PDF (see the e-Signature section of `SKILL.md`).

## After the trip

For option 1 claims, fares and other expenses with no receipt (taxi, motorcycle taxi, songthaew) go on a
ใบรับรองการจ่ายเงิน บ.6-2: the `payment-certificate` skill fills it in.

## After signing

Email the department admin (Gmail draft only) with the signed PDF and the editable .odt attached, cc the head
of department and anyone who follows it up, asking them to number it (if left blank) and route it to the
คณบดี — "ด่วน" in the subject when the event is days away. The whole sequence, from e-Leave to this email,
is in the `e-leave` skill under "ไปราชการ also needs a faculty memo".

`examples/permission_to_work_nai.json` is a worked memo.
