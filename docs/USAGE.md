# คู่มือใช้งาน ModelMate แบบละเอียด

[← กลับหน้าแรก](../README.md)

เอกสารนี้เก็บรายละเอียดคำสั่งและข้อจำกัดของแต่ละเส้นทาง ส่วนประวัติหลักฐาน
และ source hashes ให้ยึด [VERIFICATION.md](VERIFICATION.md) เป็นหลัก

`sr` เป็นเป้าหมาย CLI ที่ช่วยเลือกโมเดล ระดับการคิด และขั้นตอนทำงาน
สำหรับงานโค้ด วิเคราะห์ วางแผน และเอกสาร ผ่าน ChatGPT/Codex subscription

**สถานะ: มี manual live chat แบบทดลอง; auto routing/workflow ยังไม่เชื่อมครบ**

## เริ่มใช้งาน

ติดตั้ง runtime ไฟล์เดียวเป็นคำสั่ง `sr`: [คู่มือติดตั้ง/อัปเดต/ถอนติดตั้ง](INSTALL.md)

ต้องมี Python 3.9+ และ Codex CLI (ตรวจ protocol กับ 0.169.0)
ใช้ Python standard library ไม่ต้องติดตั้ง `openai` หรือ Python dependency เพิ่ม
เข้าสู่ระบบด้วย ChatGPT ผ่าน `codex login` หากยังไม่ได้ล็อกอิน

ตรวจบัญชี โมเดล และ quota จาก Terminal ปกติก่อน:

```bash
python3 modelmate.py --doctor
```

คำสั่งนี้ไม่เรียก inference ข้อมูล `null` หมายถึงไม่ทราบ
Exit 0 หมายถึงอ่านสำเร็จ ไม่ใช่รับประกันว่าเริ่มงานได้
การเปิด App Server อาจเขียน runtime state ของ Codex ตามปกติ
สภาพแวดล้อมพัฒนาแบบ sandbox อาจเชื่อมต่อไม่ได้ แม้ Terminal ปกติใช้งานได้
อย่าสรุปสาเหตุจากข้อผิดพลาด initialize เพียงอย่างเดียว

## แชตกับโมเดลจริง (ทดลอง)

เลือก model ID และ effort ที่บัญชีแสดงในผล doctor:

```bash
python3 modelmate.py --live --model gpt-6.1-sol --effort low
python3 modelmate.py --live --model gpt-6-astra --effort medium "ช่วยวิเคราะห์โจทย์นี้"
python3 modelmate.py --live --model gpt-6-luna --effort low
python3 modelmate.py --live --model gpt-6.1-terra --effort low
```

**--live ใช้ quota subscription จริง** อ่านบัญชี/catalog/quota ใหม่ก่อนเริ่ม turn
หากอ่านไม่ได้ หมด quota ข้อมูลเก่า หรือบัญชีเปลี่ยน จะไม่เริ่ม turn ใหม่
ไม่ fallback ไป API key ไม่ซื้อเครดิตหรือเปลี่ยน Automatic reload
Preflight ไม่ใช่การจอง quota หรือ hard spending cap ของบริการ

โปรแกรมใช้ thread เดิมคุยต่อและส่งข้อความเพิ่มระหว่างตอบได้
เลือกโมเดลผ่าน manual selection หรือ explicit workflow role bindings
ตัด decision model/classifier แยกออกจากขอบเขตตามผู้ใช้ยืนยัน 2026-11-18
ไม่มีการเรียกโมเดลเพิ่มเพื่อเลือกโมเดลเริ่มต้น; auto routing จาก prompt ยังไม่เปิด

แกนบันทึก, native transport และ CLI ทดลองของ recheck มี offline tests แล้ว:
จองรอบแบบ durable แยกจาก work attempt, จำกัดรอบและไม่ replay ผลที่ยังไม่ทราบ
ค่าเริ่มต้นยังไม่เปิด tool-check resume; รุ่นทดลองต้องระบุ `--experimental-rechecks`
กับ `--resume-workflow`, command bindings และ `--execute-workflow`
`/recheck STEP.CHECK` แสดงคำสั่ง/โมเดล แล้ว `/confirm-recheck TOKEN` ใช้โควตาเพิ่ม
หนึ่ง verification turn Native threads ถูกเก็บไว้; recheck outcomes ที่ยังไม่ทราบ
ยังต้องหยุดและเก็บ metadata ไว้เพื่อ recovery/การลบแบบ scoped ตามหัวข้อด้านล่าง
ดู [ข้อกำหนด native recheck](NATIVE_RECHECK.md) สำหรับขอบเขตที่เหลือ
ไม่เปิด effort ultra ที่มี automatic delegation
การส่ง model ID เป็นการร้องขอโมเดล ไม่ใช่ execution telemetry ที่ยืนยัน actual dispatch

## สิทธิ์ที่ใช้ใน live chat

ผู้ใช้เลือกพฤติกรรม Codex เมื่อ 2026-11-17:

- ค่าเริ่มต้น **read-only + on-request** คำสั่งที่ sandbox อนุญาตทำเองได้โดยไม่ถามทุกครั้ง
- คำขอขยายสิทธิ์ที่ Codex ส่งมาจะให้อนุมัติเป็นรายครั้ง
- แสดง exact command/cwd หรือ patch preview ก่อน `/approve TOKEN`
- `/decline TOKEN` ปฏิเสธ; `/pause TOKEN` ปฏิเสธและขอหยุด turn
- ไม่ใช้ acceptForSession และไม่เปิด workspace-write/full-access อัตโนมัติ
- ไม่มี patch preview, คำขอซ้อน หรือคำขอที่ยังไม่รองรับ จะปฏิเสธ/หยุด
- คง managed restrictions; ไม่อ้างว่า native readable roots จำกัดเฉพาะโปรเจกต์

ถ้า server เสนอ `cancel` แทน `decline` สำหรับคำสั่ง การปฏิเสธจะใช้ `cancel`
และหยุด turn ด้วย โดย preview จะแสดง `denialDecision` ก่อนตอบ token
ถ้าเสนอทั้งสองแบบจะใช้ `decline` การปฏิเสธยังบันทึกเป็น declined ไม่ใช่การอนุมัติ
พฤติกรรมนี้ใช้กับ manual chat และ experimental workflow approval; ไม่รันงานซ้ำเอง

ปิด hosted web search, apps/plugins และ agents ผ่าน config ของเส้นทาง live
แต่ยังไม่อ้างว่าเป็น universal no-tools isolation; native local tools ยังมีได้
project/user Codex configuration และ managed policy ยังมีผล
อ่านสถานะหลักฐานใน [PERMISSIONS.md](PERMISSIONS.md)

## คำสั่งแชต

| คำสั่ง | สถานะปัจจุบัน |
| --- | --- |
| `/help`, `/status` | แสดงคำสั่งและสถานะล่าสุด; quota ที่แสดงอาจเป็น snapshot เก่า |
| `/model` | แสดง catalog และโมเดลที่เลือก |
| `/model ID [EFFORT]` | เลือกอย่างชัดเจนสำหรับงานถัดไปเมื่อไม่มีงาน active |
| `/approve TOKEN`, `/decline TOKEN`, `/pause TOKEN` | ตอบคำขอขยายสิทธิ์ครั้งเดียว |
| `/cancel`, Ctrl+C | ขอหยุดและรอ confirmation ไม่ถือว่า RPC acknowledgement แปลว่าหยุดแล้ว |
| `/exit`, EOF | ขอหยุดถ้ามีงาน active แล้วออก |
| `/mode` | สามโหมดมี policy ออฟไลน์; live ยังเป็น manual selection |
| `/permissions` | แสดง read_only; ยังไม่เปลี่ยน profile ทั้ง session |
| `/sessions` | แสดง session metadata ของโปรเจกต์ปัจจุบันใน live chat |
| `/sessions ID` | เปิด session เดิมเมื่อไม่มี turn/RPC ที่ค้างอยู่ |
| `/delete [ID]`, `/confirm-delete TOKEN` | แสดงขอบเขตแล้วลบ Codex thread/subtree และ metadata หลังยืนยัน |
| `/acknowledge TOKEN` | ยอมรับว่า outcome เดิมยังไม่ทราบ หลังตรวจไฟล์/process แล้ว; อนุญาตเฉพาะข้อความใหม่ |

**มี autosave/resume สำหรับ manual live chat และผ่านการทดสอบสดเส้นทางปกติแล้ว**
ใช้ thread แบบบันทึกลง Codex และเก็บ metadata ในเครื่องอัตโนมัติ
ผลสดครอบคลุม reconnect/recall/delete ในโปรเจกต์สังเคราะห์; ยังไม่ครอบคลุม crash recovery
หากขาดการเชื่อมต่อหรือหยุดไม่ได้ ผลของคำสั่งอาจไม่ทราบ
ไม่ retry หรือ replay คำสั่งให้อัตโนมัติ การอนุมัติให้เขียนอาจเปลี่ยนไฟล์จริง

เมื่อรันโดยไม่มี --live จะเปิด shell ออฟไลน์โดยไม่เปิด Codex/inference:

```bash
python3 modelmate.py
python3 modelmate.py --help
```

## ชุดตรวจ

```bash
python3 -m unittest discover -s tests -v
python3 -m py_compile modelmate.py doctor.py verify.py probe_policy.py
```

Default tests ใช้ JSONL subprocess/fake controller ไม่ใช้ quota จริง
ตัวเชื่อม live chat มีทั้งผลจำลองและผลสดเฉพาะเส้นทางที่บันทึกใน VERIFICATION.md
ผลตรวจสดที่ได้รับแล้วครอบคลุม account/catalog/quota, synthetic context recall,
การปฏิเสธ scratch command/patch และการรัน printf ตาม native policy

ตรวจเส้นทาง standalone command โดย **ไม่เรียกโมเดล** (เป็น diagnostic แยกจาก runtime):

```bash
python3 probe_policy.py --run
```

สร้าง config/rules สังเคราะห์ในโฟลเดอร์ชั่วคราว ตรวจ rule decisions และลอง native
`printf` ไม่เกินสองคำสั่ง ไม่แก้ config จริง ไม่เปิด tool recheck ให้เอง
Exit `1` หมายถึงคำสั่งใน deny fixture ยังรันได้; `2` หมายถึงยังยืนยันไม่ได้
ไม่มีผลจาก probe นี้ที่รับรอง permission parity อ่านขอบเขตใน
[ผลตรวจ standalone policy probe](VERIFICATION.md#p03--no-inference-standalone-policy-probe-2026-11-18)

คำสั่งต่อไปนี้ **ใช้ quota จริง** เลือกรันเฉพาะกรณีที่ต้องตรวจ:

```bash
python3 verify.py --run-live --models gpt-6.1-sol gpt-6-astra
python3 verify.py --run-live --probe-read-approval gpt-6.1-sol
python3 verify.py --run-live --probe-sessions gpt-6.1-sol
```

`--probe-sessions` ใช้สอง turn ที่ effort low และเปิด App Server ใหม่ระหว่าง turn
เพื่อทดสอบบริบทหลัง reconnect ตรวจผ่าน runtime autosave/resume/delete จริง
สร้างโปรเจกต์และ state แยกในโฟลเดอร์ชั่วคราว ใช้เฉพาะรหัสสังเคราะห์
ยืนยันลบอัตโนมัติเฉพาะ thread ที่ตัวตรวจสร้าง เมื่อ preview มี thread เดียวตรงกัน
หากพบ descendants จะไม่ยืนยันลบ ตรวจ sentinel ก่อน/หลังลบ และตรวจประวัติ
ทั้ง active/archived listings หากผ่านจะล้าง scratch; หากผิดพลาดจะเก็บไว้พร้อมบอก path
ไม่มีการยืนยัน tool approval: ถ้าพบเครื่องมือจะไม่ถือว่าผ่านและขอหยุด turn
native sandbox อาจให้บางคำสั่งรันได้เองก่อนตรวจพบ จึงไม่อ้างว่าเป็น no-tools isolation
รายงาน JSON ไม่มี prompt/รหัส/บัญชี/thread ID/path และมี SHA-256 ของ runtime/verifier
เพื่อระบุรุ่นที่ตรวจ ไม่ยืนยัน actual model dispatch หรือการลบข้อมูลทั้งหมดฝั่งบริการ
ถ้าไม่ใส่ `--run-live` จะโชว์ help โดยไม่เปิด Codex

Read probe คืน `executed_without_approval` ได้ตาม native policy ที่ผู้ใช้เลือก
เป็นข้อมูลเกี่ยวกับพฤติกรรม ไม่ใช่ข้อรับประกันทุกเส้นทาง
Harness ยังคืน exit 1 สำหรับผลนี้เพื่อแยกจาก denial-scenario success
รายงานแยก requested model, observed thread settings และ actual dispatch ที่ยังไม่ทราบ
ไม่ commit raw account report, credentials, prompts หรือ local session logs

ตรวจ tool recheck ข้าม reconnect แบบสังเคราะห์ **เลือกคำสั่งนี้คำสั่งเดียว**:

```bash
python3 verify.py --run-live --probe-rechecks gpt-6.1-sol
```

ใช้ไม่เกินสอง model turns: สร้างหลักฐานคำสั่งใน scratch, reconnect, ตรวจ stale/consent
gate แล้วตรวจซ้ำผ่าน native thread แยก ไม่มี retry อัตโนมัติ รายงาน source hashes
และผลที่สังเกตได้ โดยไม่ใช้ข้อความโมเดลเป็นหลักฐาน และไม่ยืนยัน actual model dispatch
Scratch และ native threads ถูกเก็บไว้ ตรวจ directory ที่แสดงบน stderr ได้
Recovery รองรับเฉพาะ recheck ที่บันทึก native thread/turn ID ครบ; การลบ native threads แบบ scoped ยังไม่รองรับ

## เอกสารโครงการ

- [Design](DESIGN.md)
- [Master plan และใบงาน](MASTER_PLAN.md)
- [ผลตรวจและข้อจำกัด](VERIFICATION.md)
- [กติกาสำหรับ agent ที่พัฒนาโครงการ](../AGENTS.md)

ยังไม่รองรับผู้ให้บริการอื่น งานขนานหลาย agent หรือ web UI
การประหยัด quota และคุณภาพ routing ยังต้องประเมินกับงานจริง ไม่มี benchmark รับรอง

มี `WorkflowController` สำหรับทดสอบลำดับขั้น/ผลตรวจ/งบแก้ไขแบบออฟไลน์แล้ว
ผูกกับ `SessionStore.workflow(...)` เพื่อบันทึกแต่ละ transition และคืนสถานะข้าม process ได้
มี Workflow UI แบบ host-injected ผ่าน `run_chat(..., workflow=controller, workflow_action=host)` แล้ว
มี experimental explicit-plan CLI ตามหัวข้อด้านล่าง; default ยังเดินงานด้วยคำสั่งผู้ใช้
มีผลสดเฉพาะ happy paths ที่บันทึกใน VERIFICATION.md
รายละเอียดสัญญา trusted host callbacks และข้อจำกัดอยู่ใน [ผลตรวจ P10](VERIFICATION.md)

เมื่อ host ผูก workflow เข้า shell จะมี `/workflow`, `/status`, `/next`, `/check`, `/mode`
และคำตอบตาม token เช่น `/approve`, `/decline`, `/continue`, `/revise`, `/pause`
มี `/revise-step FILE` สำหรับปรับขั้นปัจจุบันเมื่อไม่มี active attempt ตามรายละเอียดด้านล่าง
แสดงแผน โมเดลที่เสนอ ขั้นปัจจุบัน จำนวนรอบ ผลตรวจ และจำนวนหลักฐานของแต่ละเกณฑ์
`/approve TOKEN` บันทึกการอนุมัติ ส่วน `/next` ส่งคำขอไปยัง trusted host เพื่อตรวจ quota/catalog/model gates
ถ้าไม่มี host จะไม่ใช้ attempt slot หรือส่งงานใด ๆ `/cancel` และ `/exit` ขณะ active
จะขอหยุดและรอ controller terminal event; ยืนยันไม่ได้ภายใน deadline จะออกโดยระบุ outcome unknown
UI ไม่รับคำยืนยันผลตรวจจากข้อความโมเดล และไม่ให้ model approval แทน tool approval
คำสั่งเหล่านี้ใช้กับ workflow shell แยกจาก manual chat / `--live`
host integration มี offline tests และผลสดเฉพาะเส้นทางใน VERIFICATION.md

มี `WorkflowHost` สำหรับเชื่อม controller กับ transport callbacks ที่เชื่อถือได้แล้ว
host ต้องส่ง preflight ใหม่ และคืน thread/turn binding ก่อนส่ง protocol events เข้ามา
ลงทะเบียน check ด้วย command/cwd ที่ host ตรวจไว้ก่อน attempt; adapter จะรับผลเฉพาะ
item ที่มี start/completion ตรงกัน ผลจากคำสั่งอื่นหรือข้อความว่า “tests passed” ไม่ผ่านเป็นหลักฐาน
ใช้ `/check` ประเมินผลหลัง terminal event; ยังต้องมี host ยืนยัน coverage ของเกณฑ์ก่อน DONE
`executor_stream` ของ `run_chat` แยกจากข้อความโมเดลและ UI events และรับได้เฉพาะเมื่อผูก WorkflowHost
มี experimental native transport สำหรับ host API แต่ไม่มี command runner แยก และยังไม่รับ tool approval ใน workflow
producer ที่เชื่อถือได้ต้องบังคับ sandbox/approval policy แยกต่างหาก; การลงทะเบียน check ไม่อนุมัติคำสั่ง
timeout/disconnect ไม่ retry; binding/check registrations ไม่ถูก restore โดยเดา ต้องตรวจ native state ใหม่


## Session และการกลับมาทำต่อ (P11/P12)

เมื่อเปิด `--live` จะแสดง Session ID ใช้ `/sessions` เพื่อดูรายการ หรือเปิดใหม่ด้วย:

```bash
python3 modelmate.py --live --model gpt-6.1-sol --effort low --resume SESSION_ID
```

ต้องอยู่ในโปรเจกต์เดิม ใช้บัญชีเดิม และเลือก model/effort อย่างชัดเจนอีกครั้ง
ตรวจ account/catalog/quota ใหม่ และขอ read-only + on-request เสมอ ไม่คืน approval grants
การเปิด session ไม่ส่ง prompt หรือ replay งานเดิม การส่งข้อความใหม่ยังผ่าน quota preflight
เมื่อ quota หมดแต่ยังอ่านสถานะบัญชีได้ เปิดแชตเพื่อจัดการ/ลบ session ได้โดยไม่เริ่ม inference
`/sessions ID` ใช้เปลี่ยน session ระหว่างแชตเมื่อ backend ว่าง

หาก checkpoint ค้าง RUNNING/รอ tool approval จะตรวจสถานะ thread และ turn ล่าสุด
ถ้า backend ยัง active หรือข้อมูลไม่ครบ จะไม่ resume ถ้าจบแล้วแต่ผลเครื่องมือยังไม่ทราบ
จะพักและขอ `/acknowledge TOKEN` หลังผู้ใช้ตรวจไฟล์/process ใน Codex เอง
การยอมรับนี้อนุญาตให้ส่งข้อความใหม่ ไม่รับรองผลเดิมหรือทำให้เกณฑ์งานผ่าน
Ctrl+C หรือ `/exit` ระหว่างทำงานต้องรอ terminal event; RPC interrupt ack ไม่พอ

ใช้ `/delete ID` (หรือ `/delete` สำหรับ session ปัจจุบัน) เพื่อดูชื่อและรายการ
thread/descendants ก่อน `/confirm-delete TOKEN` ยืนยันครั้งเดียว
ตรวจขอบเขตซ้ำก่อนลบ หากเปลี่ยนต้องขอ preview ใหม่ ไม่ลบหรือย้อนแก้ไฟล์งาน
ลบ session ปัจจุบันสำเร็จแล้วจะออกจากแชต หาก remote deletion ล้มเหลว/ไม่ทราบผล
จะเก็บ metadata และบล็อกการส่งงานใน session นั้นเพื่อไม่ใช้ thread ที่อาจถูกลบแล้ว
หากยืนยัน remote deletion ได้แล้วแต่ลบ metadata ไม่สำเร็จ ให้ `/delete ID` อีกครั้ง
จะเก็บกวาดเฉพาะ metadata โดยไม่ส่ง remote delete ซ้ำ
หลังเปิดโปรแกรมใหม่ ใช้ live chat ใหม่แล้ว `/delete ID` จัดการรายการที่ลบค้างได้

สำหรับ manual chat หรือ workflow ที่บันทึกไว้ รันจากโปรเจกต์เดิม:

```bash
python3 modelmate.py --delete-session SESSION_ID
```

คำสั่งนี้ใช้ App Server อ่านข้อมูลโดยไม่เปิดแชตหรือเริ่ม model turn
สำหรับ workflow ที่มี rechecks รายการ preview แสดง work thread, native recheck
threads ที่ผูกใน ledger และ descendants ของแต่ละ root รวม archived threads
พิมพ์ `DELETE TOKEN` ตามที่แสดงแล้วกด Enter หรือใช้ `CANCEL` เพื่อยกเลิก
หากพบ thread ที่ active, ต่างโปรเจกต์, มี session อื่นถือ binding เดียวกัน
หรือ binding ไม่ครบ ระบบจะพักก่อนลบ สำหรับ recheck ที่กำลังทำงานและมี binding ครบ
ใช้การยกเลิกใน session ที่เริ่ม recheck หากยังเปิดอยู่ การยืนยัน `STOP` ผ่าน
App Server แยกยังมีข้อจำกัดตามหัวข้อกู้สถานะด้านล่าง

โปรแกรมบันทึกผลตอบรับแยกแต่ละ root และลบ metadata เมื่อทุก root ได้รับการยืนยัน
หากขอบเขตเปลี่ยนหลังลบได้บางส่วน ให้ขอ preview ใหม่สำหรับส่วนที่เหลือ
หากผล RPC ลบ recheck หรือ work root ใน workflow ดังกล่าวไม่ชัดเจน
ระบบจะเก็บ checkpoint และให้ตรวจสถานะใน Codex ก่อนดำเนินการต่อ

ข้อจำกัด: scan ขอบเขตลบแบบมีเพดาน รวม archived subagents; หากอ่านไม่ครบจะไม่ลบ
หาก descendant มี ModelMate metadata แยก ต้องลบ descendant นั้นก่อน
protocol ไม่มี delete แบบล็อกตาม scope ที่ preview จึงไม่รับประกันกรณี client อื่น
เปลี่ยน subtree พร้อมกัน หากขาดการเชื่อมต่อหลัง remote delete แต่ก่อนบันทึก receipt
อาจเหลือ metadata ที่ต้องตรวจใน Codex เอง; ไม่ตีความ missing thread ว่าลบสำเร็จ
ไม่รับรองการลบข้อมูลทั้งหมดฝั่งบริการ

เก็บใต้ `$XDG_STATE_HOME/modelmate` หรือ
`~/.local/state/modelmate` แยกโปรเจกต์ด้วย SHA-256 ของ canonical real path
ใช้ session ID ที่ controller สร้าง ไม่ใช้ชื่อจากโมเดลเป็น filename
schema v2 เพิ่ม account fingerprint, turn ID และ deletion state จาก v1
ยังอ่าน v1 ได้ แต่ไม่ resume/delete thread ที่ไม่เคยผูกบัญชี และไม่อัปเกรดโดยเดาบัญชี
เก็บเป้าหมายจากข้อความแรกสูงสุด 4,096 ตัวอักษร ชื่อจาก 80 ตัวแรก เกณฑ์ ขั้นงาน
จำนวนรอบแก้ สถานะ สรุปของ controller และ Codex thread ID
ไม่มีสำเนา transcript, credentials หรือ approval grants
metadata เป้าหมาย/สรุปอาจมีข้อมูลส่วนตัว จึงใช้ directory 0700 และไฟล์ 0600
ไม่มีการเข้ารหัสหรือ cloud sync

Storage API รองรับ create/read/list และ `with store.edit(id)` เพื่อถือ exclusive
writer lock ตลอด context พร้อม atomic save ตอนออกตามปกติ
เรียก `store.save(record)` ภายใน context เพื่อ checkpoint ระหว่างงานได้
Live chat ถือ lock ตลอดเวลาที่เปิด session; process ที่สองเปิดเขียน session เดียวกันไม่ได้
Exception ก่อน save จะไม่เขียนข้อมูลค้าง
symlink path ของโปรเจกต์เดียวกันใช้ identity เดียวกัน แต่ state-file symlink ถูกปฏิเสธ
ไฟล์ JSON เสียหรือ schema รุ่นที่ไม่รู้จักจะไม่ถูกเขียนทับ
ค่า permission profile ที่บันทึกเป็น metadata ไม่ใช่สิทธิ์อนุมัติให้กลับมาทำงานเอง
มี persistence API ของ workflow/correction controller แล้ว แต่ยังไม่เชื่อม UI หรือ execution
session ที่ผูก workflow ใช้ schema v3 และ manual `--resume` จะปฏิเสธ เพื่อไม่ข้าม controller
P10/P12 ทั้งใบงานยังไม่ถือว่าเสร็จ

สำหรับ host integration: `SessionStore.workflow` ถือ lock ตลอด context และบันทึกก่อนคืน
dispatch descriptor/ผล transition หากเขียนดิสก์ไม่สำเร็จจะ raise และไม่คืน descriptor ให้ส่งงาน
เมื่อออกจาก context controller นั้นใช้ต่อไม่ได้ ต้อง restore ใหม่
เก็บ step IDs, attempts/cycles, ledger และหลักฐาน แต่ไม่เก็บ approval grants/tokens หรือ raw account ID
อ่าน schema v1/v2 เดิมได้ตามปกติ และไม่อัปเกรดจนกว่าจะผูก workflow อย่างชัดเจน
การ restore ต้องมี quota/account/catalog snapshot ใหม่และตรวจ baseline ที่ยังรองรับ
งานที่กำลังรันจะพักเป็น outcome_unknown; งาน DONE เดิมคืนเป็น UNVERIFIED
host ต้องตรวจ native thread/process/files และหลักฐานปัจจุบันก่อนยืนยันผลหรือทำต่อ
checkpoint เต็มไฟล์จำกัด 1 MiB และ ledger 4,096 events; เกินเพดานจะไม่บันทึกทับหรือตัดประวัติทิ้ง

ดูข้อมูลที่บันทึกไว้ของโปรเจกต์ปัจจุบันโดยไม่เปิด Codex หรือล็อกอิน:

```bash
python3 modelmate.py --sessions
python3 modelmate.py --show-workflow SESSION_ID
```

`--show-workflow` ใช้กับ session ที่มี workflow checkpoint เท่านั้น แสดงขั้นงาน
จำนวน attempt และผลตรวจที่บันทึกไว้ ไม่ resume ไม่คืน approval และไม่สร้าง
state directory หรือ lock เพิ่ม สถานะ `DONE` เป็นผลเก่าใน checkpoint ไม่ใช่
การตรวจไฟล์หรือ backend ปัจจุบัน คำสั่งอ่านข้อมูลไม่ใช้โควตาโมเดล

เมื่อ restore workflow ผลตรวจเดิมเป็น `stale` จน trusted host ตรวจหลักฐานปัจจุบัน
แล้วเรียก `revalidate_check(evidence_id, origin=..., exit_code=..., reference=..., finding=...)`
ให้ครบก่อนประเมิน attempt หรือจบงาน การยืนยัน terminal status อย่างเดียวไม่ยืนยันผลตรวจ
ผลใหม่ต้องทราบและตรงกับผลเดิม มิฉะนั้นคง unverified เพื่อให้ host จัดการต่ออย่างชัดเจน
การยืนยันนี้ไม่ถูกเก็บข้าม restore และไม่สั่งรันคำสั่งหรือโมเดลซ้ำเอง

### Experimental native workflow transport

`NativeWorkflowConnection` เชื่อม explicit `WorkflowController` กับ Codex App Server
และ `run_chat(..., workflow=controller, workflow_action=host, backend=connection)`
โดย `connection.connect(controller, cwd, role_policy)` คืน host สำหรับลงทะเบียน checks
ใช้ native read-only/on-request และ model/effort override ราย turn; host API ที่ไม่ส่ง store ยังเป็น ephemeral แต่ explicit CLI ใหม่ใช้ durable thread
ตัว transport ตรวจ subscription/catalog/quota ก่อนส่งงาน และยืนยัน sandbox จาก thread/start
คำขอ tool approval จะถูก decline และพัก; ไม่ยกระดับสิทธิ์ ไม่เปิด classifier/auto routing

มี explicit-plan CLI แบบ opt-in และ experimental durable resume สำหรับ manual/rubric/source ตามหัวข้อด้านล่าง
caller ต้องปิด connection ใน `finally` และถือ timeout/start failure ว่า outcome unknown
ไม่เรียก dispatch ซ้ำเอง การเรียก native host API จริงใช้โควตา; tests ใช้ fake server เท่านั้น
การตั้ง model/effort เป็นเพียงค่าที่ร้องขอ ไม่ใช่หลักฐาน backend dispatch

Native workflow แสดงข้อความจาก `agentMessage` ที่ completed และตรง thread/turn
ปัจจุบันเพียงครั้งเดียวต่อ item ผ่าน UI ที่กรอง terminal controls ไม่พิมพ์ delta ซ้ำ
ข้อความเป็นข้อมูลแสดงผลเท่านั้น ไม่ยืนยัน checks หรือเปลี่ยนสถานะงาน และไม่ถูก
คัดลอกลง checkpoint; ข้อความจาก thread/turn อื่นหรือหลัง terminal event ถูกละทิ้ง

### ทดสอบ native workflow จริงแบบ opt-in

```bash
python3 verify.py --run-live --probe-workflow gpt-6.1-sol
```

ใช้ได้หลังติดตั้ง Codex และล็อกอิน ChatGPT; ใช้โควตา subscription สูงสุด 4 turns
ที่ effort low ไม่มี retry: จำรหัส/ถามกลับ 2 turns, ทดลองปฏิเสธการเขียน
`sentinel.txt` ในโฟลเดอร์ scratch ที่ verifier สร้าง 1 turn และ cancel 1 turn
ไม่ใช้โปรเจกต์ปัจจุบันเป็นพื้นที่ทดสอบ ไม่อนุมัติคำขอเครื่องมือหรือขยาย sandbox

ผล JSON แยก `passed`, `failed`, `unverified` พร้อม hashes ของ runtime/verifier
หากไม่เกิด approval หรือ turn จบก่อน cancel จะเป็น unverified ไม่ใช่ผ่าน
exit 0 เฉพาะทุกการตรวจผ่าน; exit 1 เมื่อมี failed/unverified อย่ารันซ้ำอัตโนมัติ
กรณีไม่ครบจะเก็บ scratch พร้อมพิมพ์ตำแหน่งทาง stderr เพื่อตรวจ ก่อนลองใหม่ให้
ตรวจสถานะ Codex เดิมด้วย เพราะ timeout ไม่ได้ยืนยันว่าหยุดแล้ว

`disconnectGuard` ทดสอบเฉพาะ local host ปฏิเสธ dispatch หลัง disconnect
ไม่ใช่หลักฐาน network-drop recovery ผลนี้ไม่พิสูจน์ทุก tool path, actual model
backend dispatch หรือการลบข้อมูลทั้งหมดฝั่งบริการ; ephemeral ไม่ใช่ delete guarantee
การผ่าน verifier ยังไม่เปิด auto routing/native workflow CLI โดยอัตโนมัติ

Verifier ตรวจคำตอบจากข้อความที่ UI เขียนจริง แยกจากแผน/status และตรวจ disconnect
จากสถานะ READY พร้อม tripwire ป้องกันการเรียกโมเดลเพิ่มแม้ guard เสีย
ผล `answerDisplay`/`disconnectGuard` จาก verifier ก่อนแก้ PR #7 ยังไม่ถือเป็น
หลักฐาน live สำหรับสองหัวข้อนี้ ต้องใช้ผลจาก verifier ที่แก้แล้วพร้อม hash ใหม่

### Explicit-plan CLI (experimental, manual steps)

Preview แผนและ model bindings แบบ offline ไม่เปิด backend หรือสร้าง session:

```bash
python3 modelmate.py --workflow examples/explain-lists.json --role-model standard=gpt-6.1-sol
```

เริ่มแบบ opt-in โดยใช้โควตาเมื่อสั่ง `/next`:

```bash
python3 modelmate.py --workflow examples/explain-lists.json --role-model standard=gpt-6.1-sol --execute-workflow
```

อ่านแผนแล้วพิมพ์ `START` เพื่อยืนยัน จากนั้นใช้คำสั่งตามลำดับ:

```text
/next
/verify 1 pass
/check
/finish 1=1.1
/exit
```

รอคำตอบและ terminal event ก่อน `/verify` ตรวจคำตอบเองก่อนระบุ `pass`
`/verify` รับเฉพาะ manual/rubric checks; ค่าที่รับคือ pass/fail/unknown
สำหรับ check ชนิด `source` ต้องตรวจว่า URL รองรับ claim จริงก่อนบันทึก:

```text
/verify-source 1 pass https://example.org/report "Checked claim and why this source supports it"
/check
```

คำสั่งนี้บันทึกคำตัดสินของผู้ใช้ ไม่เปิด URL ไม่ค้นเว็บ และไม่ตรวจ claim แทนผู้ใช้
ต้องมี HTTP(S) URL และ finding ที่ไม่ว่าง; การมี URL อย่างเดียวไม่ใช่หลักฐานว่า claim ถูกต้อง
URL และ finding ถูกเก็บใน local checkpoint จึงไม่ควรใส่ credential หรือข้อมูลลับ
ใช้ `fail` เมื่อแหล่งข้อมูลไม่รองรับ และ `unknown` เมื่อยังตรวจไม่ได้
ตัวอย่าง public diagnostic ที่แยก claim ถูก/ผิดอยู่ใน `examples/source-checks.json`;
ดูขั้นตอนตรวจด้วยผู้ใช้ใน [VERIFICATION.md](VERIFICATION.md#prepared-independent-source-check-workflow--2026-12-03)
ตัวอย่างนี้ไม่ใช่ automated fact checking หรือชุดประเมินคุณภาพทั่วไป
คำตอบของโมเดลไม่เรียกคำสั่งนี้เอง และใช้คำสั่งนี้แทน test/lint exit code ไม่ได้

เมื่อ Codex ยืนยันว่า turn จบ โปรแกรมบันทึกผล test/lint ที่ตรวจว่าตรงกับคำสั่ง
และ cwd ที่ลงทะเบียนไว้ลง checkpoint พร้อมสถานะ CHECKING ทันที
จึงยังเปิดดูหลักฐานเดิมได้หากออกก่อนกด `/check` ส่วนหลักฐานจาก session เดิม
ยังต้องตรวจใหม่ตามกฎของ resume
เมื่อหน้าจอขออนุมัติโมเดล ใช้ `/approve TOKEN --next` เพื่ออนุมัติและขอเริ่มขั้น
ปัจจุบันในคำสั่งเดียว ระบบตรวจโควตาและ catalog ใหม่ก่อนส่ง turn
ส่วน `/approve TOKEN` เพียงอย่างเดียวจะบันทึกการอนุมัติและรอ `/next`
หมายเลข check เริ่มที่ 1 ในขั้นปัจจุบัน ใช้ `/check` เพื่อประเมินและไปขั้นถัดไป
หาก fail จะใช้ correction budget เดิม; unknown/missing ไม่ถือว่าผ่าน
`1.1` หมายถึงขั้น 1 check 1 ตาม `ref` ที่แสดง ใช้ได้หลัง `/check` ยอมรับขั้นนั้นแล้ว
`/finish` ต้องระบุหลักฐานสำหรับทุกเกณฑ์ เช่น `/finish 1=1.1 2=2.1,2.2`
เลือกเฉพาะหลักฐานที่รองรับเกณฑ์จริง UUID เดิมยังใช้ได้ แต่ไม่ต้องคัดลอกแล้ว
ไม่อนุญาตให้โมเดลจบงานเอง
การออกจาก CLI สำเร็จไม่ได้แปลว่างานผ่านเกณฑ์ ต้องดูสถานะ DONE แยกต่างหาก

เพิ่ม `--suggest-models` ตอนเปิดแผนใหม่เพื่อให้ controller เสนอ role และ effort
จาก risk และ checks ที่ระบุไว้ในแผน โดยไม่เรียกโมเดลเพิ่ม
ขั้น implement ความเสี่ยงปกติที่ตรวจได้ด้วย test/lint ทุกข้อเริ่มที่ economy/low
ขั้นความเสี่ยงสูงที่ยังไม่ได้ระบุ strong ใช้ standard/medium
ขั้นอื่นเริ่มที่ standard/low และตัวเลือก strong ที่ระบุในแผนจะถูกเก็บไว้
ตรวจ preview เพื่อดูข้อเสนอและเหตุผลก่อนเปิด workflow ผลตรวจจริงเป็นตัวบอกคุณภาพ
เมื่อเริ่มงาน โปรแกรมตรวจว่า catalog รองรับตัวเลือก และใช้กฎอนุมัติของโหมดที่เลือก
Approve plan จะแสดง model และ effort ของทุกขั้นก่อนขออนุมัติ

ทุก role ที่แผนใช้รวม standard baseline ต้องมี `--role-model ROLE=MODEL`
หากจะเปลี่ยนไปใช้ role อื่นระหว่าง session ให้ระบุ binding ของ role นั้นตั้งแต่เริ่มด้วย
ใช้ `--workflow-mode auto|ask_to_escalate|approve_plan` ได้; default ask_to_escalate
โดย default นี่คือ model policy ทุกโหมดยังต้องสั่ง `/next` เอง และไม่อนุมัติ tools
Default จะ decline/pause คำขอเพิ่มสิทธิ์; opt-in approval UI อยู่ด้านล่าง read-only/on-request
ยังอนุญาตคำสั่งที่ sandbox อนุญาตให้ทำงานเองตามพฤติกรรม Codex

### สร้าง draft plan จาก prompt ด้วยโมเดลที่เลือก

```sh
sr --draft-plan new-plan.json --model MODEL "เพิ่มตัวกรองรายการในโปรเจกต์นี้"
```

คำสั่งนี้แสดงโมเดล/effort และ goal ก่อนขอ `START` เพื่อใช้หนึ่ง planning turn
เลือก effort ได้ด้วย `--effort`; ไม่เรียก classifier เพื่อเลือกโมเดลเริ่มต้น
EOF/CANCEL/บรรทัดยืนยันไม่ครบไม่เปิด backend ใช้ native read-only/on-request;
คำขอขยายสิทธิ์ถูก decline คำสั่งที่ sandbox อนุญาตยังอยู่ภายใต้นโยบาย native เดิม
ไม่ได้รับประกันว่าการบอกโมเดลไม่ใช้ tools เป็นขอบเขตความปลอดภัย

ผลต้องเป็น JSON plan เดียวที่ validator รับและ goal ตรงกับคำขอ จึงสร้างไฟล์ใหม่
mode 0600 ใน directory ที่มีอยู่แล้ว ไม่เขียนทับไฟล์เดิมหรือไฟล์ที่ถูกสร้างแข่งกัน
invalid/missing/multiple output, permission/quota unknown หรือ disconnect จะหยุด
โดยไม่ retry หรือเริ่มงานตามข้อเสนอ การได้ draft ไม่ได้แปลว่าเกณฑ์งานผ่าน
planning turn นี้เป็น ephemeral และยังไม่มี resume

ระหว่าง planning ใช้ Ctrl+C เพื่อยกเลิก ถ้าทราบ active turn แล้วจะขอ
native interrupt หนึ่งครั้ง แล้วรอ matching terminal event ไม่เกิน 5 วินาที
หลังคำขอ interrupt สำเร็จ ก่อนปิด connection; ไม่ retry และไม่ส่งต่อไป work
หากยกเลิกก่อน publish จะไม่สร้าง draft แม้รับ completed event มาแล้ว
รายงาน Planning cancellation แยก terminal status ที่สังเกตได้จาก outcome unknown
interrupt acknowledgement หรือ terminal ของ thread อื่นไม่ยืนยันว่าหยุด
หาก timeout, disconnect หรืออ่าน event ไม่สำเร็จจะรายงาน unknown ถ้า turn/start ยังไม่คืน
turn ID จะส่ง interrupt แบบเจาะจงไม่ได้และผลอาจไม่ทราบ ไฟล์ที่ publish
สำเร็จก่อน Ctrl+C ยังคงอยู่ `CANCEL` ใช้ที่คำถามยืนยันก่อน START เท่านั้น

อ่าน goal/criteria/steps/reasons ในไฟล์ก่อนใช้ `--workflow new-plan.json` พร้อม
bindings ของทุก role ที่แผนใช้ หากมี clarifications ให้ตอบผ่าน `--clarification`
ให้ครบ หรือใช้ --execute-workflow เพื่อตอบแบบ interactive ก่อน START การ execute ยังต้อง opt-in/START และผ่าน model/tool gates
ของ workflow อีกครั้ง คำสั่งนี้ยังไม่เชื่อม plain prompt ไปเป็น workflow อัตโนมัติ
รายงาน Planning metrics แสดง requested selection, usage/reroute และเวลา turn ที่สังเกตได้
แยก proposalSaved ออกจาก native terminal status เมื่อไม่มี telemetry ค่ายังคง unknown
ไม่อ่านบัญชีเพิ่มเพื่อสรุปรายงาน และไม่รวมเป็น token/quota/cost ของทั้งคำสั่ง
มีหลักฐาน fake-server/offline เท่านั้น ยังไม่ได้ทดสอบ live ด้วย quota จริง

### จาก prompt ไป draft และ workflow ในคำสั่งเดียว

```sh
sr --plan-workflow new-plan.json --model PLANNER \
  --role-model standard=WORK_MODEL "เพิ่มตัวกรองรายการในโปรเจกต์นี้"
```

START แรกอนุญาต planning turn เดียวด้วย PLANNER แล้วบันทึก draft ใหม่แบบเดียวกับ
--draft-plan จากนั้นแสดง workflow preview ค่า default ยังไม่ execute work
จึงมีค่าใช้ quota สำหรับ planning หลังยืนยัน แม้ไม่ได้ใส่ --execute-workflow
ใช้ --check-catalog ร่วมกับโหมดนี้ไม่ได้ เพื่อคงสัญญาว่า catalog-only ไม่เรียก inference

หากเพิ่ม --execute-workflow จะถาม clarification ที่ค้าง แล้วแสดง effective plan
และขอ START แยกสำหรับ execution โมเดลของงานใช้ role bindings ที่ระบุ ไม่สืบทอด
model/tool grants หรือ attempt budget จาก planning เลือก --workflow-mode ได้ตามเดิม
รวม opt-in Auto advancement; default ยังเป็น Ask to escalate และ native tool gates เดิม

ต้องระบุ standard work binding ก่อน planning และ bindings ของ role อื่นที่ draft ใช้
หาก draft ต้องการ bindings/check commands ที่ยังไม่มี จะหยุดก่อนเริ่ม work backend
ไฟล์ draft ยังอยู่ ให้ตรวจแล้วใช้ --workflow FILE ต่อได้โดยไม่ต้องสร้าง draft ซ้ำ
คำสั่งตรวจต้องเป็น user-owned --check-commands; โมเดลสร้างสิทธิ์หรือคำสั่งจาก plan ไม่ได้

ยกเลิก START แรกจะไม่มี draft ยกเลิกช่วง clarification หรือ START ที่สองจะไม่เริ่ม work
แต่เก็บ draft ที่ผ่าน validator แล้วไว้ goal ที่เปลี่ยนระหว่าง handoff จะถูกปฏิเสธ
รายงาน Plan-workflow timing แยก wall time ของ planning/workflow และเวลารวม รวมเวลารอผู้ใช้
ถ้าจบก่อน handoff ช่วง workflow เป็น null ส่วน usage และ JSONL ของ workflow
ยังวัดเฉพาะ workflow ไม่รวม planning usage และไม่สร้างยอด token/model รวมเอง
ยังเป็น experimental/offline-tested flow และ plain prompt ปกติยังไม่ใช้โหมดนี้เอง

### Experimental Auto advancement

สำหรับแผนใหม่เท่านั้น ใช้ `--workflow-mode auto --experimental-auto-advance`
เพื่อเริ่ม attempt เมื่อ controller เป็น READY โดยไม่ต้อง `/next` ซ้ำ ตัวอย่าง preview
ที่ไม่เปิด Codex หรือใช้โควตา:

```sh
sr --workflow plan.json --role-model standard=MODEL --workflow-mode auto --experimental-auto-advance
```

ระบุ bindings ของทุก role ที่แผนใช้ด้วย หากจะทดลอง live ต้องเพิ่ม
`--execute-workflow` และพิมพ์ `START` หลังอ่าน preview การยืนยันนี้อนุญาตให้เริ่ม
attempts ในแผนนี้ รวม initial + ไม่เกินสอง corrections ต่อขั้น โดยตรวจ
account/quota/catalog/model gates ใหม่ทุก attempt ไม่อนุมัติ tools แทนผู้ใช้
และไม่ขยาย read-only/on-request หาก quota/permission ไม่ทราบจะพัก

สำหรับขั้นที่ทุก check เป็น test/lint ระบบจะประเมินด้วย trusted host evidence
หลัง native ยืนยันว่าจบ attempt แล้ว ไม่ส่งคำสั่งตรวจซ้ำ เมื่อผ่านจะเริ่มขั้นถัดไป
เมื่อ fail ที่ทราบผลจะเริ่ม correction ภายใน budget เดิม ส่วน missing/unknown
จะเป็น UNVERIFIED และหยุด หากมี manual/rubric/source check แม้เพียงข้อเดียว
ยังต้องให้ผู้ใช้ตรวจและสั่ง `/check` เอง pending approval, การพัก และขั้นที่รอ
mapping เกณฑ์สำเร็จจะไม่เดินต่อเอง หากไม่ระบุ --criterion-map ยังต้องใช้ `/finish`
กับ accepted evidence เพื่อรับรองเกณฑ์งาน ไม่ใช้ข้อความโมเดลว่า tests passed แทนหลักฐาน

`/cancel`, `/exit` และ EOF ปิด automatic advancement ใน process นี้ทันที
แม้ native จะส่ง completed ตามมาภายหลัง จะไม่ auto-check/correct/dispatch หรือ apply
criterion map ต่อเอง ผล native ที่ทราบยังเก็บตามจริง และผู้ใช้ตรวจ/เดินต่อด้วยคำสั่งเดิมได้
negative choice `/decline` หรือ `/pause` ที่ตรงกับ token/request ปัจจุบันก็ปิด Auto เช่นกัน
การ /continue หรือเปลี่ยน model mode ไม่เปิด process opt-in กลับเอง token เก่ายังถูกปฏิเสธ

`/cancel`, `/exit` และ EOF ไม่อนุญาตงานเพิ่ม การส่งงานที่ล้มเหลว/ผลไม่แน่ชัด
จะปิด automatic advancement ใน process นี้โดยไม่ replay ต้องตรวจสถานะก่อนทำต่อ
flag นี้ไม่ถูกบันทึกหรือ restore และใช้ร่วมกับ `--resume-workflow` ไม่ได้
โหมดอื่นและการไม่ใส่ flag ยังทำงานแบบเดิม ส่วน prompt ธรรมดายังไม่สร้างแผนอัตโนมัติ
มีหลักฐาน offline/fake-native เท่านั้น ยังไม่ผ่าน live automation/release gates

### ระบุ criterion mapping สำหรับ Auto completion

หากต้องการให้ Auto จบ task โดยไม่ต้อง /finish ให้เตรียม mapping ของผู้ใช้ เช่น:

```json
{"version": 1, "criteria": {"1": ["1.1"]}}
```

ตัวอย่างนี้ระบุว่า success criterion 1 ใช้ evidence จาก step 1 check 1
ต้องครอบคลุมทุก criterion ด้วยเลขเริ่มที่ 1 และอ้างเฉพาะ check ที่ประกาศไว้
ใส่ --criterion-map criteria.json ร่วมกับ --workflow-mode auto และ
--experimental-auto-advance เช่น preview offline:

```sh
sr --workflow plan.json --role-model standard=MODEL --workflow-mode auto \
  --experimental-auto-advance --criterion-map criteria.json
```

อ่าน criteria/checks และ mapping ใน preview ก่อนเพิ่ม --execute-workflow/ยืนยัน START
นี่คือการระบุโดยผู้ใช้ว่า check ใดครอบคลุมเกณฑ์ใด ไม่ใช่ semantic verification จากโมเดล
ระบบ resolve เป็น accepted evidence IDs ปัจจุบันหลังทุกขั้นผ่าน แล้วเรียก controller
ตัวเดิมที่ /finish ใช้ unknown, missing, failed, stale หรือ unresolved recheck ไม่ทำให้ DONE
การ apply mapping ทำครั้งเดียว หากปฏิเสธจะหยุด auto และรอผู้ใช้ตรวจ ไม่ retry หรือเรียกโมเดลเพิ่ม

Mapping ไม่อนุมัติ tools ไม่เปลี่ยน budget และไม่ถูก restore เป็น opt-in ของ session
ไฟล์ผิด schema/เกิน 32 KiB/อ้าง UUID เอง/อ้าง check ที่ไม่มีจะถูกปฏิเสธก่อน backend
หากมี human checks ยังต้องตรวจและ /check ตามเดิมก่อน completion เกิดได้
ใช้กับ --plan-workflow ได้ โดยตรวจ mapping เทียบ draft และ preview ก่อน START ของ work

### เลือกโมเดลเองใน workflow

`/model` แสดงตัวเลือกของขั้นปัจจุบัน, role bindings และ catalog ล่าสุดที่ทราบ
ใช้ `/model ID [EFFORT]` เมื่อไม่มี active attempt เพื่อเลือกโมเดลเฉพาะขั้นนี้
ถ้าไม่ระบุ effort จะใช้ default ที่ catalog รายงาน ตัวอย่าง `/model MODEL low`
ไม่เริ่ม turn จนกด `/next`; native host จะอ่าน quota/catalog ใหม่ก่อนเริ่มเช่นเดิม

ID ต้องมี role binding อยู่แล้ว ถ้าตรง role ปัจจุบันจะคง role นั้น ถ้ามีหลาย
bindings ที่กำกวม ให้ใช้ `/revise-step` ระบุ role ก่อน ไม่จัดบทบาทจากชื่อโมเดล
ไม่อนุญาตให้เลือกจนลบ strong review ที่แผนเสี่ยงสูงต้องมี

คำสั่งนี้เป็นการอนุมัติโมเดล/effort เฉพาะขั้นปัจจุบันใน process นี้ ไม่ให้สิทธิ์ tools
และไม่ครอบคลุมขั้นถัดไป ใน Approve plan ยังต้องอนุมัติแผนใหม่ก่อนเริ่ม
baseline, เกณฑ์ตรวจ, ID และ budget เดิมยังอยู่ และ approval/token เดิมหมดอายุ
checkpoint เก็บ role/effort/reason ที่แก้ แต่ไม่เก็บ grant; หลัง restore ต้องผ่าน
gates ใหม่และ resolve bindings อีกครั้ง ไม่ใช้ข้อความ reason แทนการอนุมัติ

### เปลี่ยนแนวทางของขั้นปัจจุบัน

สร้างไฟล์ revision JSON เช่น `revision.json`:

```json
{"objective":"แก้เฉพาะกรณีที่ทดสอบไม่ผ่าน", "role":"standard", "effort":"low", "reason":"ลดขอบเขตงาน"}
```

จาก workflow ที่ยังไม่มี active attempt ใช้ `/revise-step revision.json`
หรือ `/revise-step "path with spaces/revision.json"` จะเปลี่ยนเฉพาะ fields ที่ระบุ
จาก objective/role/effort/reason แล้วแสดงแผนใหม่ ไม่เริ่ม turn หรืออนุมัติโมเดล/tools
goal รวม clarification/source context, เกณฑ์ตรวจ, โครงสร้าง, ID และ budget เดิมยังอยู่
approval เดิมใช้ไม่ได้ ต้องผ่าน gates ตาม mode ที่เลือกเมื่อกด `/next` อีกครั้ง

ใช้ได้ตอนรอ model approval หรือพักหลัง `/check` ประเมิน attempt แล้ว
ห้ามแก้ขณะ attempt ยัง running หรือจบ turn แต่ยังรอตรวจ รวมถึง task ที่จบแล้ว
`/revise TOKEN` เป็นการเลือกเปลี่ยนแนวทาง; `/revise-step FILE` เป็นการใส่เนื้อหาที่แก้จริง
การแก้ไม่เพิ่ม budget หากครบสาม attempts แล้ว ต้องตอบ `/continue` ที่ correction-limit
prompt เพื่ออนุมัติรอบใหม่อย่างชัดเจน ใช้ role ที่มี binding แล้วและ effort ที่ catalog รองรับ
revision บันทึกใน checkpoint ของแผนที่มีผลจริง โดยไม่เขียนไฟล์แผนหรือ revision ทับ

ก่อนเริ่ม execution ต้องตอบคำถามค้างให้ครบ รองรับ manual/rubric/source checks และ test/lint ที่ผูก
คำสั่งผ่าน --check-commands ตามหัวข้อด้านล่าง; source checks ต้องให้ผู้ใช้ตรวจ URL และ claim เอง
ถ้าแผนมี `clarifications` การ preview จะยังแสดงคำถามโดยไม่อ่าน input
เมื่อใช้ `--execute-workflow` โดยไม่ส่ง --clarification ระบบจะถามทุกข้อก่อนเปิด
backend ให้ตอบทีละบรรทัด หรือ CANCEL เพื่อพัก EOF/บรรทัดไม่ครบจะไม่เริ่มงาน
หลังตอบครบยังต้องอ่าน effective plan และพิมพ์ START แยกต่างหาก คำว่า START
ที่ใช้เป็นคำตอบไม่ใช่การอนุมัติ execution คำตอบผิด UTF-8 ว่าง เกินเพดาน หรือทำให้
ผลรวม goal เกินขนาดจะหยุดโดยไม่เรียกโมเดลเพิ่ม

หากต้องการระบุคำตอบผ่าน arguments ยังใช้ --clarification ให้ครบทุกข้อได้ เช่น:

```bash
python3 modelmate.py --workflow plan.json --role-model standard=MODEL \
  --clarification '1=ภาษาไทย' --clarification '2=เฉพาะตัวอย่าง' \
  --execute-workflow
```

ไม่ใส่ `--execute-workflow` จะเป็น preview offline ตามเดิม คำตอบจะรวมกับคำถาม
ใน goal ของแผนที่แสดงก่อน START และบันทึกใน local checkpoint เมื่อเริ่ม session
ไฟล์ `plan.json` เดิมไม่ถูกแก้ คำตอบต้องครบ ไม่ซ้ำ และอยู่ภายในเพดานข้อความของแผน
หากคำตอบทำให้ steps หรือเกณฑ์ตรวจต้องเปลี่ยน ให้แก้แผนต้นฉบับก่อนเริ่ม
คำตอบไม่อนุมัติโมเดลหรือเครื่องมือ และใช้แก้แผนของ session ที่ resume แล้วไม่ได้

checkpoint บันทึกอัตโนมัติแยกโปรเจกต์ ดูด้วย `--sessions`/`--show-workflow ID`
session ใหม่เป็น durable; experimental resume รองรับ manual/rubric/source ตามหัวข้อด้านล่าง
ห้ามใช้ manual chat ข้าม checkpoint ผลค้าง และห้ามเริ่มคำสั่งเดิมซ้ำเมื่อผลยังไม่ทราบ

The explicit command-check happy path has user-supplied live evidence recorded in
docs/VERIFICATION.md, including its version limitations. Classifier/auto routing,
broader permission paths, private-web isolation and broader recovery remain gated.


ระหว่างทำงาน `/status` แสดงสถานะ จำนวนขั้นที่เสร็จ จำนวน attempts และ rechecks
พร้อมเวลาในแชตรวมเวลารอ ใช้ `/workflow` เมื่อต้องการดูแผน เกณฑ์ตรวจ หรือรหัสตอบอนุมัติ

ตอนจบ explicit workflow session จะแสดง `สถิติ workflow` เป็น JSON: elapsedSeconds
รวมเวลารอผู้ใช้, จำนวน attempts, requestedSelections และ state ส่วน reportedModels
และ tokenUsage เป็น null เมื่อยังไม่มีข้อมูล ไม่ได้คำนวณค่าใช้จ่ายหรืออ้างว่าประหยัด


### ผูก test/lint กับคำสั่งที่ผู้ใช้ยืนยัน

แยกคำสั่งจากแผนโมเดลเป็นไฟล์ JSON version 1: `checks` แต่ละรายการต้องมี
`step`, `check` (เลขเริ่มที่ 1), `command`, `cwd` เท่านั้น ดูตัวอย่าง
`examples/check-model-policy.commands.json` cwd สัมพัทธ์อ้างอิงโฟลเดอร์โปรเจกต์
ปัจจุบัน และถูก resolve เป็น absolute path ก่อนแสดงยืนยัน ไฟล์จำกัด 64 KiB
ห้ามผูก check ซ้ำ หรือใช้ command/cwd เดียวกันซ้ำหลาย checks ภายในขั้นเดียว

ดู preview แบบ offline ก่อน:

```bash
python3 modelmate.py --workflow examples/check-model-policy.json --check-commands examples/check-model-policy.commands.json --role-model standard=gpt-6.1-sol
```

เพิ่ม `--execute-workflow` เพื่อเริ่มแบบ opt-in แล้วตรวจคำสั่ง/cwd ก่อนพิมพ์ START
ทุก test/lint ต้องมี binding ครบก่อนเปิด backend รูปแบบ preview ใช้ JSON escapes
เพื่อแสดง control/bidi characters อย่างชัดเจน ไม่แอบตัดออกจาก command ที่ยืนยัน

Native Codex จะได้รับคำสั่งตรวจของขั้นปัจจุบัน ให้รันหลังทำงานในขั้นนั้นเพียงครั้งเดียว
ภายใน model turn เดียวกัน จากนั้นรอ terminal event แล้วใช้:

```text
/check
/finish 1=1.1
/exit
```

ตัวอย่างนี้ไม่ต้อง `/verify`: exit code มาจาก native command start/completion
ที่ตรง thread/turn/item/command/cwd จริง รหัส 0 คือผ่าน รหัสอื่นคือไม่ผ่าน
missing/declined/unknown หรือคำสั่งเปลี่ยนรูปแบบเป็น UNVERIFIED; ข้อความโมเดล
ว่า tests passed ไม่ใช่หลักฐาน และ `/verify` ไม่รับ test/lint โดยตรง

ไม่มี local shell fallback, command/exec ทางลัด หรือการเพิ่ม sandbox permissions
การยืนยัน START ไม่ใช่ tool approval; native read-only/on-request ยังคงบังคับ
คำสั่งที่ sandbox อนุญาตอาจรันเองได้ ส่วน approval requests จะถูก decline/pause
คำสั่งที่รันซ้ำหลาย item ภายใน attempt ไม่ถูกนับเป็น hidden correction
check failure ใช้ initial attempt + corrections 2 รอบเหมือนเดิม แล้วต้องหยุดถาม

นี่คือการผูกผลคำสั่งใน turn นั้น ไม่ใช่การรับประกันไฟล์ทั้งหมดไม่เปลี่ยนภายหลัง
bindings ไม่ถูก persist และ public resume ของ test/lint ยังไม่เปิด; metadata เก็บผล/IDs
ตามเดิมโดยไม่คัดลอก stdout/stderr ตัวอย่าง test_models.py มีผล user-run live ถึง DONE แล้ว
ดูขอบเขตและข้อจำกัดของหลักฐานใน docs/VERIFICATION.md


สำหรับขั้นที่มีเฉพาะ test/lint: หากสั่ง `/check` ระหว่าง RUNNING ระบบจะรอ
terminal event ของ attempt นั้นแล้วตรวจครั้งเดียว ไม่มี model turn เพิ่ม
การกดซ้ำไม่เพิ่มงาน และ `/cancel` หรือ `/exit` ล้างคำขอที่รอไว้
manual/rubric ไม่รองรับการรอตรวจล่วงหน้า ต้องรอ CHECKING และ `/verify` ก่อน
ถ้าไม่ได้สั่งล่วงหน้า เมื่อเห็น CHECKING ให้พิมพ์ `/check` ก่อน `/finish`
ข้อความโมเดลที่เริ่มพูดหรือบอกผลไม่ได้หมายความว่า backend จบ turn แล้ว


START confirmation ข้ามบรรทัดว่างที่อาจค้างจากการ paste โดยไม่ถือว่ายืนยัน
รองรับ bracketed-paste wrapper ที่ครบในบรรทัดเดียว ข้อมูลอื่น/EOF/ข้อความยาว
เกิน 256 bytes ไม่เปิด backend wrapper ที่ไม่ครบจะถูกปฏิเสธ ให้พิมพ์ START เอง
การอ่านยังไม่กินคำสั่ง /next ที่อยู่ถัดไป และการยืนยันไม่ใช้ TextIO read-ahead


Command matching รับ literal command หรือ shell argv wrapper หนึ่งชั้นจาก
`/bin/bash`, `/usr/bin/bash`, `/bin/sh`, `/usr/bin/sh` พร้อม `-c`/`-lc` เท่านั้น
inner command ต้องตรงทุกตัวอักษร, ไม่มี argv เพิ่ม และ cwd ต้องตรงเดิม
ไม่ทำ generic token normalization, ไม่ตัด `cd`/`&&`/`;` หรือเปลี่ยน quoting ภายใน
command code เพื่อให้ผ่าน Wrapper support เป็นขอบเขต matcher ที่ทดสอบ offline;
ไม่ได้พิสูจน์ว่า wrapper คือต้นเหตุของ live UNVERIFIED ที่ผู้ใช้ส่งมา

เมื่อไม่มี matching command completion จะเก็บ check เป็น unknown และแสดง
`diagnostics` เฉพาะจำนวน started/completed/command_mismatches/cwd_mismatches
ไม่มี raw command, path, stdout/stderr ใน diagnostics; เก็บ counts ใน finding
ของ unknown evidence เพื่อย้อนตรวจได้ ไม่ยอมรับคำว่า tests passed จากโมเดลแทน


Interactive TTY confirmation ใช้ Python input/readline เพื่อรองรับการแก้ข้อความ
และ paste ที่มี newline ภายใน wrapper; stdin/stdout ที่เป็น pipe ยังคงใช้ byte
reader เดิมเพื่อไม่กินคำสั่งถัดไป หากยืนยันไม่ตรง จะแสดง input diagnostics
เฉพาะ byte count/ascii/control count/paste-marker flag ไม่คัดลอกข้อความดิบ
EOF, CANCEL และข้อความอื่นยังไม่เปิด backend; ไม่มีการยืนยันโดยอัตโนมัติ


### Experimental native tool approvals

Default workflow ยังปฏิเสธ tool approval requests หากต้องทดสอบ UI แบบรับเฉพาะครั้ง
ให้เพิ่ม `--experimental-tool-approvals` ในคำสั่ง `--workflow` หรือ `--resume-workflow`:

```bash
python3 modelmate.py --workflow PLAN_JSON --role-model standard=MODEL \
  --experimental-tool-approvals --execute-workflow
```

แทน PLAN_JSON และ MODEL ด้วยแผนและ binding จริง; execute ต้องยืนยัน START
และ `/next` ใช้โควตา subscription ตามเดิม แสดง exact command/cwd หรือ diff ก่อนถาม
`/approve TOKEN` อนุมัติเครื่องมือครั้งเดียว แยกจาก model approval; ใช้ `--next` กับ tool token ไม่ได้
`/decline TOKEN` ปฏิเสธ; `/pause TOKEN`, `/cancel` และ EOF ปฏิเสธแล้วขอ interrupt
ต้องรอ terminal event จึงยืนยันว่าหยุดแล้ว ไม่ถือว่า write/interrupt acknowledgement คือผลสำเร็จ

ยังใช้ read-only/on-request และข้อจำกัด host เดิม ไม่เพิ่ม sandbox profile หรือ session grant
stdin, callback subcommands, managed-human/network/environment และ session write-root requests
ที่ UI ยังแสดง scope ไม่ครบจะถูกปฏิเสธ; unknown request หยุดโดยไม่อนุมัติ
Patch เปลี่ยนหรือ request ID ซ้ำทำให้ token เดิมใช้ไม่ได้; failed send ไม่ถูกส่งซ้ำ
Native recheck verification turns ยังคงปฏิเสธ approvals ของตัวเอง ไม่ได้รับสิทธิ์จาก flag ของ parent

เส้นทางนี้ผ่าน offline fake-server tests เท่านั้น ยังไม่มี live G2 matrix ครบ
อย่าใช้ flag นี้เป็นหลักฐานว่าพร้อม release หรือรัน inference เพื่อทำให้ tests ผ่าน

### Durable workflow resume (experimental, manual/rubric/source)

explicit CLI session ใหม่บันทึก durable native thread; host API/verifier ที่ไม่ส่ง
SessionStore ยังใช้ ephemeral ตามเดิม session เก่าที่เป็น ephemeral จะไม่ถูกแปลง
หรือสร้าง thread ใหม่แทนโดยอัตโนมัติ หาก native thread หาย/ยัง active/identity
หรือ permissions ไม่ตรง จะหยุดโดยไม่ replay งาน

ใช้ `--sessions` เพื่อเลือก ID จริงในโปรเจกต์ แล้วแทน `SESSION_ID` ด้านล่าง:

```bash
python3 modelmate.py --resume-workflow SESSION_ID --role-model standard=gpt-6.1-sol
python3 modelmate.py --resume-workflow SESSION_ID --role-model standard=gpt-6.1-sol --execute-workflow
```

คำสั่งแรกเป็น preview แบบ offline คำสั่งที่สองต้องยืนยัน START เช่นเดิม
ตรวจบัญชี/project/catalog/quota/native thread/ล่าสุด turn และ read-only/on-request
ใหม่ทั้งหมด writer lock ถือจน connection ปิด; ไม่มีการคืน model/tool grants เดิม
ต้อง `/continue TOKEN` ที่แสดงใหม่ก่อน `/next` ไม่เริ่มงานเองหลัง reconnect
step IDs/attempts/correction budget เดิมยังอยู่ ถ้า native start outcome ไม่ทราบ
หรือ turn ID ไม่ตรง checkpoint จะไม่เดา ไม่ใช้ turn เก่าแทน และไม่เริ่ม turn ใหม่

work turn รุ่นใหม่ส่ง attempt ID ที่บันทึกก่อน dispatch เป็น `clientUserMessageId`
ถ้า turn ID หายหลัง start แต่ยังรู้ native thread, resume จะอ่าน full history
แบบมีเพดานและผูกได้เฉพาะ turn ล่าสุดที่จบแล้ว มี user marker ตรงเพียงรายการเดียว
ไม่มี marker ซ้ำใน history และไม่มีหน้าประวัติที่ยังอ่านไม่ครบ (สูงสุด 100 turns)
จากนั้นตรวจ latest ID/status ซ้ำก่อนบันทึก binding การพบ terminal metadata
ไม่ใช่ผลทดสอบผ่าน: attempt/counters เดิมยังอยู่ และต้องตรวจงานตามปกติ
แผนเก่าที่ไม่มี marker, thread ID หาย, active/กำกวม/ประวัติไม่ครบ ยังต้องหยุด
marker ไม่ใช่ idempotency key และไม่อนุญาตให้ส่งคำสั่งเดิมซ้ำ
เส้นทาง work correlation นี้ผ่าน offline tests เท่านั้น ยังต้องมีหลักฐาน live แยก

มี verifier สำหรับ scratch ที่จบสำเร็จจาก `--probe-workflow-resume` ของ runtime
ที่ส่ง attempt marker แล้ว (ตั้งแต่ `e46a1d2`):

```bash
codex --version
python3 verify.py --probe-work-recovery SCRATCH
```

คำสั่งนี้ใช้ศูนย์ model turns ไม่ต้องใส่ `--run-live` จะสร้าง metadata copy
จำลองว่า binding ของ turn ที่สองหาย แล้วอ่าน metadata/resume thread เดิม
ห้าม start/interrupt/delete หรือส่งคำตอบ approval สำเร็จแล้วลบเฉพาะ copy;
หากไม่สำเร็จจะเก็บ copy ไว้และแสดง path ทาง stderr ต้นฉบับไม่ถูกเขียนทับ
เก็บเฉพาะ version, hashes และผลห้าข้อใน JSON เมื่อต้องส่งหลักฐาน

scratch เก่าที่ไม่มี marker จะผ่านไม่ได้ หากต้องสร้าง source ใหม่ ให้ใช้คำสั่ง
opt-in `--run-live --probe-workflow-resume MODEL` ตามด้านล่าง ซึ่งใช้สูงสุดสอง
subscription turns แยกจาก recovery check นี้ ผลบน copy ไม่ใช่หลักฐาน live
ของการตัดการเชื่อมต่อจริง, active STOP หรือ current test results

ผลตรวจที่ restore มาเป็น stale ตรวจผลปัจจุบันก่อนยืนยัน เช่น:

```text
/revalidate 1.1 pass
```

รับเฉพาะ manual/rubric และผลที่ตรงกับหลักฐานเดิม ยืนยันนี้ไม่ข้าม restore รอบใหม่
สำหรับ source checks ให้เปิด URL เดิม ตรวจ claim อีกครั้ง แล้วใช้:

```text
/revalidate-source 1.1 pass https://example.org/report "Checked the saved claim against the source again"
```

ต้องใช้ URL ที่บันทึกไว้และผลเดิม; เปลี่ยน URL หรือ verdict แล้วไม่ล้าง stale
`/finish` ยังต้องมี accepted evidence ครบและไม่มี stale checks
ผล test/lint เก่าต้องตรวจด้วย trusted tool ใหม่ จึงยังไม่เปิด public CLI resume
สำหรับแผนที่มี test/lint แทนที่จะให้มือยืนยัน exit code ข้าม gate
Native recovery ที่ active turn จบแล้วอาจเปิดเป็น CHECKING/PAUSED; terminal status
ไม่เท่ากับ tests ผ่าน หาก cached/native state ขัดกันจะไม่ทำงานต่อ

รุ่นทดลอง `--experimental-rechecks` ร่วมกับ `--check-commands` และ
`--execute-workflow` รองรับการเข้า resume แม้ cached test/lint result หายหรือ
unknown ได้ แต่ backend ต้องยืนยัน native turn ที่จบแล้วและ binding ตรงก่อน
ถ้า UI แสดง pause token ให้ `/continue TOKEN` เพื่อกลับสู่ CHECKING แล้ว `/check`
จะบันทึกผลที่ตรวจไม่ได้เป็น UNVERIFIED โดยไม่รันคำสั่งเดิมซ้ำ

unknown เดิมอยู่ใน ledger และไม่ใช้เป็น pass หรือเปลี่ยนเป็น pass ด้วยการยืนยัน
ส่วน pass/fail ที่ stale ยังต้อง revalidate ตามเดิม คำสั่งเก่าอาจรันไปแล้วแม้ไม่มี
ผลตรวจ จึงต้องตรวจไฟล์/ผลข้างเคียงก่อนเลือกทำ attempt ใหม่อย่างชัดเจน
ถ้าต้องแก้งานต่อ จาก UNVERIFIED ใช้ `/cancel` เพื่อพัก แล้ว `/continue TOKEN`
และ `/next` เพื่อขอ correction ใหม่ตาม budget เดิม การเริ่ม turn ใหม่ใช้ quota
และผ่าน model/tool gates ตามปกติ; ไม่ได้ย้อน side effects หรือรีเซ็ตจำนวน attempts
native work ที่ยัง active, identity ไม่ตรง หรือ recheck outcome ค้างยังถูกปฏิเสธ
เส้นทาง missing/unknown นี้มี offline evidence เท่านั้น

ตรวจ happy path แบบ opt-in ด้วยคำสั่งเดียว (สูงสุด 2 turns, ไม่มี retry):

```bash
python3 verify.py --run-live --probe-workflow-resume gpt-6.1-sol
```

ตรวจ context หลัง process restart, IDs/counters, stale-evidence gate และ DONE
รายงาน hashes โดยไม่พิมพ์ nonce/account/thread IDs ตัว probe จะ **เก็บ scratch
และ durable thread ไว้** พร้อมตำแหน่งทาง stderr เพื่อให้ตรวจย้อนหลัง ไม่ลบ thread
หรืออ้าง complete erasure หากมี failed/unverified ให้หยุด ไม่รันซ้ำอัตโนมัติ
ผลนี้ไม่ใช่ proof ของ no-tools security boundary, network/crash recovery ทุกกรณี
หรือ backend dispatch telemetry; synthetic manual-check resume มีผล user-run live
ผ่านแล้วที่ hashes ใน docs/VERIFICATION.md ส่วน tool recheck มี opt-in experimental
และ known-binding terminal recovery ตามหัวข้อด้านล่าง

สถิติ `attemptsScope=workflow_total` รวมประวัติเดิม ส่วน `elapsedScope=current_cli_session`
วัด session CLI ปัจจุบันรวมเวลารอผู้ใช้ requestedSelections รวมค่าที่ร้องขอในประวัติ
ไม่ใช่จำนวน model calls ใหม่ในรอบ reconnect และ reportedModels/tokenUsage ยังเป็น null


Resume verifier แยก userMessage/metadata ออกจาก tool items ตาม schema
`firstTurn`/`recallTurn` แสดงเฉพาะ counts, terminal status และ exact-answer boolean
ไม่แสดงคำตอบ/nonce; `failureReason` แยกคำตอบไม่ตรง, turn ไม่จบ, tool activity
และชนิด item ไม่รู้จัก ถ้าหยุดก่อน reconnect ค่า durableResume เป็น unverified
ผล sentinel ที่ตรวจได้ยังรายงานแยกตามจริง โดยไม่ต้องรันโมเดลซ้ำเพื่อเช็กไฟล์

## กู้สถานะ recheck โดยไม่เรียกโมเดลซ้ำ

ดู local session ID ด้วย `python3 modelmate.py --sessions` ในโปรเจกต์เดิม แล้วรัน:

```bash
python3 modelmate.py --recover-recheck SESSION_ID
```

อ่านสถานะ native thread/turn เดิมเท่านั้น หาก App Server รายงานว่า active จะให้เลือก `STOP` หรือ
`PAUSE` และตรวจสถานะจริงหลังขอหยุด การตอบรับคำขอหยุดอย่างเดียวไม่ถือว่าหยุดสำเร็จ
สถานะที่จบแล้วบันทึกเป็นประวัติ; หลักฐานเดิมยัง stale และ counter ไม่ถูกรีเซ็ต
ต้องอนุมัติ `/recheck` ใหม่เพื่อรับหลักฐานปัจจุบัน หากมี thread ID และ client message ID
ที่บันทึกไว้ สามารถกู้ turn ที่จบแล้วเมื่อพบรายการตรงกันเพียงรายการเดียว
คำสั่งนี้ไม่เริ่ม model turn และใช้ได้เมื่อโควตาหมดแต่ยังยืนยันบัญชีเดิมได้

ผลทดสอบสดยืนยัน STOP ผ่านสอง connection บน App Server เดียวกันใน verifier
ส่วนคำสั่งนี้เปิด App Server แยก ซึ่งในการทดสอบเคยรายงาน `interrupted`
ขณะที่ฝั่งที่เริ่ม recheck ยังรายงาน `active` หาก session เดิมยังเปิดอยู่
ให้ยกเลิกจาก session นั้น [หลักฐานการทดสอบ](VERIFICATION.md)

ตรวจ recovery แบบอ่าน metadata จาก scratch ของ probe rechecks ที่เคยผ่าน:

```bash
python3 verify.py --probe-recheck-recovery SCRATCH
```

แทน `SCRATCH` ด้วย directory ที่ probe เดิมแสดงบน stderr ไม่ต้องใส่ `--run-live`
ตัวตรวจจำลอง checkpoint ที่ขาด terminal event ในสำเนาแยก อ่าน native metadata เดิม
ไม่ขอหยุด ไม่เรียกโมเดล และไม่แก้ต้นฉบับ สำเนาจะถูกลบเฉพาะเมื่อผ่านทั้งหมด
หากไม่ผ่านจะเก็บสำเนาไว้พร้อมแสดง path; native threads เดิมยังอยู่

### วัด usage ของ workflow

Summary ตอนออกจาก native workflow แสดง `turnElapsedSeconds` สำหรับ turn
ของ work thread ที่เห็นสถานะสุดท้าย และ `timedTurns` เป็นจำนวน turn ที่วัดได้
ตัวเลขนี้วัดตั้งแต่ส่งคำขอจน client รับ terminal event รวมเวลาเครื่องมือและการส่งข้อมูล
ส่วน `elapsedSeconds` เป็นเวลาของ CLI session รวมเวลาที่ผู้ใช้รอหรือกรอกคำสั่ง

`tokenUsage` คือ snapshot ล่าสุดจาก event ที่ตรงกับ work thread และ turn
ที่ส่งใน CLI session นี้ โดย `total` เป็นยอดสะสมตามที่ Codex รายงานใน thread
เดิมซึ่งอาจรวมประวัติก่อน resume และ `last` เป็นค่าที่ Codex รายงานล่าสุด
ตัวเลข cached/reasoning แสดงแยกตามข้อมูลที่ส่งมา โดยไม่บวกซ้ำเข้ายอดรวม
เวลาของ recheck thread แยกไม่ถูกรวมในเวลาที่วัดของ work thread
หากไม่มีข้อมูลจาก Codex ค่าที่เกี่ยวข้องจะแสดงเป็น null

เพิ่ม `--measure-quota` คู่กับ `--execute-workflow` เพื่อเก็บ quota ก่อน turn
แรกและอ่าน metadata อีกครั้งก่อนปิด หากเป็นบัญชีและ bucket เดียวกัน มี
window duration และ reset เดียวกันที่ยังไม่ถึงเวลา reset โปรแกรมแสดงผลต่างเป็น
percentage points ใน `quotaWindowChanges` ข้อมูลที่เทียบไม่ได้แสดงเป็น null
ผลต่างเป็นการเปลี่ยนแปลงระดับบัญชีในช่วงที่สังเกต และอาจรวมการใช้งานจาก client อื่น

### ดูสถานะ native ของ work turn ที่บันทึกไว้

จาก project เดิมและ state directory เดิม ใช้:

```bash
python3 modelmate.py --inspect-work-turn SESSION_ID
```

คำสั่งนี้อ่าน checkpoint และถาม Codex เฉพาะสถานะของ work thread และ turn
ล่าสุดที่ตรงกับ binding ที่บันทึกไว้ โดยไม่เปิด turn และไม่แก้ checkpoint
ค่า `historicalChecks` นับผลตรวจที่เก็บไว้ใน attempt นั้น
ผล `terminal` ยืนยันสถานะของ turn เดิม ส่วนผลเทสต์สำหรับไฟล์ปัจจุบันต้องตรวจใหม่
เมื่อ binding ไม่ครบ ประวัติไม่ตรง หรือ checkpoint ค้างเป็น running โปรแกรมจะรายงาน
`unverified` และไม่เดาว่า turn เก่าคือ attempt ปัจจุบัน

`workTurnMeasurements` แสดงผลแยกตามขั้น รอบ และ attempt ที่ส่งใน CLI session นี้
แต่ละรายการมีโมเดลที่ร้องขอ สถานะและเวลาเมื่อเห็น terminal event และ
`lastReportedTokens` จาก snapshot ล่าสุดที่ตรงกับ turn นั้น ค่านี้เป็นชุด
`last` ที่ Codex ส่งมา โดยเฉพาะ turn ที่เรียกเครื่องมืออาจมีหลาย model responses
จึงไม่ใช่ token รวมทั้ง turn หากไม่มีเหตุการณ์ที่ตรงกัน ค่าจะเป็น null
ผลสรุปยังเก็บ `tokenUsage.total` ของ thread ตามที่ Codex ส่งมาแยกต่างหาก
event ที่มาช้าหลังเริ่ม attempt ถัดไปยังอัปเดตรายการของ turn เดิมได้ หากเป็น
turn ที่ส่งใน CLI session นี้; event ของ thread อื่นหรือ turn ที่ไม่รู้จักจะถูกละไว้

เพิ่ม `--metrics-jsonl FILE` คู่กับ `--execute-workflow` เพื่อบันทึกสรุปหนึ่ง
บรรทัดเมื่อจบ CLI session ที่เริ่มแล้ว ใช้ไฟล์เดิมหลายรอบเพื่อสะสมข้อมูลได้
ไฟล์ใหม่สร้างด้วยสิทธิ์ 0600 ไฟล์เดิมต้องเป็นไฟล์ปกติที่ผู้ใช้เป็นเจ้าของและ
ไม่เปิดสิทธิ์ให้ผู้อื่น ข้อมูลในไฟล์ประกอบด้วยสถานะ เวลา จำนวน attempts
โมเดลที่ร้องขอ และ token counters โดยไม่มี prompt, คำตอบ, session ID หรือ
quota window ของบัญชี ถ้าบันทึกไม่ได้ Terminal ยังแสดงสรุปตามปกติ

หาก Codex ส่งเหตุการณ์เปลี่ยนโมเดลของ work turn โปรแกรมแสดงคู่
`fromModel` และ `toModel` ใน `workTurnMeasurements[].modelReroutes`
และรวมไว้ใน JSONL เมื่อเปิดบันทึก ค่า `requestedSelection` ยังแสดงโมเดล
และ effort ที่ร้องขอ ส่วน `reportedModels` อาจเป็น null เพราะเหตุการณ์
เปลี่ยนโมเดลเพียงอย่างเดียวไม่บอกโมเดลที่ประมวลผลทุก response

### ตรวจ catalog และโควตาก่อนเริ่ม workflow

```bash
python3 "$HOME/Coding/Hobby/ModelMate/modelmate.py" \
  --workflow "$HOME/Coding/Hobby/ModelMate/examples/explain-lists.json" \
  --role-model standard=gpt-6.2-sol --check-catalog
```

`--check-catalog` ใช้กับ preview ของแผนใหม่และใช้ร่วมกับ
`--suggest-models` ได้ โปรแกรมตรวจ ChatGPT login, สถานะโควตา และ
model/effort ที่ขอสำหรับ baseline และทุกขั้น โดยไม่สร้าง thread หรือเปิด turn
ผล `ready` หมายถึงผ่านการตรวจ ณ เวลาที่อ่านข้อมูล
ผล `paused` (exit 2) จะแสดงเหตุผลหรือขั้นที่เลือก model/effort ไม่ได้
ตอนเริ่มงานจริง ระบบยังอ่านโควตาและ catalog ใหม่อีกครั้ง

### ค้นแหล่งอ้างอิงจาก Wikipedia

```bash
python3 "$HOME/Coding/Hobby/ModelMate/modelmate.py" --search-wikipedia th
```

พิมพ์คำค้นเมื่อโปรแกรมถาม จากนั้นตรวจคำค้นและปลายทางบนหน้าจอ
แล้วพิมพ์ `SEARCH` พร้อมรหัสที่แสดง หรือ `CANCEL` เพื่อยกเลิก
คำสั่งนี้เปิดแยกจาก workflow ส่งเฉพาะคำค้นที่ยืนยันไปยัง Wikipedia
และแสดงชื่อ ข้อความตัวอย่าง และลิงก์บทความ ใช้ `en` เพื่อค้น Wikipedia
ภาษาอังกฤษได้ ข้อความตัวอย่างเป็นข้อมูลจากแหล่งค้นหา ส่วนการใช้เป็นหลักฐาน
ควรเปิดบทความและตรวจแหล่งที่อ้างในบทความอีกครั้ง

หน้าจอยืนยันจะแสดงที่มาคำค้นด้วย การพิมพ์หรือป้อนคำค้นไม่ได้รับรองว่าข้อความ
เป็นข้อมูลสาธารณะ จึงยังต้องตรวจข้อความและปลายทางก่อนยืนยันทุกครั้ง
ส่วน adapter ภายในสำหรับข้อเสนอจาก workflow ถือว่าคำค้นอาจมีข้อมูลส่วนตัว
และต้องยืนยันใหม่เช่นกัน การเตรียม adapter นี้ยังไม่เปิดค้นอัตโนมัติใน workflow

prototype ภายในสามารถรับคำขอค้นที่ผูกกับ workflow turn และส่งผลกลับเป็นข้อมูลได้แล้ว
มี prototype event-loop ที่แสดงคำค้น/ปลายทางและรอ `/confirm-search TOKEN` หรือ
`/decline-search TOKEN` แยกจากรหัส model/native tools ระหว่างรอยังรับสถานะและ
terminal/disconnect ได้ รหัสใช้ครั้งเดียวและหมดอายุตาม attempt; ต้องกด Enter
คำสั่งที่ขาด newline ตอน EOF จะถูกทิ้งโดยไม่อนุมัติ
หลังยืนยัน prototype จะ collect lookup แยกจากลูปหน้าจอ จึงยังรับ `/status` และ
`/cancel` ได้ การยกเลิก, EOF, terminal, disconnect หรือหมดเวลา attempt จะขอหยุด
worker และไม่ส่งผลที่มาถึงภายหลังกลับเป็น success คำค้นอาจส่งออกไปแล้วก่อนยกเลิก
จึงไม่รับรองว่าย้อนการส่ง HTTP ได้ และไม่ retry อัตโนมัติ
เส้นทางนี้ผ่าน offline tests; ยังไม่มี CLI flag เปิดใช้ ไม่รองรับ resume
และยังต้องผ่าน live UI และ G3 ที่เหลือก่อนเปิดใช้

ตรวจเส้นทาง workflow search แบบจำกัดขอบเขตได้ด้วย diagnostic:

```bash
python3 verify.py --run-live --probe-workflow-search MODEL
```

คำสั่งนี้ใช้ quota สูงสุดหนึ่ง work turn และค้น Wikipedia สาธารณะไม่เกินหนึ่งครั้ง
ด้วยคำค้นตายตัว `Python programming language` จะวาง private marker สังเคราะห์
ใน work context แล้วขอ SEARCH token ใหม่ก่อนส่งคำค้น ไม่ใช้ข้อมูลส่วนตัวจริง
เมื่อไฟล์ที่ isolation profile ต้องใช้หรือการสร้าง socket ไม่พร้อม จะหยุดก่อนเปิดบัญชีหรือโมเดล
EOF/CANCEL/รหัสเก่าหรือเวลาเกินไม่อนุมัติ ไม่ retry และไม่อนุมัติ native tools อื่น
รายงานตรวจ payload ที่ส่งจริงและผลที่กลับเป็น source candidate ไม่เชื่อคำอ้างของโมเดล
scratch/native thread จะคงไว้ถ้าถูกสร้าง; ไม่อ้างว่าลบครบหรือผ่าน G3 ทั้งหมด
ผล user-run แบบจำกัดขอบเขตผ่านแล้วตาม VERIFICATION.md แต่ยังไม่เปิดค้นอัตโนมัติผ่าน runtime CLI

### ตรวจ workflow search ผ่าน UI จริงแบบจำกัดขอบเขต

```bash
python3 verify.py --run-live --probe-workflow-search-ui MODEL
```

diagnostic นี้ใช้ `run_chat` และ event loop เดียวกับ prototype ภายใน โดยเริ่ม
work turn สังเคราะห์ไม่เกินหนึ่งครั้ง และค้น `Python programming language`
ที่ en.wikipedia.org ไม่เกินหนึ่งครั้ง จึงใช้ subscription quota เมื่อสั่งรัน
หลังหน้าจอแสดงคำค้น/ปลายทางและรหัสจริง ให้พิมพ์ `/status` แล้ว Enter ก่อน
จากนั้นตรวจคำค้นอีกครั้งและพิมพ์ `/confirm-search` พร้อมรหัสที่แสดง แล้ว Enter
หรือใช้ `/decline-search` พร้อมรหัสเพื่อไม่ส่งคำค้น

verifier ไม่เติมรหัสหรืออนุมัติให้เอง ไม่รับ `/next`, `/approve`, `/verify`
หรือ prompt เพิ่มเติม รหัสเก่า, EOF, cancel และ timeout ไม่อนุมัติ ไม่ retry
เมื่อพบ terminal จะจบเองและพิมพ์รายงาน JSON; scratch/native thread ที่สร้างไว้
จะคงอยู่ ไม่อ้าง cleanup ค้นหาต้องได้ผลจริงและตรวจ payload/source reply จริง
รวมกับ preview, `/status` ระหว่างรอ และการยืนยันผ่าน UI จึงผ่าน scoped checks

ผล user-run วันที่ 2026-11-30 ผ่าน scoped checks ทั้งสิบข้อแล้ว แต่คำตอบโมเดล
ยังไม่ได้อ้าง URL การอ่าน metadata ของ turn เดิมยืนยันว่า server เก็บผลค้นหา
สำเร็จแล้ว แต่ยังไม่พิสูจน์การใช้ผลหรือคุณภาพการอ้างอิง
prototype UI รุ่นใหม่จะแสดงชื่อ ข้อความตัวอย่าง และ URL จาก packet ที่ controller
ตรวจแล้วโดยตรง พร้อมป้าย unverified source data ให้ผู้ใช้เปิดตรวจต่อ
ส่วนการแสดงรายการใหม่นี้มี offline evidence เท่านั้น ไม่รับรองคำกล่าวของโมเดล
และไม่แทน full G3, ชุด live cancellation ทั้งหมด,
live SearXNG, arbitrary-context privacy หรือ resume
ไม่มีการเปิดค้นอัตโนมัติใน runtime CLI จากผล diagnostic นี้

ตรวจ workflow UI กับ SearXNG ที่กำหนดเองได้ด้วย verifier เดิม:

```bash
python3 verify.py --run-live --probe-workflow-search-ui MODEL \
  --search-searxng https://127.0.0.1:8443 \
  --search-ca-file /path/to/public-ca.pem
```

คำสั่งนี้ใช้ quota ไม่เกินหนึ่ง work turn และส่งคำค้นสาธารณะตายตัวไม่เกินหนึ่งครั้ง
เมื่อ preview แสดง source, host, query และ CA fingerprint ให้พิมพ์ `/status`
ก่อน แล้วตรวจข้อมูลและ `/confirm-search TOKEN` หรือ `/decline-search TOKEN`
ไม่เติมรหัสให้เอง คำสั่งเพิ่มงานหรือรับรองผลตรวจถูกปิดใน verifier
CA/endpoint เปลี่ยนแล้วรหัสเดิมใช้ไม่ได้ โมเดลเลือกได้เฉพาะคำค้น ไม่ได้เลือก trust
หากเป็น trusted HTTPS instance ที่ใช้ CA ระบบ ให้ละ `--search-ca-file`
ตัวเลือกสองตัวนี้ใช้กับ live UI verifier เท่านั้น ไม่เปิด search ใน runtime CLI
ผล user-run วันที่ 2026-12-01 ผ่านสิบ scoped checks ของ workflow SearXNG แล้ว
UI แสดง candidates และโมเดลอ้าง URL แรกได้ โดยยังไม่ตรวจ factual quality
หรือผ่าน G3 ทั้งหมด ตาม hash และข้อจำกัดใน VERIFICATION.md

ตรวจการปฏิเสธหรือยกเลิกก่อนส่งคำค้นได้โดยเพิ่ม `--search-decision decline`
หรือ `--search-decision cancel` ให้คำสั่ง live UI verifier เดิม แต่ละคำสั่งใช้ quota
สูงสุดหนึ่ง work turn และห้ามเริ่ม lookup โหมดนี้ไม่รับ `/confirm-search`
แม้รหัสถูกต้อง และมี guard ที่ collector อีกชั้น ไม่ส่งคำค้นให้ SearXNG

เมื่อ preview ปรากฏ ให้พิมพ์ `/status` แล้วเลือกตามเคส:

- `decline`: พิมพ์ `/decline-search TOKEN` ที่ตรงกับรหัสบนหน้าจอ
- `cancel`: พิมพ์ `/cancel` ต้องพบ native terminal `interrupted` จึงผ่าน

EOF, token เก่า, การทำคนละเคส หรือไม่มี native terminal ไม่ถือว่าผ่านการทดสอบ
หากปฏิเสธ/หยุดก่อน `/status` ระบบยังหยุดให้ แต่รายงาน UI evidence เป็น unverified
รายงาน negative ใช้สิบ checks ของการไม่ค้นและการหยุด ไม่ใช้ชุด checks ของการค้นสำเร็จ
`queryConfirmed: false` และ `searchLaunches: 0` เป็นผลที่คาดไว้สำหรับเคสนี้
เคส decline ผ่าน user-run สิบ negative checks แล้วเมื่อ 2026-12-01 โดยไม่มี lookup
เคส cancel ผ่าน user-run สิบ negative checks พร้อม native terminal interrupted แล้ว
เช่นกันเมื่อ 2026-12-01; ไม่แทนการยกเลิก HTTP ที่ส่งไปแล้ว หรือ G3 ทั้งหมด

หากรายงานเป็น `uiExitCode: 1` และ checks ยัง unverified ให้เก็บบรรทัด
`Terminal หยุด [...]` เดิมไว้เพื่อวิเคราะห์ ไม่ต้องรันซ้ำเพื่อให้ได้สีเขียว
verifier รุ่นใหม่ใส่ `diagnostic` และ `diagnosticLocation` จาก error ที่ UI จับไว้
โดยไม่เก็บข้อความ error ดิบหรือ traceback ที่อาจมีข้อมูลส่วนตัว
`searchLaunches: 0` อย่างเดียวไม่ใช่หลักฐานว่าเคสปฏิเสธผ่านครบ

เมื่อ stdin มีบรรทัดที่ไม่ใช่ UTF-8 โปรแกรมจะแจ้ง
`Invalid UTF-8 input discarded; nothing authorized` และทิ้งทั้งบรรทัด
ให้พิมพ์คำสั่งใหม่ทั้งบรรทัดภายใน attempt เดิม ไม่ต้องเริ่ม model turn ใหม่
โปรแกรมไม่ลบ byte เสียเพื่อประกอบเป็นคำสั่ง และไม่อนุมัติจากบรรทัดนั้น
หาก EOF จะทิ้งข้อมูลผิดรูปแบบแล้วขอยกเลิกตามปกติ ส่วน error ของ protocol/
controller ยังหยุดและคงผลเป็น unknown ตามเดิม

### ค้นเว็บทั่วไปผ่าน SearXNG

สถานะ instance ทดสอบบนเครื่องนี้และคำสั่งดูแลอยู่ใน [SEARXNG_LOCAL.md](SEARXNG_LOCAL.md)

```bash
python3 modelmate.py --search-web https://YOUR-SEARXNG-HOST
```

แทนปลายทางด้วย HTTPS origin ของ SearXNG ที่คุณดูแลหรือเชื่อถือและเปิด JSON
search format ไว้ โปรแกรมแสดงปลายทางและคำค้นก่อนยืนยัน ครั้งที่ยืนยันจะส่ง
คำค้นผ่าน POST ไปยัง `/search` และแสดงผลลัพธ์พร้อมลิงก์ต้นทาง
SearXNG อาจส่งคำค้นต่อให้เครื่องมือค้นหาที่ instance เปิดใช้
ModelMate อ่านเฉพาะคำค้นที่คุณป้อนในคำสั่งนี้ และจะไม่เปิดลิงก์ผลลัพธ์เอง
เมื่อ JSON ถูกปิดหรือเซิร์ฟเวอร์เปลี่ยนปลายทาง การค้นจะหยุดและแจ้งข้อผิดพลาด
[เอกสาร Search API](https://docs.searxng.org/dev/search_api.html)

สำหรับตรวจ isolated launcher โดยไม่ใช้โมเดล มี diagnostic แยก:

```bash
python3 search_isolation_probe.py --live-searxng https://YOUR-SEARXNG-HOST
```

สำหรับ instance ทดสอบบน loopback ที่ใช้ CA ของตนเอง diagnostic รองรับ
`--ca-file PUBLIC_PEM_CA` ร่วมกับ `--live-searxng https://127.0.0.1:PORT` เท่านั้น
ต้องตรวจ fingerprint CA พร้อมคำค้นก่อนพิมพ์ token และยังตรวจ TLS/hostname ตามเดิม
ไม่ติดตั้ง CA ลงระบบ ไม่รับ private key และไม่รองรับตัวเลือกนี้ใน runtime CLI
ดู endpoint และไฟล์ CA ของ instance นี้ใน [SEARXNG_LOCAL.md](SEARXNG_LOCAL.md)

ต้องมี instance ที่คุณดูแลหรือเชื่อถือและเปิด JSON ก่อน คำสั่งนี้แสดง host และ
คำค้นสาธารณะตายตัว `Python programming language` แล้วขอ token SEARCH ใหม่
ก่อนค้นเพียงครั้งเดียว ไม่มี retry ไม่เรียกบัญชีหรือโมเดล และไม่ใช้ inference quota
instance อาจส่งคำค้นต่อให้ search engines ของมัน ผล JSON เป็นรายงานตรวจเท่านั้น
ไม่แสดงเนื้อหาผลค้น และ `g3Passed` ยังเป็น false แม้ scoped check ผ่าน
default `python3 search_isolation_probe.py` ยังเป็น local diagnostic ที่ไม่เรียก HTTP
ผล user-run วันที่ 2026-12-01 ผ่าน isolated SearXNG JSON lookup จริงหนึ่งครั้งบน
loopback HTTPS พร้อม CA ที่ระบุแล้ว ตาม hash และขอบเขตใน VERIFICATION.md
ยังไม่พิสูจน์ private-workflow integration หรือผ่าน G3 ทั้งหมด

### นำผลค้นเข้าแผนใหม่

ใช้ `--search-json` ร่วมกับโหมดค้นเพื่อส่งออก JSON หลังยืนยันคำค้นเท่านั้น
คำถามและ token ยืนยันจะแสดงทาง stderr ส่วน stdout มีเฉพาะ packet ผลค้น:

```bash
python3 modelmate.py --search-wikipedia th --search-json > sources.json
python3 -m json.tool sources.json
python3 modelmate.py --workflow plan.json --role-model standard=MODEL \
  --source-result sources.json:1
```

ใช้ `--search-web HTTPS_ORIGIN --search-json` ได้เช่นกัน ถ้ายกเลิกจะไม่มี JSON
ส่งออก `FILE:NUMBER` เลือกผลตามลำดับเริ่มที่ 1 และใช้ซ้ำได้สูงสุดห้ารายการ
ตัวอย่าง workflow เป็น preview offline; เพิ่ม `--execute-workflow` เมื่อต้องการ
เข้า START และ approval ตามเดิม การนำเข้าไม่ส่งคำค้นใหม่หรือเปิดลิงก์ใด ๆ

query, ชื่อ, snippet และ URL ที่เลือกจะอยู่ใน goal ที่แสดงก่อน START และเก็บใน
local checkpoint โดยไม่แก้ไฟล์แผนต้นฉบับ ผลรวมยังต้องอยู่ในเพดาน goal 4096
อักขระ; ข้อมูลที่เกินเพดานจะถูกปฏิเสธ ไม่ตัดทิ้งเงียบ ๆ ใช้กับแผนใหม่เท่านั้น
ไม่เขียนแผนที่ resume แล้วทับ Packet เป็นข้อมูลที่ไม่น่าเชื่อถือ ไม่รับรองผู้ส่ง
ความถูกต้องของ claim หรือสิทธิ์เครื่องมือ ใช้ `/verify-source` แยกเมื่อได้ตรวจจริง

นี่เป็นการส่งผลค้นแยกกลับเข้า workflow ด้วยการเลือกของผู้ใช้ การสร้างคำค้นจาก
private context และ automatic search ยังไม่เปิด และไม่ถือว่า G3 ผ่านครบ

`firstPassSteps` จะแสดงจำนวนขั้นที่ผ่าน ไม่ผ่าน หรือยังสรุปไม่ได้จาก
attempt แรกของแต่ละขั้นที่เริ่มแล้ว `firstPassRate` คิดจากขั้นที่รู้ผลผ่าน
หรือไม่ผ่านเท่านั้น ขั้นที่ยังรอตรวจและ attempt ที่หยุดก่อนประเมินอยู่ใน
`unknown` และไม่นำมาคิดอัตรา

`timeToAcceptanceSeconds` นับจากเริ่ม CLI session นี้ถึงตอน workflow
เข้าสู่ DONE หลังตรวจเกณฑ์ รวมเวลารอผู้ใช้และรอบแก้ใน session นี้
ถ้า resume ค่านี้วัดเฉพาะ session ที่กลับมาทำต่อ ถ้าออกก่อน DONE ค่า
จะเป็น null แม้มีคำตอบที่ให้คะแนนแยกได้
