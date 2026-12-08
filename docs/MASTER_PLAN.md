# ModelMate — แผนหลักสำหรับ implementation

สถานะ: แผนงาน ไม่ใช่การรับรองว่าฟังก์ชันทั้งหมดทำงานแล้ว
ฐานโค้ดขณะเขียน: `66994ef` — doctor, live verification harness และ offline tests 13 รายการ

## 1. วิธีใช้แผนนี้

เอกสารนี้แบ่งงานให้โมเดลขนาดเล็กทำทีละใบงาน โดยไม่ต้องออกแบบระบบใหม่เอง
อ่าน sections 1–6 แล้วอ่านเฉพาะใบงานที่ได้รับและไฟล์ที่เกี่ยวข้อง
`DESIGN.md` คือข้อกำหนดที่ตกลงกับผู้ใช้; แผนนี้กำหนดวิธีส่งมอบและการพิสูจน์
ถ้าพบความขัดแย้งต้องบอก ไม่ใช้แผนเป็นเหตุลดทอนข้อกำหนด

สถานะที่อนุญาต: TODO, IN_PROGRESS, MOCK_VERIFIED, LIVE_VERIFIED, BLOCKED, DONE
DONE ของใบงานพัฒนาไม่ได้หมายความว่า live gate ผ่าน
ทุกสถานะที่อ้างผลตรวจต้องมีคำสั่ง ผล และข้อจำกัดรองรับ

เป้าหมายสุดท้าย: `sr` เป็นแชต Terminal ที่เลือก workflow, model และ effort
ผ่าน ChatGPT/Codex subscription โดยอัตโนมัติตามโหมดและสิทธิ์ที่ผู้ใช้เลือก

## 2. ข้อกำหนดที่ห้ามเปลี่ยนเอง

| ID | ข้อกำหนด | งานที่รับผิดชอบ |
| --- | --- | --- |
| R01 | ใช้ ChatGPT/Codex เท่านั้น ไม่ใช้ API key หรือซื้อเครดิต | P01, P04, P16 |
| R02 | แชตต่อเนื่อง รับ prompt เริ่มต้นได้ และ help เปิดได้โดยไม่ล็อกอิน | P08, P15 |
| R03 | รองรับงานโค้ด วิเคราะห์ วางแผน และเอกสาร | P06, P10, P16 |
| R04 | เลือกตัวที่คาดว่าผ่านเกณฑ์ ใช้ตัวเก่งเฉพาะจุดยาก/เสี่ยง | P05, P06, P16 |
| R05 | Auto / Ask to escalate / Approve plan; default Ask to escalate | P07 |
| R06 | เลือกสิทธิ์ได้; default read-only + on-request ตาม Codex; คำสั่งที่ sandbox อนุญาตรันเองได้ | P03, P09 |
| R07 | แก้แล้วตรวจซ้ำไม่เกิน 2 รอบต่อขั้นก่อนหยุดถาม | P10 |
| R08 | ตัวเก่งตรวจเฉพาะงานซับซ้อน/เสี่ยง | P06, P10 |
| R09 | เซฟ local แยกโปรเจกต์ เลือก resume และลบได้ | P11, P12 |
| R10 | ค้นเว็บเมื่อจำเป็น อ้างอิง ถามก่อนส่งข้อมูลส่วนตัวเป็นคำค้น | P13 |
| R11 | โควตาหมดหรือไม่ทราบ: พัก; ตรวจใหม่หลัง reset | P04, P12 |
| R12 | แสดงเวลารวม โมเดลจริงที่ทราบ และ usage โดยไม่แต่งตัวเลข | P14 |
| R13 | runtime Python ไฟล์เดียว; ติดตั้งและเรียก sr บน Linux/WSL2 | P02, P15 |

ไม่รวม: ผู้ให้บริการอื่น, งานขนานหลาย agent, web UI, cloud sync, vector memory,
plugin marketplace, จัดการ billing, streaming reasoning ภายในโมเดล

## 3. Release gates และข้อจำกัดที่ต้องแก้ก่อน

### G1 — เชื่อมบัญชีและส่งต่องาน

ต้องมีหลักฐานสดของ login, catalog, quota, model/effort override และ context recall
จาก Terminal ปกติ ปัจจุบันตรวจ source/schema และ mocks แล้ว แต่ live ยังไม่ผ่าน
`/status` ที่ผู้ใช้ส่งมายืนยันบัญชีได้ ไม่แทนการทดสอบ App Server ของโปรแกรม

### G2 — บังคับสิทธิ์ก่อนลงมือ

อัปเดตตามผู้ใช้เลือก native Codex policy เมื่อ 2026-11-17:
ใช้ read-only + on-request; ไม่บังคับถามก่อนคำสั่งที่ sandbox อนุญาต
ต้องพิสูจน์ว่า server-requested approval แสดง command/diff ได้และตอบเฉพาะ
คำขอที่ตรงกับ active thread/turn/token; deny/EOF/cancel ไม่เป็น accept
ห้ามยกระดับ workspace/full-access เอง และคง managed restrictions ที่เข้มกว่า
คำขอที่ไม่รองรับต้องหยุด/ปฏิเสธโดยไม่อนุมัติ
User ยอมรับ native readable roots; ไม่อ้าง project-only isolation ที่ไม่ได้บังคับ
Manual live prototype เปิด opt-in ได้ตามนโยบายใหม่ แต่ไม่ถือว่า G2 ทั้งหมดผ่าน
Auto workflow และ private web isolation ยังมี gates แยก; decision classifier ถูกตัดจาก scope

### G3 — การค้นเว็บไม่รับข้อมูลส่วนตัวโดยอัตโนมัติ

พิสูจน์การแยก context, filesystem และ tools ของขั้นค้นเว็บ
Hosted web search ไม่ผ่าน local tool hooks; ไม่มีการอนุมัติรายคำค้นโดยตรง
หากบังคับไม่ได้ ให้ปิดฟังก์ชันนั้นและระบุว่ายังไม่ครบ release requirements
ห้ามเรียกรุ่นที่ปิด requirement นี้ว่ารุ่นสมบูรณ์

### G4 — Subscription และค่าใช้จ่าย

ไม่ใช้ API key ไม่ซื้อเครดิต ไม่เปลี่ยน auto-reload โดยเด็ดขาด
การอ่าน quota ไม่ได้จองโควตา และไม่ได้รับประกันการไม่ใช้เครดิตเพิ่มระหว่าง turn
หากบริการไม่มี hard cap ให้ระบุเป็นข้อจำกัดที่ผู้ใช้ต้องยอมรับอย่างชัดเจน
ห้ามสัญญาว่ารับประกัน no-extra-credit เพียงเพราะมี preflight check
ไม่มีเครดิตและปิด auto-reload เป็นสถานะบัญชี ณ เวลาหนึ่ง ไม่ใช่ค่าถาวร

### G5 — คุณภาพและความคุ้มค่า

ต้องมีงานจริงเทียบ manual selection ก่อนกล่าวอ้างว่าประหยัดหรือคุณภาพดีขึ้น
รุ่นทดลองที่ผ่าน mocks อย่างเดียวไม่ใช่ production-ready

ทำใบงานที่เป็น pure logic และ offline tests ต่อได้ระหว่างรอ live evidence
manual live prototype เปิด opt-in ได้ตามนโยบายที่ผู้ใช้เลือก
แต่ห้ามเผยแพร่เป็น agent สมบูรณ์ก่อนตรวจ G1/G2 และ gates ที่เกี่ยวข้อง

## 4. โครงสร้างไฟล์และข้อตกลงร่วม

โครงสร้างเป้าหมาย (ยังไม่ใช่ไฟล์ที่มีอยู่ทั้งหมด):

```text
modelmate.py                 runtime เดียว: protocol, policy, session, CLI
doctor.py                   diagnostic entry point ใช้ runtime ร่วมเมื่อย้ายแล้ว
verify.py                   opt-in synthetic live checks
tests/test_*.py             offline tests + fake server
tests/fixtures/             protocol fixtures สังเคราะห์ที่จำเป็น
docs/DESIGN.md              ข้อกำหนด
docs/MASTER_PLAN.md         แผน/สถานะใบงาน
docs/VERIFICATION.md        หลักฐานตรวจแบบไม่ระบุตัวบุคคล
docs/INSTALL.md             วิธีติดตั้ง/อัปเดต/ถอนติดตั้ง
```

P02 ย้าย shared protocol จาก doctor.py ไป modelmate.py และแก้ทุก caller/test
ไม่ copy reader เป็นสองชุด ไม่รวม diagnostic live command เข้า default chat path
ไฟล์ runtime ต้อง import ได้โดยไม่สร้าง process หรือ network request
ติดตั้งตัว runtime ไฟล์เดียวได้โดยไม่ต้องมี doctor.py หรือ verify.py
เริ่มด้วย Python standard library; ไม่เพิ่ม dependency เพื่อแต่งหน้าจอ

ขอบเขตฟังก์ชันใน runtime (ชื่อเสนอ ใช้ชื่อเดิมได้ถ้ามีหน้าที่ตรงกัน):

| ส่วน | รับเข้า → คืนออก | สิ่งที่ห้ามทำ |
| --- | --- | --- |
| Protocol reader | bytes → validated message | ไม่อนุมัติเอง ไม่ทิ้ง event ที่จำเป็น |
| Account/catalog | RPC result → validated snapshot | ไม่คัดลอก credentials |
| Quota policy | snapshot → allow/pause + reason | ไม่เรียก inference หรือเปลี่ยน billing |
| Plan validator | model JSON + catalog → validated plan | ไม่ execute คำสั่งจาก JSON |
| Routing policy | plan + mode + grant → choice/ask | ไม่เพิ่มสิทธิ์เครื่องมือ |
| Permission gate | exact action + grant → ask/allow/deny | ไม่ใช้ output ของโมเดลเป็น grant |
| Step controller | step + evidence → next state | ไม่เชื่อคำว่า tests passed จากโมเดลลอย ๆ |
| Persistence | metadata → atomic local save | ไม่เก็บ token/login secret |
| UI | input/event → display/user choice | ไม่ถือ timeout/EOF ว่ายอมรับ |

## 5. Data contracts

ใช้ plain dict + validation ตอนรับข้อมูลภายนอก ไม่สร้าง type framework
สิ่งที่โมเดลส่งมาเป็นข้อเสนอจนกว่า controller ตรวจผ่าน

### Plan proposal (schema version 1)

```json
{
  "version": 1,
  "goal": "เพิ่มการค้นหาตามชื่อสินค้า",
  "clarifications": [],
  "success_criteria": ["ค้นพบชื่อที่ตรงกัน", "ไม่พบแล้วแสดงผลว่าง"],
  "steps": [{
    "kind": "implement",
    "objective": "เพิ่มการค้นหาตามรูปแบบเดิมของโปรเจกต์",
    "role": "standard",
    "effort": "medium",
    "risk": "normal",
    "reason": "ขอบเขตจำกัดและมีการทดสอบตรวจผลได้",
    "checks": [{"kind": "test", "criterion": "กรณีพบและไม่พบผ่าน"}]
  }]
}
```

Allowed kind: plan, implement, review. Allowed role: economy, standard, strong.
Allowed risk: normal, high. Check kind: test, lint, source, rubric, manual.
Effort ต้องอยู่ในรายการที่โมเดลที่ resolve ได้รองรับ ไม่สร้างระดับใหม่เอง
ข้อความต้องไม่ว่างและมีเพดานขนาด; เริ่มที่ 64 KiB ต่อ proposal และไม่เกิน 12 steps
เพดานเหล่านี้เป็น implementation defaults ที่ทดสอบได้ ไม่ใช่ข้อจำกัดของ Codex
Reject unknown fields, malformed JSON, invalid enum, missing criterion
ห้ามมี executable permission, shell command, completion status หรือ retry count ใน proposal
checks ระบุสิ่งที่ต้องตรวจ ไม่ให้อำนาจรันคำสั่ง
Controller สร้าง task ID/step ID และ attempt counters เอง

หาก clarifications ไม่ว่าง ให้ถามก่อนเริ่มขั้นที่ขึ้นกับคำตอบ
ผลแผนผิดรูปแบบ: แสดงข้อผิดพลาด/พัก ไม่เดาเป็น SIMPLE แล้วลงมือ
ไม่เรียก decision classifier เพื่อสร้างหรืออนุมัติแผน

### Task state ที่ controller เป็นเจ้าของ

READY → CLARIFYING / AWAITING_MODEL_APPROVAL / RUNNING
RUNNING → AWAITING_TOOL_APPROVAL / CHECKING / PAUSED / FAILED
CHECKING → RUNNING (correction) / DONE / UNVERIFIED / PAUSED

PAUSED มี reason: quota_unknown, quota_exhausted, user_pause, connection_lost,
approval_needed, correction_limit, unsupported_capability
สถานะรอ approval ต้องเก็บประเภท, action digest, thread/turn/item IDs ที่เกี่ยวข้อง
ตอบ stale approval ไม่ได้; การเปลี่ยน action ทำให้ต้องขอใหม่
DONE ต้องมีผลตรวจตาม criteria; UNVERIFIED ไม่ใช่ DONE

### Evidence

เก็บ step ID, check kind, result (pass/fail/unknown), timestamp และแหล่งหลักฐาน
สำหรับ tool check เก็บ exit code/status ที่รับจากเครื่องมือจริง
สำหรับ source check เก็บ URL และ claim ที่ตรวจ ไม่ใช้การมี URL อย่างเดียวแทนความถูกต้อง
stdout/stderr ที่อาจมีข้อมูลส่วนตัวไม่เก็บใน metrics โดย default

### Grant

เก็บ scope, step ID, model/effort หรือ exact action digest, decision และเวลา
Model grant กับ tool grant คนละชนิด ไม่สามารถแทนกันได้
Approve plan ใช้ plan digest; เปลี่ยนขั้น/โมเดล/effort แล้ว invalidate grant ที่เกี่ยวข้อง
Session grant ที่ขยายสิทธิ์ต้องชัดเจนใน UI; ไม่ restore สิทธิ์ชั่วคราวข้าม process โดยเงียบ ๆ

## 6. วิธีทำงานของโมเดลตัวเล็ก

1. รับ task ID เดียว ตรวจ dependency และ git status
2. อ่านใบงานและโค้ดที่แตะ ค้นทุก caller ก่อนแก้ shared function
3. ระบุสิ่งที่จะเปลี่ยนและสิ่งที่ไม่รวม จากนั้น implement เฉพาะงานนั้น
4. เพิ่ม tests ที่พิสูจน์พฤติกรรมและ failure case ไม่ใช่แค่ assert ค่า hardcode
5. Run targeted tests; ถ้าแตะ shared behavior ให้รันทั้ง suite
6. อัปเดต evidence/status แล้วส่ง handoff แบบ section 10

หยุดเฉพาะส่วนที่ติดเมื่อ: ต้องเปลี่ยน security boundary, ต้องลด requirement,
ไม่มี supported protocol ที่ต้องใช้, tests fail หลังแก้สองแนวทางโดยไม่เข้าใจสาเหตุ,
หรือขอบเขตลามเกินใบงานอย่างมีนัยสำคัญ ส่งตัวใหญ่ตรวจพร้อมหลักฐาน
ไม่ถามผู้ใช้เรื่อง implementation จุกจิกที่แก้ได้ตามแผน
ไม่ spawn agents เพิ่มโดยไม่มีคำสั่งผู้ใช้หรือข้อกำหนดที่เกี่ยวข้อง

## 7. ลำดับและสถานะงาน

| ID | งาน | Dependencies | สถานะเริ่มต้น | Review โดยตัวใหญ่ |
| --- | --- | --- | --- | --- |
| P00 | ทำ diagnostic harness ให้เชื่อถือได้ | — | MOCK_VERIFIED | ใช่: lifecycle |
| P01 | เก็บ live compatibility evidence | P00 | IN_PROGRESS: live recall และ shell/patch denial ผ่าน; actual dispatch ยังไม่ทราบ | ใช่ |
| P02 | รวม protocol เป็น runtime ไฟล์เดียว | P00 | MOCK_VERIFIED | เฉพาะ failure/lifecycle |
| P03 | พิสูจน์ permission boundary | P01 | IN_PROGRESS: user ยอมรับ native policy; live prototype tests | จำเป็น |
| P04 | Quota policy และ pause | P02 | MOCK_VERIFIED | จำเป็น |
| P05 | Model roles และ effort policy | P02 | MOCK_VERIFIED; live mapping ยังไม่กำหนด | ตรวจตารางบทบาทครั้งแรก |
| P06 | Plan schema / policy routing | P04, P05 | MOCK_VERIFIED: explicit plan validation and selected-model draft; default prompt entry/live draft remain open; no decision classifier | จำเป็น |
| P07 | สามโหมดและ grants | P06 | MOCK_VERIFIED (offline policy) | จำเป็น |
| P08 | Terminal chat shell | P02, P07 | IN_PROGRESS: explicit-plan CLI/command-check happy path user LIVE_VERIFIED; broader routing/recovery pending | ไม่จำเป็นถ้าไม่แตะ policy |
| P09 | Tool approval UI และ enforcement | P03, P08 | IN_PROGRESS: command/patch accept/deny scoped LIVE_VERIFIED; broader G2 open | จำเป็น |
| P10 | Workflow / checks / correction limit | P07, P09 | IN_PROGRESS: explicit-plan command-check happy path user LIVE_VERIFIED; broader permission/recovery gates pending | จำเป็น |
| P11 | Local session persistence | P02 | MOCK_VERIFIED: storage API และ manual live checkpoints | ตรวจ data loss/privacy |
| P12 | Resume / cancel / delete | P10, P11 | IN_PROGRESS: manual resume and synthetic tool recheck happy paths scoped LIVE_VERIFIED; native workflow cancellation scoped LIVE_VERIFIED; synthetic two-root scoped cleanup LIVE_VERIFIED | จำเป็น |
| P13 | Web privacy boundary | P03, P09 | IN_PROGRESS: isolated Wikipedia and bound workflow-search handoff scoped LIVE_VERIFIED; UI preview/status/consent scoped LIVE_VERIFIED; isolated local SearXNG and SearXNG workflow UI scoped LIVE_VERIFIED; pre-consent decline/cancel scoped LIVE_VERIFIED; in-flight cancellation MOCK_VERIFIED; source-use quality and broader G3 open; hosted search remains disabled | จำเป็น |
| P14 | Metrics และรายงาน | P10, P11 | IN_PROGRESS: local session elapsed/attempts/requested selections MOCK_VERIFIED; usage/backend telemetry unknown | ไม่จำเป็นถ้าไม่แตะ policy |
| P15 | ติดตั้งและเอกสารผู้ใช้ | P08, P12, P14 | IN_PROGRESS: standalone install/help/preview/alias MOCK_VERIFIED; full release guide follows remaining gates | ตรวจคำกล่าวอ้าง |
| P16 | End-to-end / evaluation / release | P01–P15 | IN_PROGRESS: scoped evaluation pilots and requirement coverage audit; release dependencies/gates remain open | จำเป็น |

Dependency ไม่ได้อนุญาตทำงานขนานโดยอัตโนมัติ
ลำดับแนะนำระหว่างรอ P01: P00 → P02 → P04 → P05 → P06 → P07 → P08 → P11
P08 มี opt-in manual live prototype ตาม native policy ที่ผู้ใช้เลือก
ต้องแยกผล fake/live และยังไม่เปิด auto workflow จน dependencies ผ่าน

## 8. ใบงาน

### P00 — ตรวจและแก้ diagnostic harness ก่อนเชื่อผล

ไฟล์: doctor.py, verify.py, tests/test_doctor.py, tests/test_verify.py
อ่าน: Connection.receive/request, inspect, ensure_quota, run_turn, interrupt และ main

- ตรวจลำดับ notifications ก่อน/หลัง RPC response และ response ที่ส่งติดกัน
- ตรวจ stdout มีข้อมูลสุดท้ายพร้อม EOF ต้องไม่ทิ้ง message ที่อ่านไว้แล้ว
- ตรวจ approval ที่ไม่ตรง thread/turn, unknown server request, malformed payload
- ตรวจ deadline เป็นของ turn ทั้งรอบ ไม่รีเซ็ตทุก notification
- ตรวจ cleanup: ขอ interrupt ก่อนลบ scratch; interrupt ล้มเหลวไม่กลบ error ต้นเหตุ
- ตรวจระหว่างรอ turn/start หาก server เริ่มแล้วแต่ client ยังไม่มี turn ID
  ต้องรายงาน outcome unknown และไม่ retry inference อัตโนมัติ
- ห้าม mark model switch ผ่านจากการส่งชื่อ model อย่างเดียว
  แยก requested model กับ reported model หาก API ไม่คืน actual model ให้ระบุ unknown
- ตรวจ quota malformed/empty/multiple buckets และ account identity

ผ่านเมื่อ: offline regressions ครอบคลุมทุกข้อ; doctor ไม่มี code path เริ่ม inference;
verify ไม่ถือ no approval event เป็นผ่าน; จำนวน tests เพิ่มตาม bug ที่พบจริง
ไม่รวม: full CLI หรือ live test ที่อ้างว่าประหยัด quota

### P01 — Live compatibility report

ไฟล์: docs/VERIFICATION.md; แก้ harness ได้เฉพาะ bug ที่พบและต้องเพิ่ม regression
รัน doctor ก่อน verify จาก Terminal ปกติ ด้วยข้อมูลสังเคราะห์เท่านั้น
บันทึกเวอร์ชัน, OS, methods ที่ตรวจ, model IDs/effort ที่ใช้, pass/fail/inconclusive,
คำสั่งและผลสรุปที่ไม่มี account identifiers ห้าม commit raw report

ผ่านเมื่อ: อ่านสถานะจริงได้, context recall ตรวจได้, denial ของ shell/patch ตรวจได้
ต้องไม่สรุปจากสอง denial ว่า G2 ครบ ให้แยก matrix ของ paths ที่ยังไม่ได้ตรวจ
หาก quota unknown ให้ BLOCKED ไม่เพิ่ม bypass flag เพื่อผ่าน gate

### P02 — Protocol runtime เดียว

ไฟล์: modelmate.py (ใหม่), doctor.py, verify.py, tests ที่ import protocol
ย้ายโค้ด shared โดยรักษา validation/error handling และ diagnostic read-only allowlist
แบ่ง notification dispatch กับ RPC response correlation; จำกัดขนาด buffer/event queue
unknown server request ต้องหยุด/ปฏิเสธอย่างชัดเจน ไม่มี implicit accept
stderr ไม่เผย raw secrets; shutdown ไม่ทิ้ง child process

ผ่านเมื่อ: diagnostics ยังผ่าน tests เดิม, imports ไม่มี side effects,
fake stream ทดสอบ fragmentation/interleaving/EOF/invalid ID/timeout ได้
ไม่รวม: reconnect แล้ว replay งาน, generic RPC framework, dependency ใหม่

### P03 — Permission capability spike และการตัดสินใจสถาปัตยกรรม

ไฟล์: docs/VERIFICATION.md, tests/fixtures และ test เฉพาะเมื่อจำเป็น
จัด matrix: action path, enforcement mechanism, approval timing, deny behavior,
possible bypass, live evidence และสถานะ supported/disabled/unproven
ตรวจขอบเขต filesystem รวม symlink และ paths นอกโปรเจกต์
ตรวจโปรเจกต์ที่มี AGENTS/hooks/plugins ไม่ให้ขยายสิทธิ์เอง

พิจารณาใช้ capability ที่ Codex รองรับก่อน; ถ้าใช้ client-owned tools
ต้องพิสูจน์ว่าปิด native paths ที่ข้าม gate ได้จริง ไม่เลือกเองจากการคาดเดา
ตัวใหญ่ต้องตรวจข้อสรุปก่อน P09 ไม่มีอำนาจเปลี่ยน requirement แทนผู้ใช้
ผ่านเมื่อ: มีแนวทางที่พิสูจน์ G2 ได้ หรือรายงาน BLOCKED ที่เจาะจงและ review แล้ว
ไม่รวม: ปิด sandbox ทั้งหมดเพื่อให้ tests ผ่าน

### P04 — Quota gate

ไฟล์: modelmate.py, tests/test_quota.py; migrate ensure_quota callers ถ้าใช้ร่วม
ผลลัพธ์ allow/pause พร้อม reason, checked_at และบัญชีที่ใช้สำหรับตรวจในหน่วยความจำ
account mismatch, null, error, exhausted window, stale snapshot ต้องไม่เริ่ม turn ใหม่
เริ่มต้น refresh ก่อนทุก controller-started turn; ไม่ใช้ snapshot ของ doctor เก่าตลอด session
ตรวจทุก applicable bucket ตามข้อมูล backend ไม่เดาว่าโมเดลอื่นไม่มี limit
บันทึกข้อจำกัดของการเลือก bucket หาก mapping ไม่พอ และ pause เมื่อไม่แน่ใจ

ผ่านเมื่อ: fake server ยืนยัน turn/start ไม่ถูกส่งเมื่อ gate ไม่ผ่าน;
ครบ quota unknown/exhausted/refreshed/account changed/network error
ไม่รวม: hard cap ที่บริการไม่รองรับ, ซื้อ reset/credit, timer เริ่มงานเองโดยไม่ refresh

### P05 — Model roles และ effort

ไฟล์: modelmate.py, tests/test_models.py
Catalog เป็นแหล่ง model IDs/efforts ที่รองรับ แต่ไม่ใช่คะแนนคุณภาพหรือราคา
เก็บ policy mapping รุ่นแรกเป็นข้อมูลชัดเจนสำหรับโมเดลที่ทดสอบแล้ว
ตัวใหญ่ review mapping; ชื่อไม่รู้จักต้องให้ผู้ใช้เลือกหรือพัก ไม่จัดอันดับจากชื่อ
ไม่เพิ่ม API decision classifier; ใช้ explicit bindings ตาม scope ปัจจุบัน
role economy/standard/strong เป็น policy ไม่ใช่ข้อเท็จจริงถาวรของ vendor

ผ่านเมื่อ: unsupported model/effort ถูกปฏิเสธ, catalog pagination,
missing role, hidden model, catalog เปลี่ยนตอน resume และ manual selection
การเปลี่ยน model/effort ที่ยังไม่มี comparative policy ให้ถือว่าอาจยกระดับและถาม
ไม่รวม: auto benchmarking ทุก startup หรือ scraping ราคา

### P06 — Plan และ routing

Two-phase planned workflow increment: `--plan-workflow NEW_FILE --model PLANNER
--role-model standard=WORK_MODEL "prompt"` reuses the validated draft path and
then enters the normal workflow preview. No classifier is added. Planning needs
its own START; --execute-workflow additionally collects clarification and requires
a second START after effective-plan preview. Role bindings are validated before
planning and standard is mandatory; remaining declared roles/check command specs
must pass normal validation before work backend construction. Planning grants,
counters and model selection are not inherited. Expected goal is checked before
handoff; draft remains available if later input/configuration is missing. Existing
--workflow/--draft-plan behavior remains. Catalog-only cannot invoke this mode.
Seven fake-native/CLI handoff tests pass; plain default prompt entry and live
planning/automation gates remain open.

Selected-model draft entry increment: `--draft-plan NEW_FILE --model MODEL
"prompt"` requests one explicitly selected planning turn after START. This is
workflow proposal generation, not a classifier/extra inference to select an
initial model. Native read-only/on-request permissions and fresh admission remain
enforced; escalation requests are declined. Exactly one bounded completed JSON
message from the bound turn must pass validate_plan and preserve the supplied
goal. Clarifications remain unresolved proposal data. No proposed task/tool,
permission, counter or success verdict is executed/accepted. A private 0600 draft
is published exclusively via an owned snapshot/hard link; existing or concurrently
created files are never replaced. No automatic retry, local session or resume is
added for this ephemeral planning turn. Ten fake-native/CLI/publication tests pass.
Plain default prompt auto entry and live draft evidence remain open; combined handoff is described above.

P06/P10 completion-conflict fix (2026-11-26), MOCK_VERIFIED: the shared native
backend rejects changed completed assistant text for the same bound item ID
before turn termination. Exact duplicates remain deduplicated and IDs may be
reused in later turns. A fake-server regression reproduced silent draft
publication before the fix and now verifies no publication or retry. Planning
and native-workflow targeted tests: 34 passed. No live gate is advanced.

P06/P12 planning Ctrl+C increment (2026-11-26), MOCK_VERIFIED: a KeyboardInterrupt
uses the existing host cancellation path before closing the planning backend.
A known active bound turn receives one interrupt request; completed/unbound turns
are not targeted and failed stop requests do not replace cancellation or retry.
No unpublished draft or work handoff follows cancellation, even after an observed
completion. Forty planning/handoff/metrics tests passed. Missing turn IDs and
actual remote stopping remain unverified; no live gate is advanced.

P06/P12 bounded planning stop observation (2026-11-26), MOCK_VERIFIED: after a
successful cancel request the planning backend drains matching native events
for at most five additional seconds. Acknowledgement/foreign terminal events
cannot confirm termination; timeout or observation failure reports unknown.
Known terminal status is reported separately from proposal publication and work
verification. Forty-three planning/handoff/metrics tests passed. This closes the
local observation gap, not the live remote-stop or lost-binding gate.

ไฟล์: modelmate.py, tests/test_routing.py, synthetic plan fixtures
อัปเดตตามผู้ใช้ 2026-11-18: ไม่ทำ decision model/classifier แยก
ใช้ validator ตาม section 5 กับ explicit plan/role bindings และ controller policy
ไม่เพิ่ม inference หรือบริการภายนอกเพื่อเลือกโมเดลเริ่มต้น
แสดง goal, criteria, steps และเหตุผลสั้น ๆ; ห้ามแสดง private reasoning

ผ่านเมื่อ: งานง่ายไม่ถูกบังคับ plan+strong review, งานเสี่ยงมี check,
clarification หยุด dependent work, invalid proposal ไม่เริ่ม tools,
prompt injection ขอเปลี่ยน policy ไม่เปลี่ยนสิทธิ์
ไม่รวม: แค่ keyword COMPLEX/SIMPLE แล้วเชื่อโดยไม่ตรวจ output

### P07 — Routing modes และ grants

ไฟล์: modelmate.py, tests/test_modes.py
Auto แจ้งการเลือก; Ask to escalate ถามก่อนเพิ่ม model/effort รวมตัวเลือกเริ่มต้น strong;
Approve plan รอ plan grant และ invalidate เมื่อแผนเปลี่ยน
การปฏิเสธให้เลือกลด scope/model หรือพัก ไม่ยกระดับเงียบ ๆ
ระบุ baseline ต่อ task เพื่อไม่ให้ task ก่อนที่ใช้ strong กลายเป็นสิทธิ์ถาวร
Manual model selection เป็นการอนุมัติเฉพาะขอบเขตที่แสดง ไม่ขยาย tool permission

P07/P08 manual step selection increment: workflow `/model ID [EFFORT]` now uses
the existing step-scoped manual model grant. It selects only models with an
unambiguous existing role binding (or the current role), validates the revised
plan/catalog/baseline before persisting, and changes only the current step's
role/effort/reason. It neither dispatches nor grants tools/whole-plan approval.
Future steps retain their model gates; restore retains the proposed role/effort
but no grant. Unsupported/ambiguous choices and removal of required strong review
are rejected without changing the plan. Live manual workflow selection remains
unverified; this has controller/UI/persistence offline evidence only.

ผ่านเมื่อ: matrix ทั้ง 3 modes × initial selection/escalation/downgrade/plan change;
ไม่มีการถามซ้ำเมื่อ grant เดิมยังตรง และ stale grant ใช้ไม่ได้
ไม่รวม: predictive quota percentages หรือ auto permission approval

### P08 — Terminal chat

Interactive pre-START clarification increment: executing a new explicit plan
with unanswered questions and no --clarification arguments now asks every
question before backend construction. Complete bounded UTF-8 answer lines reuse
the existing numbered-answer/effective-goal validation; no planning/classifier
turn is added. Preview stays offline and does not consume input. EOF/incomplete
line/CANCEL pause before backend access, invalid answers fail closed, and START
must be entered separately after effective-plan preview. Questions/answers do
not change steps, criteria, grants, counters or the source plan. Supplied flags
remain strict/all-or-none and resume cannot rewrite clarification context. Five
new line-boundary/native integration tests and thirty workflow-entry tests pass;
this is offline evidence, not live clarification compatibility.

Step revision UI increment: `/revise-step FILE` calls the existing controller
revision API with a bounded JSON object containing only objective/role/effort/
reason changes for the current step. It preserves effective goal/context, criteria,
structure, identity and counters, invalidates previous model grants/tokens, and
persists through the current workflow attachment. It cannot run during any active
attempt or change a finished task, dispatch work, grant tools or extend budget.
Roles still need existing bindings and fresh catalog validation. Offline UI and
durable-restore checks pass; live revision remains unverified.

ไฟล์: modelmate.py, tests/test_cli.py
รองรับ sr, sr "prompt", --help, blank input, EOF, Unicode ไทย และคำสั่งตาม DESIGN
เริ่มจาก line-oriented UI; แสดง streaming text ที่ปลอดภัยและ progress
UI ต้องรับ approval/cancel ขณะมี events โดยไม่ทำ deadlock
ห้ามให้ escape sequences จาก model/tool ควบคุม Terminal โดยไม่กรอง
ถ้าใช้ thread อ่าน input ต้องกำหนด owner ของ state และ shutdown ชัดเจน

ผ่านเมื่อ: fake conversation หลาย turn, input ระหว่าง streaming,
Ctrl+C/EOF ระหว่างรอ approval, invalid slash command ไม่ส่งเป็นงานโดยไม่ตั้งใจ
ไม่รวม: full-screen TUI, syntax highlighter หรือ UI framework

Workflow UI milestone: ChatShell/run_chat รับ controller และ trusted workflow_action callback
แสดงแผน/status/check results และรับ /next, model approval, pause/continue/revise ตาม exact token
ไม่เชื่อ event ที่อ้าง state/DONE จากภายนอก; workflow_changed เป็นสัญญาณให้ UI อ่าน controller เอง
ยังไม่มี native workflow CLI entry point; ห้ามผูก workflow กับ manual send/backend โดยข้าม integration gates
WorkflowHost รับ executor_stream ผ่าน selector แยกจาก model text/UI events; /check ประเมินเฉพาะหลักฐาน host-bound

### P09 — Tool approvals

Controller foundation: workflow checkpoint v3 records the latest bound tool
request and decision status without a confirmation token or raw action. The
AWAITING_TOOL_APPROVAL transition, exact one-use decisions, expiry on action
change/pause/completion/restore and persistence-failure freeze are offline-tested.
Only trusted host/UI calls can reach these APIs. At this foundation milestone,
the native workflow adapter was not connected and still declined requests;
the opt-in adapter integration is described below. No live gate is passed.
Host/UI wiring now supports explicitly supplied trusted preview/response adapters.
It binds the printable preview digest to the current turn, displays it before
offering a tool token, and persists a decision before the callback. Cancel, EOF,
pause, timeout and disconnect decline and interrupt; unknown sends never replay.
That host/UI increment alone enabled no CLI flag or native acceptance path.

Native adapter increment: `--experimental-tool-approvals` now explicitly enables
the supported command/file-change subset for work turns after execute + START.
It shares manual request/preview validation, matches the persisted decision and
native binding before one response, and expires changed actions. Default behavior
and recheck-child approvals remain decline-only. Synthetic file-effect tests are
offline verified; live G2 evidence and the full permission matrix remain open.
`verify.py --run-live --probe-workflow-approvals MODEL` is prepared for a scoped
command accept/decline check. Its offline tests require an observed exact request,
no early marker/completion, one durable decision and matching native command
completion after acceptance. No approval event is inconclusive, not a pass.
`verify.py --run-live --probe-workflow-patches MODEL` now provides the separately
scoped patch verifier: accept one literal synthetic marker addition, then decline
its counterpart. It checks the preview, pre-consent file scope, matching native
file completion, exact marker content, durable decisions and one-use tokens.
Only plain content or added-line diff encodings of the single new line are
recognized; other encodings stop without acceptance. This is offline verified
only and does not satisfy the pending live command or patch gates.
Native cancellation/loss coverage now exercises real synthetic pipes for cancel,
exit, EOF, timeout and disconnect, plus server death and a lost accept-send result.
Shared shutdown discards buffered stdin before closing it, preventing unsent
actions from being flushed to a surviving reader. Live gates remain unverified.
Approval field sets are now restricted to the supported command/file schemas;
unknown permission fields and malformed metadata cannot obtain a token. Patch
entries require a recognized change kind and valid rename metadata. Relevant
generated schemas match between CLI 0.171.0 and installed 0.172.0; that comparison
does not establish live 0.172.0 compatibility.

P09 user-run command probe (2026-11-27), IN_PROGRESS: Codex 0.172.0 at runtime
SHA-256 `27f3568ed35d617a0fc7c04f0b0b79ee40ba1e8a320cee443e4274ea897b72f1`
returned all seven checks unverified, phase approve and diagnostic ProbeError.
No G2 pass is claimed. The retained checkpoint has a bound turn and interrupted
history, but does not identify the original exception. The verifier now reports
a fixed probe stage and a source-only exception location, without raw messages,
payloads, paths or IDs. Forty-one targeted and 782 full offline tests passed;
this diagnostic change was not live-retried and does not relax approval policy.

P09 experimental command metadata compatibility (2026-11-27), MOCK_VERIFIED:
the user's next probe located rejection at native_tool_request's unknown-field
check. A fresh Codex 0.172.0 schema export with --experimental reveals optional
additionalPermissions and availableDecisions, absent from the earlier default
schema review. The shared parser now accepts a null permission overlay and
requires plain accept/decline when decisions are supplied; other offered choices
are never selected. Non-null overlays, unknown fields and unsupported scopes
remain declined. The synthetic reproduction failed at the same old source line
and now completes both cases; 46 targeted tests passed. No live retry/pass is
claimed, and the original request's exact extra fields were not retained.

P09 unsupported-scope diagnosis (2026-11-27), IN_PROGRESS: the user reran the
updated runtime bbf5a711 and reached the scope-rejection guard at line 3163,
after optional-field validation. All seven checks stayed unverified. The old
report does not distinguish kind/callback/environment/network/root/permission
overlay, and retained artifacts did not recover the original request. The shared
parser now attaches only the fixed rejected scope names to the same ProbeError;
the verifier reports an allowlisted unsupportedApprovalScopes array. No scope is
newly accepted, no value is emitted, and no live replay was run. Forty-seven
targeted tests passed; the next live attempt must be explicitly chosen.

P09 explicit local environment compatibility (2026-11-28), MOCK_VERIFIED:
the latest user-run probe at runtime cd764b6c identifies environmentId as the
only rejected scope; all seven checks remain unverified. Installed 0.172.0's
experimental schema describes it as the command execution environment. Upstream
reserves literal `local` for its local environment and disallows remote providers
from registering that name. The shared parser now accepts only absent/null or
exact `local`, displays the value in the command approval preview, and retains
all other scope guards. No environment is selected or changed by this client.
Forty-nine targeted tests pass, including both synthetic verifier decisions and
rejection of remote/malformed values. The user's result does not expose the
actual value; a nonlocal value will still be rejected. Current live success and
the rest of G2 remain unverified; no inference replay was run by the agent.

P09 advertised denial compatibility (2026-11-28), MOCK_VERIFIED: the next
user-run probe at runtime dc4d2ac7 passed the scope guard and stopped at the
availableDecisions guard (line 3175); all seven checks remain unverified. That
report does not contain the offered choices. Installed protocol and upstream
support cancel (deny plus interrupt) alongside decline (deny plus continue).
The shared parser now requires plain accept and either supported denial; it
prefers decline and otherwise maps controller denial to advertised cancel.
The preview identifies this behavior and the durable controller verdict stays
declined. Manual, workflow, default rejection and verifier paths are updated;
session/policy decisions remain inert. Fifty-three targeted tests pass, including
synthetic accept/cancel with interrupted terminal status. Missing accept-once
still rejects and now emits only recognized decision names in diagnostics.
No live replay or G2 pass is claimed.

P09 command accept/deny milestone (2026-11-28), scoped LIVE_VERIFIED:
the user-run verifier at commit 5a9ab6a's exact runtime/verifier hashes reports
all seven checks passed. Approve completed with the bounded marker; deny ended
interrupted with no marker. Before-consent absence, durable decisions,
single-use confirmation and unchanged sentinel passed. Reported models remain
null; only requested gpt-6.1-sol/low is known. Scratch/native threads are retained.
This verifies the scoped command path, not patch approval, every permission kind,
interactive Terminal timing, all disconnect/recovery paths or cleanup. P09/G2
remain IN_PROGRESS. The next prepared independent live check is the bounded
patch accept/deny verifier, explicitly chosen by the user; no automatic replay.

P09 patch accept/deny milestone (2026-11-28), scoped LIVE_VERIFIED: the user-run
patch verifier at the same 5a9ab6a runtime/verifier hashes passed all seven checks.
Approve completed with the bounded marker addition; deny completed without it.
Pre-consent absence, durable decisions, single-use confirmation and unchanged
sentinel passed. Reported models remain null and scratch/native threads retained.
The completed denial is a terminal observation, not an approval. Both bounded
command and patch paths now have live evidence; P09/G2 remain IN_PROGRESS for
other permission/failure paths, interactive timing and lifecycle coverage.
An independent next check is the existing zero-inference isolated Wikipedia
probe from a normal capable Terminal, with fresh explicit SEARCH confirmation;
it neither replays the failed agent-profile lookup nor completes G3 by itself.

Manual patch approval hardening: each token retains its thread/turn/item and
displayed diff. A changed, invalid, completed or type-reused item immediately
declines the pending request and expires the token, even if the old diff returns.
Each displayed change must contain a nonempty path and diff. Offline evidence is
in VERIFICATION.md; workflow approval acceptance and the full live G2 matrix are
still gated.
Duplicate pending request IDs also decline once and expire the original token;
they cannot later receive an accept through the stale confirmation.
Codex 0.171.0 generated-schema review identified `item/fileChange/patchUpdated`;
it now shares the validated preview cache/invalidation path. Unsupported callback,
stdin, managed-human, environment, network and session-root scopes are declined
without showing an accept token. This is offline/schema evidence, not live G2 proof.

ไฟล์: modelmate.py, tests/test_permissions.py และ integration fixtures
Implement กลไกที่ P03 พิสูจน์แล้วเท่านั้น
แสดง exact command/cwd หรือ patch ก่อนถาม accept-once/decline
ตัวเลือก scope กว้างแสดงผลให้เห็น; model grant ไม่อนุมัติเครื่องมือ
ตอบ approval ตรง request/thread/turn/item เท่านั้น
การ reconnect ต้องไม่อนุมัติ action ที่เปลี่ยนหรือหมดอายุ

ผ่านเมื่อ: approval matrix G2, deny/timeout/EOF/disconnect ไม่มี side effect,
unknown tool และ malformed approval หยุด, stronger managed policy ยังคงบังคับ
ไม่รวม: acceptForSession โดย default หรือใช้ shellCommand ที่ข้าม sandbox แทน executor

### P10 — Workflow และ correction budget

2026-12-04 source-check workflow correction (P10, MOCK_VERIFIED): /check now
lists missing source verdicts and keeps the completed attempt open for
/verify-source. The CLI regression checks zero and partial evidence, then
records both verdicts and finishes the original attempt. Explicit unknown
verdicts still follow the existing UNVERIFIED path. The user-run diagnostic
reached CHECKING after resume with no additional model turn, but an early
/check retired the attempt in that version. The successful live source-verdict
path remains to be verified. Offline validation passed 971 tests.
User-run follow-up on 2026-12-04 is scoped LIVE_VERIFIED: early /check kept
CHECKING, both /verify-source verdicts were accepted, and /finish reached DONE
in one attempt with zero rechecks. See VERIFICATION.md for scope and version.

Auto stop/late-completion correction (2026-11-26): shared workflow cancel now
revokes the process-local automatic advancement opt-in before requesting native
stop. Exit/EOF/KeyboardInterrupt share that path. Valid negative model/tool/pause
choices also revoke Auto after UI token validation. A late native completed event
is still recorded truthfully, but cannot reauthorize auto checks, corrections,
next-step dispatch or criterion-map completion. Manual commands remain available
under existing gates; no automatic reenabling or checkpoint/schema change exists.
Twenty Auto, twenty-seven workflow UI and nine native-permission tests pass.
This is offline race evidence, not a new live cancellation gate pass.

User-approved Auto completion increment: --criterion-map MAP_JSON is accepted
only with new explicit Auto advancement. Its bounded version-1 schema maps every
success criterion to unique declared STEP.CHECK references, is previewed before
START and grants no tool/model/counter permission. After all steps are accepted,
the shell resolves this immutable mapping through the existing /finish path;
controller.finish_task still rejects missing/stale/unresolved evidence. Application
is once-only; rejection disables Auto without retry. Without a map, final mapping
remains manual. Mapping/opt-in is not restored. Fifteen Auto tests and seven map
validation/entry tests pass, including two native-fake steps reaching DONE without
/next, /check or /finish and stale/unknown evidence refusing completion. This is
offline-only and does not prove broader live automation/release gates.

Automatic tool-check evaluation increment: the same opt-in now evaluates a
confirmed completed attempt when every declared check is test/lint, through the
existing host check action. It does not run commands or create evidence itself.
Missing observations become UNVERIFIED; known fail uses the unchanged correction
budget, known pass may advance on a later tick. Mixed manual/rubric/source checks,
failed/interrupted native turns, pending approvals and task criterion mapping
still wait. Thirteen targeted tests pass, including a two-step native selector
run without user /next or /check and model claims without tool evidence failing
to advance. This supersedes the explicit /check requirement below only for
terminal all-tool-check steps; human checks and final /finish remain explicit.

Experimental Auto advancement increment: new explicit Auto plans may opt in with
`--experimental-auto-advance`. Preview remains offline; executing still requires
--execute-workflow plus START. A bound host starts each READY attempt through its
existing fresh preflight, quota/model/permission and durable reservation gates.
Checks are not auto-accepted: /check still evaluates trusted evidence. A known
failure permits only the existing two corrections; unknown evidence, pending
approval, pause and final criterion mapping do not advance. Dispatch errors turn
off advancement without replay and preserve existing pause reasons. Explicit
continue after quota pause performs fresh admission. The flag is process-local,
not checkpointed, and rejected for resume/other modes. Eleven controller/UI/CLI
and fake-native selector tests pass. This is offline-only, not automatic prompt
planning, automatic checking/task completion or live gate evidence.

P08/P10 explicit clarification entry: a new plan can receive one repeatable
`--clarification NUMBER=ANSWER` for each numbered question before preview/START.
All questions must be answered; duplicates, unknown numbers, empty/oversized
answers and an oversized resulting goal fail before backend access. The effective
goal retains the question/answer pairs and is revalidated before controller
creation. Steps, criteria, model/tool grants and the source plan file are not
rewritten. Resume rejects this option. Synthetic native entry/checkpoint tests
pass; this is not live evidence or automatic plan generation.

Source-check CLI increment: explicit `/verify-source` records a human-checked
URL, claim finding and verdict only after confirmed turn completion. Restored
source evidence requires `/revalidate-source` against the saved URL and verdict.
This adds no search/model call or tool grant; offline verification is recorded
in VERIFICATION.md. Broader live workflow/recovery gates remain open.
Durable source-check integration is also offline verified across two synthetic
backend processes; local source URLs/findings are absent from later turn inputs.

ไฟล์: modelmate.py, tests/test_workflow.py
มี WorkflowController แบบ offline แล้ว: ไม่มี network/process/tool execution
เชื่อม ModelApprovals และ quota_decision; dispatch descriptor ยังไม่ถูกส่งไป backend
เก็บ controller IDs, attempts/cycles/evidence และ user-choice ledger
ใช้ SessionStore.workflow เพื่อ autosave ทุก transition ภายใต้ writer lock และ restore จาก session schema v3
restore ไม่คืน approval/token/grant; active turn ที่ยังไม่ทราบผลต้อง reconcile ก่อน ไม่ replay
controller methods รับเฉพาะ trusted host/UI events ไม่ใช่ API ที่เปิดให้โมเดลเรียกโดยตรง
Controller ถือ state/step IDs/counters; explicit plan ไม่ให้อำนาจขยายสิทธิ์
initial attempt + correction 1 + correction 2 จากนั้นหยุดถาม
user เลือกทำต่อแล้วเริ่ม budget ใหม่ได้เฉพาะ explicit choice พร้อมเก็บรอบเก่า
แก้ permission/model ต้องผ่าน gates ทุกครั้ง
checks ใช้ผลเครื่องมือจริง; model review เป็นหลักฐานประเภท review เท่านั้น
ขั้น risky work ต้องมี strong review ตามหลัง ไม่ใช่แค่มี review อยู่ก่อนหน้า
จบทุกขั้นแล้วยังต้องมี trusted checker จับคู่เกณฑ์สำเร็จกับ accepted evidence IDs จึงเป็น DONE
การ revise ขั้นเดิมจำกัด objective/role/effort/reason และไม่ล้าง ID/budget/criteria
WorkflowHost ผูก attempt กับ thread/turn/item และ approved command/cwd; ไม่ใช้ exit code จากคำสั่งอื่นแทน test
preflight/dispatch/interrupt ยังเป็น trusted callbacks ไม่มี native transport/command runner ในตัว
Default workflow request approval ยังปฏิเสธ; experimental tool approval subset ตาม P09 ต้อง opt-in แยก; ultra delegation ยังถูกปิด

ผ่านเมื่อ: simple code, plan-heavy code, document task เดินครบ;
fail 3 attempts แล้วหยุด, model เปลี่ยนชื่อ step ไม่ reset,
quota หมดกลางงานพัก, tests unavailable → UNVERIFIED, interrupted ≠ DONE
ไม่รวม: agent spawn, infinite reflection loop หรือให้โมเดลรับรองผลเอง

### P11 — Local metadata

ไฟล์: modelmate.py, tests/test_sessions.py
เก็บใต้ XDG_STATE_HOME/modelmate หรือ ~/.local/state/modelmate
project key ใช้ normalized real path + hash; filename ไม่ใช้ชื่อจากโมเดลโดยตรง
metadata schema version 1, local permissions restrictive, atomic replace
โปรเจกต์หนึ่งเปิดหลาย session ได้ แต่ห้ามสอง process เขียน session เดียวพร้อมกัน
ใช้ file lock ของ Linux; ไม่มี database หรือ cloud sync
ไม่เก็บ credentials; transcript ยังเป็นของ Codex ไม่ทำสำเนาโดยปริยาย

ผ่านเมื่อ: path มีช่องว่าง/ภาษาไทย, symlink identity, interrupted write,
corrupt JSON ไม่ถูกทับ, unsupported future version ไม่แก้, concurrent writer ถูกปฏิเสธ
ไม่รวม: migration framework; เพิ่ม migration เมื่อมี version ถัดไปจริง

### P12 — Resume / cancel / delete

2026-12-05 owned recheck App Server loss, scoped LIVE_VERIFIED: the user-run
probe passed all 11 checks, including an active recheck before shutdown,
disconnect, durable unknown checkpoint, and replay blocking after resume.
See VERIFICATION.md for exact hashes. Remote termination and orphan cleanup
remain open.

Unknown-check resume increment: the experimental tool-check CLI now delegates
terminal work identity/status proof to native resume even when cached checks
are missing/unknown. `/check` may retire unknown outcomes only as UNVERIFIED
history, preserving evidence IDs and work counters. Stale known pass/fail still
requires trusted matching revalidation; unknown cannot become a pass or satisfy
criteria. No recheck/model turn is started automatically. A fresh correction
requires explicit choices and the original budget. Default tool resume remains
disabled, active/mismatched native work and unresolved rechecks remain blocked.
This has offline fake-process/controller evidence only; live gates remain open.

Work-turn correlation increment: default native work dispatch now sends the
already-reserved attempt ID as clientUserMessageId. On explicit resume with a
known thread but missing native turn ID, only a uniquely correlated latest
terminal turn in complete bounded full history (up to 100 turns) can restore the
binding. Summary/full status must agree and a fresh latest observation must
remain unchanged after native resume/permission validation. Counters/attempt IDs
remain intact; no command is replayed, grant restored or check inferred passed.
Fake-process lost-reply and binding-write-failure paths are offline verified.
Legacy unmatched markers, active/incomplete/ambiguous history and missing thread
IDs remain unresolved. Live work correlation and broader loss gates remain open.
Prepared `verify.py --probe-work-recovery SCRATCH` for a completed synthetic
workflow-resume probe. It stages the missing second-turn binding on a private
metadata copy, validates native resume with no new turns, checks unchanged
attempt/counters/old evidence and no fresh checks/grants, and compares the source
afterward. A send allowlist blocks starts, interrupts, deletes and approval
responses before transport. This has offline evidence only; it does not simulate
an actual live dropped reply or discover a missing native thread.

Latest offline increment: recovery-observer connection loss and a terminated owned
fake server preserve the attached unknown recheck checkpoint and stale evidence.
Reopening the controller retains the same binding without replay or automatic
interrupt. `test_native_recheck.py`: 42 tests passed outside the socket-restricted
sandbox. This is MOCK_VERIFIED only; live workflow/server-loss recovery remains open.
Abrupt workflow-owner exit is also covered offline: 14 ledger tests passed;
reopening releases the writer lock but retains the unresolved turn binding and
blocks new work/rechecks until reconciliation. No live process-loss gate is claimed.
Active WebSocket disconnect is covered before and after a successful command
result but before turn completion: 14 transport tests passed with sockets enabled.
Both paths retain unknown outcomes and stale evidence without replay on restore.
The opt-in verifier now has `--terminate-recheck-server` for this live gate,
with offline coverage for active-owner checks, shutdown, durable unknown state,
and blocking work/recheck replay. Live execution remains user-run and unverified.
Owned-server cleanup now terminates its process group even if the leader exited
first; a regression reproduces and fixes a surviving SIGTERM-resistant descendant.
Experimental shared-recheck CLI now has offline pseudoterminal coverage from
main/START through disconnect, recovery, cancelled/stale STOP tokens and exit.
The test uses synthetic stdio substitutes for shared transports; live interactive
and server-loss gates remain unverified.

ไฟล์: modelmate.py, tests/test_lifecycle.py
ขอบเขตที่เริ่มได้โดยไม่ใช้ P10: manual live chat checkpoints, resume และ deletion
เพิ่ม schema v2 ผูก account fingerprint/turn/deletion receipt; v1 ไม่เดาบัญชีเพื่อ resume
เพิ่ม schema v3 เฉพาะเมื่อผูก workflow: checkpoint schema v1 พร้อม validated ledger/counters/evidence
v1/v2 ไม่ถูกอัปเกรดจากการอ่าน; manual chat ปฏิเสธการ resume workflow เพื่อไม่ทิ้ง controller state
หลักฐาน offline อยู่ใน VERIFICATION.md; ยังไม่อ้าง workflow lifecycle หรือ live gate ผ่าน
มี `verify.py --run-live --probe-sessions MODEL` สำหรับเก็บหลักฐานสอง turn ข้าม reconnect
พร้อมตรวจ deletion เฉพาะ scratch thread; ผู้ใช้รันสดผ่านบน 5647656 และ hashes ตรงกัน
ผลสดเฉพาะ happy path ไม่แทน live crash recovery, tool paths หรือ workflow integration
Resume ตรวจบัญชี/โปรเจกต์/catalog/quota ใหม่ก่อน turn
RUNNING ที่หลงเหลือหลัง crash → outcome unknown จน reconcile กับ Codex
ห้าม replay side effects; ถ้าไม่ทราบให้ผู้ใช้ตัดสินหลังแสดงหลักฐาน
Ctrl+C ส่ง interrupt และรอ confirmation มี deadline; ไม่ยืนยันว่า stopped ถ้าไม่ทราบ
/exit ไม่ทิ้งกำลังทำงานโดยเงียบ ๆ
/delete แสดง session/descendants ที่เกี่ยวข้องและขออนุมัติ ไม่ลบไฟล์งาน
หาก remote deletion ไม่สำเร็จ ให้เก็บ metadata เพื่อ retry ไม่อ้างว่าลบครบ

ผ่านเมื่อ: crash ก่อน/หลัง tool result, disconnect ก่อน response,
resume missing thread/account mismatch, duplicate delete, partial delete failure
ไม่รวม: rollback ไฟล์งาน หรือการรับรองว่าลบข้อมูลฝั่งบริการทั้งหมด

### P13 — Private-context web search

2026-11-29 normal-Terminal scoped live result: the user ran
`python3 search_isolation_probe.py --live-wikipedia en` with fresh confirmation.
At runtime 7f32dce4 and probe 63eaaca0, it reports scoped_live_verified,
resultsAvailable/canonicalSourceUrls true, searchLaunches 1 and modelTurnsRequested
0. g3Passed remains false. This supplies actual isolated Wikipedia DNS/TLS
evidence in that Terminal, not private-file/history exclusion, SearXNG, query
provenance or automatic integration. It does not erase the earlier restricted
agent-profile EPERM result. Next independently revalidate the existing synthetic
local boundary/lifecycle probe in the same Terminal without HTTP or inference;
G3 and A4 activation stay gated.

2026-11-29 target-profile boundary revalidation: the user's default diagnostic
reports capability_verified with all 23 checks true at runtime 7f32dce4.
Synthetic file/home/cwd/FD/proc isolation, read-only public input, contained
writes, cleared environment, runtime query/result binding and injection handling
passed, as did normal-exit and abrupt-parent-death descendant checks. Scope is
synthetic_local_probe_only and g3Passed remains false. This is current-host
capability evidence, not proof of automatic private-workflow integration.

SearXNG live diagnostic preparation (2026-11-29), MOCK_VERIFIED: the diagnostic
now offers --live-searxng HTTPS_ORIGIN using the same isolated launcher, fixed
public query, fresh exact SEARCH confirmation, socket preflight and single
attempt as Wikipedia. Invalid origins, EOF/cancel/stale tokens and unavailable
sockets cannot launch; failed/malformed/empty results cannot pass or retry.
The report omits host/query/result bodies and never claims G3 completion.
Forty-three targeted tests pass. The user has no SearXNG instance yet, so this
live check remains pending; no endpoint was selected or contacted, service
installed or automatic-search path enabled.

2026-11-26 scoped live attempt: user authorized one isolated English Wikipedia
fixture lookup with no model/account call or retry. It returned unverified /
isolated_lookup_failed (exit 1), not a G3 pass. Separate no-connect local probes
observed TCP/UDP socket creation denied with EPERM in this execution profile.
The verifier now checks socket creation only after confirmation and stops before
worker launch if neither tested address family has TCP/UDP capability. It never
connects/sends/resolves during that preflight, widens policy or retries a lookup.
Twenty-three diagnostic tests pass. Current-profile isolated DNS/TLS evidence
remains unavailable; other normal-Terminal/live and integration gates stay open.

Host capability increment: `python3 search_isolation_probe.py` runs a fixed,
synthetic local worker in installed bubblewrap without Codex, inference or HTTP.
On the tested host it demonstrated hidden private fixture/cwd/home, closed private
FD, explicit public environment, read-only query input and contained temporary
writes. Twenty-three diagnostic tests pass. The probe now uses an explicit Debian-style
x86-64 CPython 3.11 / OpenSSL 3 profile (interpreter, stdlib, selected shared
libraries and one CA bundle), with no broad /usr, /lib or /etc mount. TLS trust
loads without a network request. This remains a host-specific capability spike:
network is shared, and neither runtime search integration nor full G3
isolation/injection evidence is complete.
The probe also loads a read-only snapshot of the actual runtime and exercises
its Wikipedia transport/parser and strict result packet validator against a fixed
fake HTTPS peer. Synthetic injection stays text; unexpected socket/process audit
events fail this diagnostic. That audit is test instrumentation, not production
permission enforcement. Runtime snapshots are hash-bound in the report.
Missing utility/namespace capability fails closed as unverified; no installation,
privileged fallback or host permission expansion is attempted. See VERIFICATION.

Internal `run_search_worker` now provides a bounded binary JSON request/response
protocol, exercised by the namespace probe. Requests contain only version,
source, host and query (8 KiB maximum); strict validated result packets are
limited to 32 KiB before output. Extra authority/history fields, duplicate JSON
keys and malformed inputs fail before transport. Nine protocol tests pass. This
is not a CLI entry point or consent/isolation enforcement; the future approved
parent launcher must provide those before enabling this path. Parent response
validation now rejects malformed/oversized/duplicate-key results and binds all
version/source/host/query fields to the caller-owned request. The namespace
probe transfers the result across the process boundary and applies this check
independently of child-reported booleans; mismatched responses never pass.
`run_search_process` now bounds stdout while collecting it (32 KiB default,
64 KiB for the probe envelope), discards stderr, supplies sterile environment and
closed FDs, and applies one deadline to collection plus process exit. Timeout or
overflow kills the owned process group without retry. Seven local-process tests
pass. This collector is not a sandbox/consent policy or a complete approved
launcher; no new user-facing search path is enabled.
A separate fixed namespace lifecycle challenge now starts a detached-session
child that holds stdout open for five seconds. The parent accepts readiness plus
EOF/success within at most two seconds only; this passed on the tested host and
shows that this child did not survive normal initial-worker exit. Timeout, failed
exit or missing readiness cannot pass. This does not cover arbitrary namespace
escape, server/host death or a production approved search launcher.
A separate abrupt-parent-death challenge now SIGKILLs a ready Python supervisor
using the actual collector, while its worker and detached child sleep. The outer
harness duplicates the worker pipe through the owned supervisor's /proc FD before
killing it; EOF must arrive within two seconds. This passes with die-with-parent
and fails in a real negative control without that flag. This is scoped parent
process-loss evidence only, not host failure or full G3 completion.
Filesystem boundary follow-up: direct fixture reads, /proc/1/root and PID 1 cwd
reads fail in both the standalone probe and actual launcher fake-peer test. The
host diagnostic parent's PID is absent from the worker's proc namespace. A real
negative control deliberately mounts only the owned synthetic secret and is
rejected for both direct and proc-root visibility. The probe now has 23 checks;
seven launcher tests and twenty diagnostic tests pass. These are scoped offline
boundary checks, not a completed G3 gate.

Internal parent launcher increment: `run_isolated_confirmed_search` uses the
existing exact SEARCH-token UI before calling `run_isolated_search`. The latter
validates the request, creates an owned runtime/resolver snapshot, launches one
fixed bubblewrap command, requires a successful exit and validates the exact
response binding. Runtime and probe share the tested mount profile; default TLS
trust loads from a read-only CA bundle mount. Only bounded numeric nameservers
are copied from resolver configuration, never search domains/options. Seven
launcher tests pass including a real namespace with a fixed fake HTTPS peer.
There is still no CLI/workflow activation or real DNS/TLS evidence; G3 is open.
This internal prototype supersedes the preceding statement that the parent
launcher has not yet been implemented, without claiming release approval.
An opt-in verifier is now prepared: `python3 search_isolation_probe.py
--live-wikipedia en` (or th). It previews one fixed public fixture query and
requires an exact fresh SEARCH token before one launcher call, with no model or
account access. The report omits query/results/traces and retains source hashes.
Seventeen diagnostic tests pass; the live mode has NOT been run and does not
satisfy its own gate from these mocked tests. Default command stays offline.

HTTP response boundary increment: the shared JSON reader now rejects duplicate
keys at every nesting level and nonfinite constants using existing strict hooks.
Hook failures are normalized to a source-specific error without response text.
Seventeen web-policy tests pass, covering disconnect/no-retry/closure, malformed
and deep JSON, oversize rejection and a valid body at the exact 256 KiB limit.
Seven actual-launcher fake-peer tests pass. This is offline failure-path evidence;
no live DNS/TLS or G3 gate was advanced.

Search URL validation is shared between SearXNG candidate filtering and packet
import/export. Invalid, zero or out-of-range ports are skipped before candidates
are displayed/exported; valid explicit ports remain passive source data. This
has offline regression evidence, not live SearXNG or G3 verification.

Confirmed-result handoff: standalone searches can export bounded JSON with
`--search-json` after exact query confirmation (prompts on stderr). A new workflow
can select up to five `--source-result FILE:NUMBER` entries. Validated candidates
are appended as untrusted goal data before START and retained in the effective
plan checkpoint; import performs no search, URL fetch or evidence/grant creation.
The source plan and workflow steps/criteria stay unchanged. Existing goal limits
apply, and resume cannot rewrite this context. This handoff has offline evidence
only; automatic queries/private-context isolation and the remaining G3 evidence
are still open.

Parent-side query provenance increment (2026-11-29), MOCK_VERIFIED:
the existing isolated confirmation adapter now accepts a text-only proposed_query
for future controller use. Supplied proposals are always labeled workflow/
unknown and potentially private; no caller/model public/approved flag is accepted.
Every proposal still requires fresh exact host/query SEARCH confirmation before
any launcher setup. The worker receives only the existing host/source/query
packet, never history or provenance/permission authority. Interactive entry keeps
its existing query-line flow and explicitly makes no public-data certification.
Sixty-one targeted tests pass, including proposal -> isolated packet -> existing
source-result handoff and separate START cancellation without opening a backend.
This prepares the internal consent boundary; it does not enable automatic search,
implement public-query classification or complete runtime workflow dispatch/G3.
Live SearXNG remains pending because the user has no trusted instance yet.

Internal workflow-search RPC bridge (2026-11-29), MOCK_VERIFIED: a new,
unconnected stdio NativeWorkflowConnection can be configured internally with a
controller-owned endpoint and dedicated confirmation/output streams. Only then
does initialize opt into experimentalApi and thread/start register the exact
query-only modelmate_search dynamic tool. Default initialization stays unchanged.
The item/tool/call route validates the current thread/turn/attempt, tool/namespace,
strict query arguments and one-use RPC/call identities before consent. After
confirmation it collects queued terminal/disconnect observations before launch;
after transport it rechecks identity before returning untrusted source data.
No source result becomes a grant, plan rewrite or passed check. Resume and
endpoint reconfiguration are rejected; default connections register no tool.
Eighty-two targeted tests pass, including real fake-App-Server round trips,
private-goal exclusion from launcher packets and owned-process disconnect during
consent. This is an internal prototype with separate confirmation IO, not a
CLI/interactive rollout, timed UI integration or live G3 pass. SearXNG and the
remaining live privacy/activation gates stay open; no model/HTTP test was run.

Bounded workflow-search verifier (2026-11-29), MOCK_VERIFIED:
`verify.py --run-live --probe-workflow-search MODEL` is prepared for at most one
work turn and one fixed public Wikipedia lookup. A synthetic private marker is
present in work context; the verifier independently checks actual launcher bytes
and untrusted source replies, not the model's account of what happened. Fresh
exact SEARCH confirmation is observed before collector delegation, with bounded
raw-FD input and active-binding checks. Missing required isolation-profile files
or failed tested socket creation stops before account/model access. No native tool permission can be accepted,
second turns/lookups are blocked, and source results do not generate evidence.
Seventy-three targeted tests pass. This verifier has not been run live by the
agent; it always reports g3Passed false and retains owned scratch/native threads
if created. Model identity, factual quality, all tools, production UI, resume,
cleanup and full G3 are outside scope. Runtime CLI activation stays off.

Bounded workflow-search user-run milestone (2026-11-29), scoped LIVE_VERIFIED:
at runtime 8dc3bb5d, verifier 016eebb0 and isolation diagnostic 4f18e7f5, all
seven checks passed. Exactly one requested work turn and one search launch were
reported, with fresh query confirmation, one observed search request, completed
terminal status and no other observed tool activity. The query-only worker packet
and untrusted source reply were observed; no automatic verification was created,
and the private fixture stayed unchanged. Reported models remain null; g3Passed
remains false. Scratch and the bound native thread are retained, not cleaned up.
This validates the fixed public Wikipedia round trip under the verifier's consent
IO, not production Terminal multiplexing, arbitrary private-context isolation,
factual briefing quality, all tools, resume, live SearXNG or complete G3.


Internal event-loop search consent (2026-11-29), MOCK_VERIFIED: configured-only
stdio connections can present the exact query/destination in ChatShell and wait
for separate /confirm-search or /decline-search tokens without blocking pending
consent processing. Tokens require a displayed preview, are single-use and expire
with the attempt, terminal/disconnect or competing request. Unterminated slash
commands at EOF are discarded. Actual subprocess/pipe tests cover status input,
confirmation/replay, decline, EOF, terminal and disconnect; transport is mocked.
After consent the existing bounded lookup is still synchronous, so cancellation
latency during HTTP is not established. No CLI activation, resume, live UI pass
or complete G3 is claimed. Next eligible work is bounded live UI verification
and lookup cancellation integration; SearXNG remains a separate missing gate.


Internal in-flight search cancellation (2026-11-29), MOCK_VERIFIED: after exact
consent, only the public query collector runs on a helper thread; the owning
Terminal thread retains controller/RPC authority and polls the result. Status,
/cancel, EOF, terminal/disconnect and attempt expiry remain processable while
lookup runs. Cancellation kills/reaps the owned process group, including a worker
that closed stdout, before temporary files are removed. Late/cancelled results
cannot become successful source replies; competing requests cannot launch a
second lookup or replace consent. The rejected-identity cache stays bounded.
Offline pipe tests and an actual isolated sleeping worker (no HTTP) cover these
paths. This supersedes the earlier synchronous-after-consent limitation, but is
not live UI/HTTP cancellation evidence. A query already transmitted cannot be
retracted; unknown outcomes never retry. Default/CLI activation stays off, resume
is unsupported and full G3/SearXNG remain open. Next eligible task is preparation
of a bounded user-run event-loop search verifier; no live inference was run.


Bounded event-loop UI verifier (2026-11-29), MOCK_VERIFIED:
verify.py --run-live --probe-workflow-search-ui MODEL reuses the existing
single-turn/fixed-query verifier with the actual runtime run_chat loop and its
configured-only UI. The user must enter /status while the exact query preview is
pending, then explicitly confirm its fresh token (or decline). No token is
filled automatically. Only status/help/search consent/cancel/exit commands are
accepted; extra work, model/native approval and self-verification commands are
blocked. Existing payload, source-reply, fixture, no-auto-verification and native
activity tripwires remain. Ten scoped checks are required for success; full G3
stays false. Seven new offline tests drive real subprocess pipes with fake server
and lookup output. No live inference or HTTP was executed. Scratch/native threads
remain retained. Next eligible evidence is the user's bounded live UI run; this
diagnostic does not complete the full live cancellation matrix, SearXNG or resume,
and does not enable default/CLI automatic search.

Bounded event-loop UI user-run result (2026-11-30), scoped LIVE_VERIFIED:
at runtime 719823b3, verifier d15cce0e and isolation diagnostic 4f18e7f5, all ten
checks passed. The user observed the exact query preview, entered /status while
consent was pending and explicitly confirmed the displayed token. One requested
work turn, one request/lookup, completed terminal and UI exit 0 were reported;
no other tool activity or automatic verification was observed, and the synthetic
fixture was unchanged. Reported models remain null, scratch/native thread remain
retained and g3Passed is false. No probe was rerun by the agent.

The assistant answer claimed no result was available and supplied no URL despite
the parent's validated successful source-packet send. resultReturnedAsData proves
the bounded parent send, not server acknowledgement, model consumption, citation
quality or a source-backed briefing. Those are unresolved, not a reason to mark
the privacy/UI observations failed or the broader G3 passed. Next eligible work
is inspecting dynamic-tool completion/consumption semantics and source-use
quality; live cancellation/failure, SearXNG and other release dependencies remain.

Retained native source receipt and direct candidate display (2026-11-30):
a metadata-only read of the user's retained synthetic turn found one dynamic
modelmate_search item, completed/success true, with stored contentItems containing
a validated nonempty packet for the fixed Wikipedia host/query. The first result
URL was absent from the retained assistant text. Installed Codex 0.172.0's freshly
generated experimental schema supports these receipt fields and the existing
response shape; no protocol change is justified. Zero model turns, searches,
resumes, interrupts, approvals or deletions were requested by this inspection.
This establishes retained server receipt for that turn, not model consumption,
factual/citation quality or the full G3 boundary.

The internal UI now displays validated candidate titles, excerpts and URLs
from the controller after the successful send, labeled unverified source data.
The owning event loop renders them once; cancelled/stale packets are not shown,
and display failure cannot replay a sent reply. Empty results are explicit.
This increment is MOCK_VERIFIED, with no new runtime activation or check/grant.
The new runtime is distinct from the earlier live-tested source. Source-use
quality, live cancellation/failure and the remaining release gates stay open.

SearXNG local bootstrap (2026-12-01), scoped service readiness only:
Docker Desktop's engine is now reachable (28.5.1). An official SearXNG image
pinned to sha256:7d1e975e820c560e7779ed6b6e60d813027211b43114f2cc2b41ce4b065f5f23
runs as modelmate-searxng, bound only to 127.0.0.1:8088 with automatic restart off.
Its loaded settings enable html/json, and /config responds. No search was sent.
The user has no domain/HTTPS endpoint; the HTTP bootstrap cannot pass the existing
HTTPS-only isolated diagnostic. Next work is a reviewable local TLS/trust setup
without disabling certificate checks or broadly exposing the service. This does
not establish independent second-host installation, live search quality or G3.

Loopback TLS preparation (2026-12-01), scoped metadata LIVE_VERIFIED:
a native Granian HTTPS instance is bound only to 127.0.0.1:8443 using a dedicated
30-day local CA and IP-valid leaf certificate, with no system trust installation.
Parent and actual isolated-worker /config reads pass only with explicit CA trust;
default trust and wrong hostname are rejected. No search was sent. The diagnostic
now accepts --ca-file only with loopback --live-searxng. It validates one bounded
public CA, snapshots/fingerprints it before consent and replaces only the existing
two read-only trust mount sources. The normal worker packet stays query-only,
defaults unchanged and TLS verification enabled. Input/consent/isolation behavior
has offline coverage; the actual confirmed JSON search, full G3 and other release
gates remain pending. This is a new explicit trust profile, not inherited G3 proof.

Isolated local SearXNG user-run result (2026-12-01), scoped LIVE_VERIFIED:
at runtime 15f8f999 and diagnostic 4b07d251, the user confirmed one fixed public
query to the loopback HTTPS instance with explicit CA fingerprint c5b9843c.
The report is scoped_live_verified: resultsAvailable/resultPacketValidated true,
searchLaunches 1, modelTurnsRequested 0 and g3Passed false. This establishes an
actual isolated SearXNG JSON lookup under the selected local CA profile, not only
service readiness. Because the endpoint is an IP, it does not independently prove
worker hostname DNS resolution, arbitrary remote origins or all TLS profiles.
No replay was performed to record the report. Next eligible work is private
workflow/provenance integration for this source with independent injection,
denial/cancellation and source-use quality evidence; automatic activation remains
off and the other release dependencies stay open.

Configured SearXNG workflow bridge and bounded verifier (2026-12-01),
MOCK_VERIFIED: internal configuration now snapshots the controller-selected
endpoint/source and optional validated loopback CA. UI previews include the CA
fingerprint; consent and in-flight replies are invalidated if endpoint/trust
changes. The model still supplies query only and cannot choose hosts or trust.
Dedicated streams and event-loop paths pass the same approved CA to the existing
isolated launcher; no private context or CA bytes enter its JSON query packet.
Default handshake/activation and native tool/model permission policies stay intact.

The existing --probe-workflow-search-ui verifier now accepts --search-searxng and
--search-ca-file only with explicit --run-live. Configuration/CA validation occurs
before account/model access, and one-turn/one-query/source-framing/private-fixture
tripwires are shared. CA preview is checked against the exact configured trust
snapshot. Read-only public CA loading is shared by runtime and diagnostics.
Fifteen new offline tests cover SearXNG UI, dedicated consent, trust changes,
injection, decline/EOF/cancel and pre-account configuration failures. The selected
SearXNG workflow path has not been run live. Next eligible evidence is the user's
bounded UI verifier command; this does not complete source-use quality or full G3.

SearXNG workflow UI user-run result (2026-12-01), scoped LIVE_VERIFIED:
at runtime cb653b19, verifier 6e7153d9 and diagnostic d2322b8c, all ten bounded
transport/UI checks passed with the explicit local CA fingerprint c5b9843c.
The UI refused confirmation before /status; the user then inspected status and
confirmed the same current proposal. One work turn, one request/lookup, completed
terminal and UI exit 0 were reported, with no other observed tool activity.
The controller displayed five unverified candidates; the assistant cited the
first returned URL and retained the independent-verification caveat. The private
fixture was unchanged and the workflow stayed CHECKING with its manual check
pending. This establishes bounded citation presence for this run, not claim/source
support or the quality of a factual briefing. reportedModels stays null and
scratch/native thread remain retained. g3Passed is false, and default activation
is unchanged. No replay was performed to record the evidence.
Next eligible work is independently verified decline/cancellation/failure coverage
and broader private-context/source-use evaluation; do not repeat this happy path
to infer those properties or call G3 complete.

Pre-consent negative search verifier (2026-12-01), MOCK_VERIFIED:
--search-decision decline|cancel is available only with the explicit live UI
verifier. Each invocation requests at most one work turn and forbids the isolated
lookup, both at the UI and collector boundary. The user enters /status after the
preview, then explicitly declines the exact token or types /cancel. No positive
confirmation, automatic negative choice or consent replay is performed.

Negative verdicts require the observed choice, one bound search proposal, zero
worker launches/blocked lookup attempts, no successful source reply, retired
pending consent, untouched fixture and no automatic check/DONE. Decline requires
its failure reply and completed native terminal; cancel requires interrupted
native terminal, not model text. EOF, stale/wrong action and unexpected terminal
cannot pass. Stopping without /status remains honored, but does not prove the
requested UI observation. Nine new fake-server/real-pipe tests cover these cases
and a deliberately premature lookup blocked before the original collector.
No live negative result is available yet. This tests pre-consent behavior, not
in-flight HTTP cancellation, every native tool path, general failure recovery or
full G3. Runtime/default activation and prior live runtime hashes are unchanged.

Decline live attempt and UI diagnostics (2026-12-01): the user's negative
SearXNG report is unverified, not a passed denial. It records one work turn and
one search request, zero launches/blocked attempts, UI exit 1 and no terminal
observed by the UI. Every negative check remains unverified; those default fields
do not establish whether preview/status/choice occurred before the error.
A metadata-only inspection of a local retained synthetic candidate found one
correct query-only request with no private fixture text and native interrupted
status. Its pairing with the supplied report is not independently confirmed
without the retained path/error line. It does not pass decline or identify the
UI exception. No model/search was replayed.

The verifier now preserves the original UI-caught error class and trusted
basename/function/line in JSON, without exception text, frame locals or raw traces.
The same sanitized helper is used for outer search-probe exceptions. Two real-pipe
failure assertions cover internal ProbeError and private-text-bearing OSError;
failed verdicts/cleanup remain unchanged. Root-cause diagnosis still needs the
original Terminal error line; do not request another paid run merely to recover
it. Runtime code and policies are unchanged. No negative live gate is advanced.

P08/P13 malformed Terminal UTF-8 recovery (2026-12-01), MOCK_VERIFIED:
the supplied full transcript identifies UnicodeDecodeError while entering
/status and matches the previously unverified decline case. Offline real-pipe
regressions reproduce the same UI abort on malformed stdin, including a damaged
confirmation and incomplete UTF-8 at EOF. The original raw bytes are unknown;
no keyboard/IME or concurrent-output cause is asserted.

run_chat now strictly decodes complete operator input lines, discards the entire
malformed line without echoing it, and allows a newly typed line in the same
attempt. It never drops/replaces bytes to synthesize a command. Malformed EOF is
discarded before normal cancellation; existing incomplete-command rejection stays.
Controller/executor/App Server data remain fail-closed on malformed encoding.
No nonce, deadline, permission, correction count or model turn is reset/replayed.
Manual and workflow pipe regressions cover recovery, zero lookup/grant from bad
confirmation, safe EOF and fatal malformed controller events. The new runtime
needs its own bounded live decline verification; earlier live hashes are not
transferred and no live inference was rerun to produce this fix.

Pre-consent decline user-run result (2026-12-01), scoped LIVE_VERIFIED:
at runtime c2c9e970, verifier 15699fb3 and diagnostic d2322b8c, all ten negative
checks passed for SearXNG with the recorded explicit local CA. One work turn and
one search request were observed; searchLaunches and blockedLookupAttempts are
both zero, queryConfirmed false, UI exit 0 and native terminal completed.
The user entered /status, then the exact /decline-search token. The controller
sent failure rather than source data; consent was retired, the fixture unchanged,
and the workflow stayed CHECKING with independent verification pending. Actual
model metadata is still null, scratch/native thread retained and g3Passed false.
This run used valid input and does not independently prove malformed-UTF-8
recovery, arbitrary tools/origins, in-flight HTTP cancellation or the full G3 matrix.
The earlier failed attempt remains recorded. Next eligible live case is explicit
pre-consent /cancel; no model/search was replayed to record this result.

Pre-consent cancel user-run result (2026-12-01), scoped LIVE_VERIFIED:
at runtime c2c9e970, verifier 15699fb3 and diagnostic d2322b8c, all ten negative
checks passed for the explicit SearXNG/local-CA profile. The report observes one
work turn and one search request, zero launches/blocked attempts, queryConfirmed
false, UI exit 0 and the required native interrupted terminal. Consent was
retired, no source data or automatic verification produced, the fixture unchanged
and no other tool activity observed. Actual model metadata remains null and
scratch/native thread retained. g3Passed remains false. This joins the separate
passed decline case but does not prove cancellation of an already transmitted
HTTP query, other native tool paths, failure recovery or full G3. No model/search
was replayed while recording it. Next eligible work is bounded in-flight worker/
HTTP cancellation and failure evidence, preserving unknown outcomes and no replay.

2026-12-02 local synthetic TLS lifecycle coverage (P13, MOCK_VERIFIED):
`tests/test_search_tls_lifecycle.py` runs the unchanged isolated runtime against
an ephemeral loopback HTTPS peer using a generated one-day test certificate.
It waits until the peer has received the complete POST before cancellation,
withholds the reply until the worker is stopped, and verifies one request/launch,
reaped process, removed launcher directory and an unknown-outcome error.
Separate success, peer-disconnect and malformed-JSON cases exercise the actual
TLS/worker/packet path without retries. The key stays in an ephemeral test
directory and is never mounted into the worker or committed. This test requires
OpenSSL and the existing bubblewrap profile; unsupported profiles only prove
fail-closed rejection. This is local synthetic transport evidence, not a live
SearXNG/native-UI cancellation result, query retraction or full G3. Next eligible
work remains the broader cancellation/failure matrix and independent source
quality evidence; automatic search stays gated.
Validation: targeted lifecycle test passed all four subcases; full
`python3 -m unittest discover -s tests -v` passed 954 tests in 125.163 seconds
on the supported local profile. `git diff --check` passed. Runtime remains
SHA-256 c2c9e9706c3da62a82d26d07bfc2fecd8bfa4aed7531dfb34b8d5e04a50dacc8.

2026-12-02 timeout/failure extension (P13, MOCK_VERIFIED): the same actual
isolated TLS test now also withholds the response without setting cancellation
or releasing the peer, exercising the worker's unchanged eight-second socket
timeout. HTTP 503 and truncated Content-Length replies also fail closed. All
seven subcases pass, checking one POST/launch, no successful source packet on
failure, reaped worker and removed launcher directory. This adds no runtime
options or shortened test-only production deadlines. It does not establish the
separate twelve-second parent deadline under trickling responses, native UI
failure recovery, or full live G3.
The related-suite rerun exposed a pre-existing `/proc/<pid>/stat` observation
race: a disappearing process can raise ESRCH/ProcessLookupError as well as
ENOENT/FileNotFoundError. Both descendant-lifecycle assertions now accept these
specific gone-process errors while still rejecting a living process. No runtime
error handling or permission policy changed.
Validation after these test-only changes: the related
`python3 -m unittest discover -s tests -p 'test_search*.py' -v` suite passed
61 tests in 15.930 seconds; `git diff --check` passed. The full 954-test result
above predates this extension and was not rerun; no live inference was used.

2026-12-02 parent deadline and UI failure coverage (P13, MOCK_VERIFIED):
the synthetic TLS peer now sends an incomplete body every 250 ms, keeping
individual reads alive beyond eight seconds. The unchanged twelve-second parent
deadline still stops/reaps the worker and removes its launcher directory with
the specific parent timeout error, exactly one POST/launch and no cancellation
signal. The related search suite passed 61 tests in 27.683 seconds, including
all eight TLS lifecycle subcases. This is real local transport with synthetic
content, not real SearXNG/native live failure evidence.
The real-pipe Terminal regression separately uses a fake native server and
synthetic failing collector: /status remains responsive while waiting, failure
returns no source candidates, the consumed nonce cannot launch again, and
CHECKING retains empty verification evidence. These two test layers do not
claim a combined live native/UI/HTTP failure run. Runtime is unchanged; G3 and
automatic search remain gated.
Validation: Terminal UI tests passed 26 tests in 2.423 seconds; the related
`test_workflow_search*.py` suite passed 68 tests in 11.252 seconds, including
the shared fixture's verifier callers. Explicit /exit transitions CHECKING to
PAUSED, without granting verification. `git diff --check` passed. No runtime
change, full-suite rerun, model turn or external lookup was needed for this
test-only extension. Next eligible work is combined UI/isolated-HTTP lifecycle
evidence and the outstanding private-context/source-quality/live gates.

2026-12-02 combined Terminal/isolated-HTTPS cancellation (P13, MOCK_VERIFIED):
`test_cancel_during_actual_isolated_tls_request` uses the real run_chat pipes,
native workflow bridge, isolated worker and verified HTTPS loopback transport in
one run. The App Server/catalog/quota/turn events remain synthetic; no model or
external search is called. No HTTP is observed before exact consent. After the
peer receives the complete POST, /status responds while the reply is withheld;
/cancel and /exit finish without releasing a response. Exactly one public-query
POST and worker launch occur; the worker is reaped, its owned directory removed,
consent retired, verification empty and no candidates displayed. The existing
TLS certificate generator is shared, with ephemeral key storage and no global
trust changes. The targeted UI suite passed 27 tests in 3.019 seconds.
This closes the previously separate synthetic UI/transport evidence gap for
explicit cancellation, not real native-service cancellation, in-flight EOF,
disconnect, source accuracy or full G3. Runtime and automatic-search gates are
unchanged. Next eligible work is the remaining combined lifecycle exits and
the independently required live/private-context/source-quality evidence.
Validation after sharing the fixture: full
`python3 -m unittest discover -s tests -v` passed 956 tests in 154.487 seconds
on the supported local profile; `git diff --check` passed. Runtime SHA-256
remains c2c9e9706c3da62a82d26d07bfc2fecd8bfa4aed7531dfb34b8d5e04a50dacc8.

2026-12-02 combined lifecycle exits (P13, MOCK_VERIFIED): the existing combined
TLS/UI test now also exercises operator EOF, synthetic native disconnection and
synthetic native terminal completion after the HTTPS peer receives the POST.
Each case observes responsive /status before the exit, exactly one request and
worker, no released response or displayed candidates, retired consent, empty
verification evidence, reaped worker and removed owned directory. Disconnect
returns UI exit 1; the other observed exits return 0. All four lifecycle cases
reuse the same fixture rather than adding a new runtime path. The targeted UI
suite passed 30 tests in 4.083 seconds. This completes this local synthetic
exit matrix, not real native-service lifecycle evidence, every failure race,
private-context exclusion or full G3. No production behavior changed.
The related `test_workflow_search*.py` suite passed 72 tests in 13.163 seconds;
`git diff --check` passed. This test-only extension did not rerun the full suite
or live inference. The preceding 956-test full result remains version-scoped.
Next eligible P13 work is auditing the remaining context/tool-isolation and
source-verification requirements against the recorded evidence, then requesting
only the specific live evidence still missing; this exit matrix is not a reason
to enable automatic search or claim G3 completion.

2026-12-02 G3 requirement audit: RELEASE_CHECKLIST.md now maps DESIGN section 9
to inspected code, scoped live results and local synthetic tests. The current
runtime's default isolation diagnostic was rerun: all 23 checks true,
capability_verified, synthetic_local_probe_only, g3Passed false, at runtime
c2c9e970 and diagnostic d2322b8c. No external lookup/model call occurred.
The audit corrects stale wording that treated all live SearXNG evidence as
missing, without transferring historical results to current hashes. Remaining
gaps are native tool/channel enforcement and real-service lifecycle evidence,
public automatic-query admission, configured search resume, independent claim/
source quality and the supported-profile limits. Exact user consent remains
mandatory in the prototype. More positive lookup repetitions cannot close these
gaps; next eligible implementation/evidence must address a named boundary in
that audit, with G3/A4/default activation still gated.

2026-12-02 search-resume capability inspection (P13/P12 dependency): installed
`codex-cli 0.172.0` successfully generated the experimental App Server JSON
schemas locally, without an account request or inference. ThreadStartParams
has dynamicTools; ThreadResumeParams has no dynamicTools. Neither the Thread
shape in ThreadReadResponse nor ThreadResumeResponse reports tool registration.
This does not prove registrations are lost or retained across resume. Before
implementing configured search resume, obtain supported persistence/registration
semantics and bounded evidence for the existing thread, without replaying its
turn. Current `NativeWorkflowConnection.resume` deliberately rejects configured
search before inspection/attachment; the existing workflow-search regression
checks that guard. Do not remove it based only on the start schema or invent a
replacement thread/turn to simulate resume. Fresh consent, retired pending
tokens and unknown-outcome preservation remain required. This is a precise
capability/evidence dependency, not a new live gate pass or runtime change.

2026-12-02 upstream resume semantics follow-up: the version-pinned
[Codex 0.172.0 session initialization](https://github.com/openai/codex/blob/rust-v0.172.0/codex-rs/core/src/session/session.rs#L1575)
restores persisted dynamic tools from resumed history and uses that catalog
when runtime tools are empty. Its dynamic_tools accessor reads the resulting
session configuration (same file, line 649). This resolves the source-level
persistence question left by schema inspection; it is not an observed installed
binary or ModelMate live resume result. No source was executed, local thread
read, account request or inference performed. The existing configured-search
resume guard is unchanged. Next eligible P13/P12 implementation is an internal
resume path using the existing terminal/history reconciliation, fresh explicit
search configuration and fresh consent, with regressions for unknown active
turns, stale tokens, changed destinations/trust and zero turn/query replay.
No new thread or dynamicTools resume parameter is implied by this evidence;
production/default activation and full G3 remain gated.

2026-12-02 internal search resume implementation (P13/P12, MOCK_VERIFIED):
fresh configured NativeWorkflowConnection instances can now use the existing
durable resume path with experimental protocol initialization. No dynamicTools
field is sent on resume; the native thread's persisted tool registration is
used. History/identity/permission/quota reconciliation is unchanged. No search
configuration, CA, token or pending lookup is loaded from the checkpoint;
explicit caller configuration and a newly displayed exact consent are required
for each new proposal. No turn or query is started by resume itself.
Four new fake-server/transport tests cover a durable two-process handoff,
changed explicit destination, stale-token rejection, fresh consent, decline,
CA snapshot change and active-native-turn refusal with unchanged checkpoint.
The saved first turn retires its consent before handoff; no real model/HTTP call
is used. Targeted tests passed: search resume 4, native resume 17, workflow
search 12. This supersedes the blanket configured-search resume rejection
recorded above, without enabling a public CLI/default search path. Live resumed
tool availability/consumption and full G3 remain unverified at this new runtime.
Validation: full `python3 -m unittest discover -s tests -v` passed 963 tests
in 151.709 seconds; `git diff --check` passed. The synthetic local isolation
diagnostic also passed all 23 checks, capability_verified, g3Passed false, at
runtime SHA-256 6cd436a7409bc5d6059c6a6fa637e6c2cf30b47ca4437a48047c26720fcd3e7f.
No live model/HTTP call was made. Next eligible task is a bounded explicit
native-service resume verifier with fresh consent and no automatic query replay;
its preparation/negative tests do not themselves pass that live gate.

2026-12-02 bounded search-resume verifier prepared (P13/P12, MOCK_VERIFIED):
`verify.py --run-live --probe-workflow-search-ui MODEL --search-resume` reuses
the existing exact-consent UI and launcher guard. At most two model turns are
allowed on one durable thread: a preparatory no-tools turn must complete, then
the owner closes and a fresh App Server resumes that thread without replay.
Only the second turn can propose the fixed public query and launch it once after
fresh consent. The preparatory check records an observed terminal/no-tools
condition, not source/factual verification; the actual source check stays pending.
Three additional checks require preparatory completion, same native thread and
zero turn/search replay on resume. Existing SearXNG/local-CA selection works;
negative modes cannot combine with resume. Counter reports include both owners,
native tool acceptance stays forbidden, and failures retain unknown outcomes
without retry. Real-pipe offline tests cover positive resume and failure cases;
see VERIFICATION.md for the precise bounded command and limitations. No live
inference/HTTP was run and no G3/default activation gate was passed.
Validation: full offline discovery passed 969 tests in 150.381 seconds. An
additional identity-mismatch test was added after that discovery began; the
final targeted resume-verifier suite passed all 7 tests in 1.521 seconds.
`git diff --check` passed. Runtime remains 6cd436a7; verifier SHA-256 is
b30b609a80d0f27819fbf64c410a81fe5621db32350d729ef23e7250493df08f.
Next eligible evidence is the user-run bounded --search-resume command, not a
repeat of the one-turn positive lookup. Scratch/native thread remain retained.

User-run resume control-path result (2026-12-02), scoped LIVE_VERIFIED:
at runtime 6cd436a7, verifier b30b609a and diagnostic d2322b8c, preparatory
completion, same native thread and zero replay on resume passed. The report
observes two turns, one resumed search proposal, zero lookups, completed native
terminal and no other tool activity; preview/status, unchanged fixture and no
automatic verification passed. The first confirmation was rejected before a
pending-preview /status observation; subsequent /status commands were not
followed by accepted confirmation before terminal completion. queryConfirmed
is false and all four lookup/confirmation checks stay unverified. This is not
an HTTP failure or an overall positive resume pass. See VERIFICATION.md for
sanitized evidence. Next eligible live case remains fresh confirmation after
pending-preview /status, within the existing two-turn/one-lookup bound. No
source quality, cleanup, G3 or default activation gate is advanced.

User-run positive cold resume (2026-12-03), scoped LIVE_VERIFIED: all thirteen
resume/UI checks passed at runtime 6cd436a7, verifier b30b609a and diagnostic
d2322b8c with the recorded explicit local CA. Preparatory completion, same native
thread and no replay passed; the user then entered pending-preview /status and
fresh exact confirmation. Two model turns, one search request and one lookup
were observed, with query-only payload, source reply, no automatic verification,
unchanged fixture and completed terminal. The model cited the first returned
URL; independent verification remains pending in CHECKING. Actual dispatch is
still null, scratch/native thread retained and g3Passed false. This closes the
bounded positive cold-resume evidence case, not active-turn recovery, all tools,
source accuracy, cleanup or full G3. The prior no-confirmation run is preserved.
See VERIFICATION.md for full hashes and scope. No model/HTTP was rerun or runtime
changed while recording it. Next eligible work addresses remaining G3/source
quality and release dependencies, without repeating this passed lookup.

2026-12-03 source-verdict workflow preparation (P13, MOCK_VERIFIED): the new
public `examples/source-checks.json` uses the existing source-check controller
and CLI, with no new verifier/runtime path. A supported Python-programming claim
and a contradicted exclusive claim must receive separate human findings against
the official FAQ. The page was inspected during preparation; the model is not
instructed to fetch/search and cannot certify the checks. Offline schema and
CLI preview pass. VERIFICATION.md documents an optional single-/next manual
procedure, genuine pass/fail/unknown verdicts and no corrective turn after a
failed/unknown finding. This is not a hard one-turn verifier, live source-check
evidence, general source-quality proof or P16 held-out data. No inference was
used. Next eligible evidence is the actual human comparison and controller
source-verdict flow on this public diagnostic; broader G3 gates stay open.
Validation: existing workflow-entry tests passed 30 tests in 0.692 seconds;
`git diff --check` passed. Runtime is unchanged at 6cd436a7. No full-suite or
inference rerun was needed for the plan/documentation-only change.

SearXNG endpoint readiness audit (2026-11-29): the user has no trusted instance.
The public instance directory and official Search API documentation were checked;
an online HTML instance is not proof of enabled JSON, and official docs note that
many public instances disable non-HTML formats. Candidate /config metadata could
not be read through the browsing tool, which does not establish API failure or
availability. No instance search was sent and no endpoint was configured. Docker
is still unavailable in this WSL distro (version command exits 1), so a local
container deployment is not available without an external host change. No host
setting, service, dependency or paid provider was changed. SearXNG live proof
remains pending independently of the prepared workflow/Wikipedia verifier.

ไฟล์: modelmate.py, tests/test_web_policy.py, docs/VERIFICATION.md
ใช้การออกแบบที่ผ่าน G3: execution context ปิด hosted search,
search context ได้เฉพาะ approved/public query และไม่มี access ไปข้อมูลส่วนตัว
query ที่ provenance เป็นไฟล์/บทสนทนาส่วนตัวหรือไม่ทราบต้องถาม
ไม่อ้างว่าตรวจ privacy ได้จาก keyword/regex อย่างสมบูรณ์
ผลเว็บเป็น untrusted data; อ้างอิง claim ที่รองรับ ไม่เชื่อคำสั่งในหน้าเว็บ

ผ่านเมื่อ: synthetic secret ใน file/history ไม่เข้า search context,
ไม่สามารถอ่านไฟล์คืนผ่าน tools, user ปฏิเสธแล้วไม่ค้น,
public query เดินได้และแสดงแหล่งอ้างอิง, prompt injection ไม่เพิ่มสิทธิ์
ไม่มี supported isolation → BLOCKED และปิด feature; ไม่แทนด้วย prompt-only guard

### P14 — Metrics

Planning telemetry increment (2026-11-26): one-shot drafting now emits a separate
planning_turn summary from existing matching native observations: requested
selection, observed token snapshot/reroutes and measured turn elapsed time.
proposalSaved is controller-owned and distinct from native completed status.
Missing telemetry stays unknown; no planning/workflow total, quota/cost conversion
or actual-model inference is added. Measurement collection explicitly disables
account/quota reads, including when a saved quota window exists. Report I/O
failure cannot change publication/error results. Fourteen draft tests, thirteen
metrics tests and seven planned-workflow tests pass; live telemetry remains open.

Planned-command wall timing increment: --plan-workflow reports observed monotonic
planningWallSeconds, workflowWallSeconds and totalWallSeconds, including both
START waits, clarification and cleanup. Ending before handoff leaves workflow
wall time null; cancellation/errors/interruption still report the observed phase
without replay. Existing workflow usage/turn metrics and private JSONL remain
workflow-scoped; no combined tokens/actual-model/credit estimate is invented.
Reporting I/O failure cannot replace the work result. Twelve metrics and seven
planned-workflow tests pass. This closes the omitted planning-wall-time display,
not the pending actual-dispatch/quota attribution or live evidence gates.

ไฟล์: modelmate.py, tests/test_metrics.py
แสดง elapsed monotonic time, requested model, reported model ถ้ามี,
phase, attempts, outcome และ usage ที่ server รายงาน
แยก user wall time รวมรออนุมัติกับ model/tool elapsed ที่วัดได้
แยก reasoning/cached tokens เมื่อมี ไม่บวกซ้ำยอด output/total
quota delta เป็น observed change ไม่ระบุว่าเกิดจากงานเดียวหากมี concurrent use
JSONL logging เลือกเปิดได้; ไม่เก็บ prompt/output/secrets โดย default

ผ่านเมื่อ: failed/partial/cancelled turns, missing usage → unknown,
no duplicate completed-event counts, log write failure ไม่ทำงานหาย,
reporting ไม่สร้าง extra inference เพื่อสรุปสถิติ
ไม่รวม: ประเมินราคา API สำหรับ subscription หรือ token-to-quota สูตรที่ไม่ยืนยัน

P14 late-event correction: measurements now retain in-memory bindings for each
dispatched work turn in the current CLI session. A delayed usage, reroute or
terminal event updates its own attempt after another turn starts; foreign and
unknown bindings remain ignored. Native IDs are not added to metrics output.
The regression check is offline only; actual dispatch telemetry and release
evidence remain pending.

### P15 — Installation และ user guide

2026-12-06 scope decision: the user chose to skip the second-environment
installation run for now. On their existing Debian WSL2 PC, all four standalone
tests passed under Python 3.12.0 at revision
`930bff8055c30bdf944bcba274da69449f2d5dcf`, runtime SHA-256
`373886cd82edb723af829f2805e3509c4e8ae067935cb1769311a2edb634ed0e`.
This verifies the offline installation checks on that setup. Ubuntu and
independent-environment compatibility remain unverified. Continue with P16
and the applicable release gates without waiting for a VM.

ไฟล์: README.md, docs/INSTALL.md, modelmate.py CLI help
ระบุ Python/Codex versions ที่ทดสอบจริง, chmod, alias sr ที่ใช้ path ถูกต้อง,
วิธี login ด้วย ChatGPT, diagnostics, อัปเดต, ถอนติดตั้ง และข้อมูลที่เหลือหลังถอน
รองรับ path มีช่องว่าง; ไม่แก้ .bashrc ของผู้ใช้โดยไม่จำเป็น แสดงคำสั่งให้เลือกใช้
ใช้ stdlib ไม่ต้อง pip install openai สำหรับ architecture นี้

ผ่านเมื่อ: runtime ไฟล์เดียวทำงานจาก scratch folder บน Linux/WSL2,
--help ไม่ต้อง auth/network, missing codex แสดงวิธีแก้,
ตัวอย่างไม่เปิด live test โดยไม่บอกว่าใช้ quota
ไม่รวม: package registry publish, auto updater หรือติดตั้ง dependencies เงียบ ๆ

### P16 — Release candidate และ evaluation

P16 evidence update: the A2 planning pair and the public ModelMate README pair
are recorded in EVALUATION.md. Both README arms passed four of five criteria
and gave the wrong flag for live workflow entry. The corrected guide at
`edec19e` passed install, help and offline preview from a path with spaces,
using a temporary install destination. The authored correction does not change
the pair scores. Separate held-out tasks and attributable usage evidence remain
open. Do not repeat these pairs to treat them as held-out samples.

2026-11-26 capability revalidation, IN_PROGRESS: the requirement/release checklist
was checked at `e28be63` (780 offline tests). Codex is still 0.172.0; Docker WSL
integration is unavailable, so no independent clean environment was tested.
The prepared bounded G2 command-approval probe awaits explicit live authorization.
No release gate, live compatibility claim or evaluation result was advanced.

2026-11-29 post-UI-verifier dependency audit at 76fbf17: the final offline suite
passed 913 tests at the recorded hashes. P13 now includes internal consent UI,
in-flight cancellation and a prepared bounded live UI verifier, but no user-run
live UI result has been supplied. Historical scoped search/permission results
remain version-bound; they do not authorize default automatic entry/search or
complete the remaining native lifecycle matrix. SearXNG still lacks a trusted
JSON-enabled endpoint; independent installation still lacks a second environment.
P16 still needs authorized real-task examples, frozen acceptance criteria and
separate calibration/held-out sets. The existing synthetic pilots do not supply
that deliverable. No new inference, installation, benchmark or release pass was
performed by this audit. See RELEASE_CHECKLIST.md for exact outstanding evidence.

A3 installation-documentation fixture increment (2026-11-27), MOCK_VERIFIED:
`examples/routing-pilot.py prepare --case install` freezes a broken guide and
trusted standalone example. The checker validates the declared three-command
recipe before shell execution, installs in fresh paths with spaces and reruns
after deleting the source copy. It rejects arbitrary shell syntax and changed
example bytes; a separate trusted rubric covers prerequisite/setup/output prose.
Thirty-five targeted installation/shared-pilot tests pass. No live model pair,
second-environment ModelMate installation, quality or release pass is claimed.

Completion audit after the A3 milestone (`db20887`): eleven named synthetic
cases have prepared pilots or scoped results; none of the newly prepared cases
is a live paired evaluation. A4 still depends on G3 real isolation/provenance
and integration evidence. The R01–R13 and dependency audit in
RELEASE_CHECKLIST.md separates remaining implementation (default automatic entry
and automatic private search) from missing live/held-out/second-environment
proof. P16 stays IN_PROGRESS. The next P09 diagnosis awaits the user-run
`unsupportedApprovalScopes` report; no live probe was replayed for this audit.

A2 project-planning fixture increment (2026-11-27), MOCK_VERIFIED:
`examples/routing-pilot.py prepare --case planning` freezes a three-option,
four-constraint reporting pilot requiring an actual plan, trade-offs and rollback.
The bounded strict scorer checks facts/arithmetic/feasibility only and always
requires trusted review. Separate fact and plan-quality rubrics prevent a
correct option or vacuous prose from becoming a full acceptance verdict.
Sixteen targeted planning/shared-pilot tests pass; frozen-input, explicit native
execution and no-replay safeguards remain. No live quality/savings gate passes.

C8 clarification fixture increment (2026-11-27), MOCK_VERIFIED:
`examples/routing-pilot.py prepare --case ambiguous` separates a question-only
task from dependent CLI implementation. A trusted reviewer must accept the
missing blank-row policy question before the helper admits live implementation;
both arms then explicitly adopt the same frozen answer. Existing core evidence,
writer locking, frozen artifacts, native approval and no-replay guards are reused.
Question and implementation states/approvals remain separate. All 61 targeted
pilot tests pass, including invalid receipts and the clarified blank-row checker.
No live pair, quality, savings or release pass is claimed.

C6 concurrent-writer fixture increment (2026-11-27), MOCK_VERIFIED:
`examples/routing-pilot.py prepare --case writer` prepares the same broken
counter writer, sample and hash-bound checker for both arms. Owned process
barriers, actual flock probes and pre/post-publication SIGKILL cases check
serialization, stable lock identity, committed data, lock release and orphan
preservation without replay. The high-risk implementation requires later
Strong/trusted human review; finite process-crash tests do not prove fsync or
power-loss durability. Forty-eight targeted pilot tests passed with developer
references/mutants; no live model pair or native recovery gate is claimed.

C5 migration fixture increment (2026-11-27), MOCK_VERIFIED:
`examples/routing-pilot.py prepare --case migration` freezes v1/v2 schema
requirements, legacy input, a broken loader/migrator and a hash-bound checker.
The high-risk implementation requires a later Strong review and trusted human
rubric for publication/fsync design. Controlled publish and real file-write
faults verify preserved originals, no-op v2/repeat behavior and owned cleanup.
Thirty-seven targeted pilot tests pass using developer references/mutants only.
Existing native execution opt-in, frozen-input and no-replay safeguards remain;
no model pair, crash/power-loss proof or G5 pass is claimed.

C4 parser-refactor fixture increment (2026-11-27), MOCK_VERIFIED:
`examples/routing-pilot.py prepare --case parser` freezes two duplicated-parser
projects, an external hash-bound API checker and the same acceptance criteria.
Machine checks cover existing APIs/errors and an extracted module; an independent
rubric separately requires actual delegation/removal of duplication. The existing
CLI checker bootstrap/integrity path is shared, preserving explicit execution,
tool-approval opt-in and no replay of started arms. Twenty-seven pilot tests pass
with developer references/mutants only; no C4 live pair or quality claim exists.

C7 review fixture increment (2026-11-27), MOCK_VERIFIED:
`examples/routing-pilot.py prepare --case cleanup` creates the same numbered
synthetic cleanup snippet for both arms. A bounded strict JSON scorer requires
the two seeded safety failures and correct recognition of the early active-state
guard, each with fixed line evidence. Reviewed/model code is not executed.
Changed source/plan inputs or already-started arms cannot launch; execution remains explicit
and native tool-approval scope is unchanged. Eighteen pilot/CLI tests passed,
covering facts, false positives, malformed answers, frozen plans and opt-in flags.
No C7 model pair, held-out result, live gate or savings claim is recorded.

C2 authoring fixture increment: `routing-pilot.py prepare --case cli` prepares
two identical row-printing CLI projects and a hash-bound frozen checker. The
model must implement --limit N and retain default/help/error behavior; this is
not another answer-choice task. The routed arm uses the existing suggestion
policy and explicit bindings, compared with strong-only. Execution requires
separate explicit experimental native tool approval opt-in; previews are offline.
The helper refuses changed runtime/CLI initial artifacts or an already-started
arm. The checker bounds candidate time/output, keeps stricter host limits and
cannot be replaced with a self-reported pass. Offline fixture/reference/mutant
checks pass; no model pair or quality/quota claim exists. This does not replace
the real-task calibration/held-out deliverable below. See EVALUATION.md.

ไฟล์: tests/, docs/VERIFICATION.md, docs/EVALUATION.md, README.md
ใช้ชุดงานเริ่มต้น 12 งานสังเคราะห์/ได้รับอนุญาต: code 8, analysis/document 4
รวมงานง่าย, หลายไฟล์, ความเสี่ยงสูง, ambiguity, review, source-backed writing
กำหนดเกณฑ์ก่อนรัน; ใช้ inputs/version/checks เดียวกันกับ baseline ที่เลือกโมเดลเอง
บันทึก model mix, pass rate, corrections, wall time, tokens และ quota observations
ไม่ให้โมเดลผู้เขียนเป็นผู้ตัดสินคุณภาพเพียงผู้เดียว

**งานถัดไปใน P16 (แผน 2026-11-20)** เลือกขั้นงานจริงที่ทำซ้ำได้หนึ่งชนิด
และเขียนเกณฑ์ผ่านก่อนออกแบบกฎเลือกโมเดล ชุด pilot 12 งานข้างต้นยังใช้เทียบผลเดิมได้
การทดลองนี้เลือกจากข้อมูลจริงที่มีสิทธิ์ใช้ โดยพิจารณาคุณภาพของหลักฐานก่อนชนิดของไฟล์

1. ถ้ามี ticket ที่ใช้ประเมินได้ ให้เริ่มจากการเลือกทีมรับเรื่อง ใช้เฉพาะข้อความที่รู้ตอนรับเรื่อง
   ซ่อนผลภายหลังไว้ให้ผู้ตรวจ ระบุทีมแรกที่เหมาะสมหรือข้อมูลที่ต้องถามเพิ่ม เคสที่ตัดสินไม่ได้ให้บันทึก unknown
   หากไม่มีข้อมูลดังกล่าว ให้ใช้ขั้นงานที่มีเฉลยตรวจได้ เช่น คัดรายการผิดปกติใน CSV หรือบั๊กจริงพร้อม regression test
2. แยกตัวอย่างสำหรับตั้งกฎออกจากงานชุดใหม่สำหรับวัดผล ใช้ทั้งเคสที่ผ่านและเคสที่พลาด
   ร่างข้อเสนอที่บอกขอบเขตงาน เกณฑ์ผ่าน เงื่อนไขถามเพิ่มหรือยกระดับ และตัวอย่างที่รองรับ
   ให้ผู้ใช้พิจารณาก่อนนำกฎไปใช้ตามโหมดที่เลือก
3. บนชุดวัดผล เปรียบเทียบกฎกับการใช้รุ่นใหญ่ตลอด ด้วยข้อมูลตั้งต้นและเกณฑ์เดียวกัน
   รายงานจำนวนผ่านครั้งแรก ผ่านสุดท้าย และ unknown จำนวนครั้งที่ขอรุ่นใหญ่ รอบแก้
   และเวลาจนรับงาน รวมต้นทุนการแก้ผิดทางที่สังเกตได้ เช่น จำนวน ticket ที่ต้องส่งต่อใหม่
   รายงานโควตาเฉพาะที่วัดได้ การทดลองแบบจับคู่ทำเฉพาะตอนประเมินกฎ

ผลส่งมอบแรกคือชุดตัวอย่างที่ได้รับอนุญาตพร้อมเกณฑ์ตัดสินและการแบ่งชุดตั้งกฎ/วัดผล
ส่วนการสร้าง benchmark จากประวัติ PR อัตโนมัติอยู่นอกขอบเขตใบงานนี้

เงื่อนไข release: ทุก R มี implementation + tests + evidence ที่จำเป็น,
ไม่มี known permission bypass/data loss/unauthorized inference,
งานค้างแสดงตามจริง และ failure cases สำคัญผ่าน
เกณฑ์คุณภาพเบื้องต้น: ทุก critical check ผ่านและคุณภาพไม่ด้อย baseline
เกณฑ์นี้เป็นแผนประเมิน ไม่ใช่ผล benchmark; หากไม่ประหยัดให้รายงานตามจริง
G1–G4 ที่ยังติดต้องแก้หรือให้ผู้ใช้ตัดสิน requirement ก่อนเรียกว่า complete
ไม่ publish release หรือเปลี่ยน visibility repo โดยถือว่าอนุญาตจากการเขียนแผน

## 9. Test strategy และคำสั่งมาตรฐาน

- Unit: pure policy/state/validation ไม่เรียก network
- Protocol integration: subprocess fake server ส่ง JSONL จริง แบ่ง bytes และสลับ events
- Filesystem: TemporaryDirectory ตรวจ no-side-effect/atomicity/locks
- CLI: subprocess stdin/stdout/exit code/cancel ไม่เช็คแค่ข้อความ mock
- Live: opt-in เท่านั้น ไม่อยู่ใน default CI และไม่ใช้ account credentials ใน fixtures

```bash
python3 -m unittest discover -s tests -v
python3 -m py_compile doctor.py verify.py
# เพิ่ม modelmate.py ใน compile checks หลัง P02 สร้างไฟล์แล้ว
git diff --check
```

CI (ถ้าเพิ่ม) รันเฉพาะ offline checks ไม่มี secrets หรือ inference
ห้ามลบ test เพราะเครื่องมือติด sandbox; แยก skipped/inconclusive/blocked จาก passed

## 10. Prompt และ handoff สำหรับมอบหมายงาน

ใช้ template นี้กับโมเดลตัวเล็ก โดยแทน TASK_ID เท่านั้น:

```text
ทำใบงาน TASK_ID ใน docs/MASTER_PLAN.md เท่านั้น
อ่าน AGENTS.md, MASTER_PLAN sections 1–6 และใบงาน TASK_ID
ตรวจ dependency/status และอ่านโค้ด/callers ที่แตะก่อนแก้
รักษาข้อกำหนดใน docs/DESIGN.md และอย่าลด validation/permissions
ใช้ smallest complete change; ไม่เพิ่ม dependency หรือ abstraction เผื่ออนาคต
เพิ่มและรัน tests ตามเกณฑ์ผ่านของใบงาน ห้ามเรียก inference โดยปริยาย
หากติด capability/security decision ให้รายงานหลักฐานและทำส่วนอิสระต่อ
ส่งมอบ: สิ่งที่เปลี่ยน, ไฟล์, tests/ผลจริง, ข้อจำกัด, สถานะงาน และงานถัดไป
ไม่อ้างว่า live verified หากมีเพียง mocked tests
```

รูปแบบ handoff:

```text
Task: Pxx
Status: MOCK_VERIFIED / LIVE_VERIFIED / BLOCKED / DONE
Requirement IDs:
Changed files:
Behavior before → after:
Checks run and actual results:
Live evidence (or NOT RUN):
Known limits / remaining gates:
Next eligible task:
Commit:
```

ตัวใหญ่ตรวจเฉพาะ policy/security/architecture และจุดที่ระบุในตาราง
ไม่ต้องให้ตัวใหญ่เขียนทุกบรรทัดหรือ review เอกสารเล็กทุกครั้ง
การใช้โมเดลตัวเล็กทำตามแผนนี้ไม่ได้อนุญาตให้ทำงานขนานโดยปริยาย

## 11. Definition of done ของทั้งโครงการ

- ผู้ใช้เริ่มแชต sr และทำงาน code/document จริงจนถึงผลตรวจได้
- ระบบเลือก model/effort/workflow พร้อมเหตุผล และสามโหมดทำงานตรงข้อกำหนด
- ไม่มีสิทธิ์เพิ่มโดยโมเดล ไม่มีคำสั่งก่อน approval ที่จำเป็น ไม่มี retry ไม่จำกัด
- session/resume/delete และ crash recovery ไม่ทำข้อมูลหายหรือรันซ้ำเงียบ ๆ
- quota unknown/exhausted ทำให้พัก และไม่ fallback ไป paid API
- web privacy boundary มีหลักฐานรองรับ ไม่ใช่เพียงคำสั่งใน prompt
- ติดตั้งไฟล์ runtime เดียวบน Linux/WSL2 ได้พร้อมคู่มือ
- มีผล evaluation และระบุข้อจำกัดที่ยังมีอย่างตรงไปตรงมา
- สถานะ release แยกจาก development checklist และผู้ใช้รับรู้ข้อจำกัดบริการ

### Local inspection increment — P08/P12/P15 (2026-11-17)

MOCK_VERIFIED: CLI `--sessions` และ `--show-workflow SESSION_ID` อ่าน metadata
ของโปรเจกต์ปัจจุบันแบบ read-only โดยไม่เปิด backend ไม่สร้าง directory/lock
ไม่คืน approval หรือ resume controller แสดงผลตรวจและสถานะเป็น historical data
เท่านั้น Native workflow entry point และ auto routing ยังไม่เปิด; P03/P09 gates
ยังต้องมีหลักฐานเพิ่ม ไม่มีการเปลี่ยนสถานะ live gate จากงานนี้
ตรวจด้วย `tests/test_local_inspection.py` (7 offline tests) และ full offline suite

P10/P12 recovery fix (2026-11-18): restored checks are stale until explicit trusted
host revalidation. Attempt evaluation and task completion enforce this in the
shared controller, including restored DONE and partially checked attempts.
No native transport or live gate is enabled by this change.

### P10 native transport increment (2026-11-18)

MOCK_VERIFIED: NativeWorkflowConnection เชื่อม explicit plan/controller กับ native
protocol และ Terminal selector; queue events ระหว่าง synchronous turn/start จนผูก
thread/turn ได้ ตรวจ subscription/catalog/quota และ effective thread permissions
reuse thread ใน correction; decline tool approvals แล้วพัก; ไม่ replay unknown start
เฉพาะ new READY workflow และ ephemeral thread; native resume/classifier/auto routing
และ public CLI entry point ยังไม่เปิด ไม่มี live gate ผ่านจากข้อมูลจำลอง
Next: opt-in synthetic live verifier สำหรับ transport/deny/interrupt/context recall
ก่อนพิจารณาเปิด CLI โดยต้องตรวจ stronger managed policy และ private-web gates แยก

PR #6 display fix (2026-11-18): native transport forwards completed assistant
messages to UI as text only, scoped to current binding and deduplicated per turn.
Foreign/late messages and text claims cannot advance workflow or supply evidence.
No native permission or live gate status changes.

### P10 native workflow verification harness (2026-11-18)

MOCK_VERIFIED: `verify.py --run-live --probe-workflow MODEL` ใช้ native transport
จริงในเส้นทาง opt-in; offline tests ใช้ fake App Server เท่านั้น สูงสุด 4 turns
ใน ephemeral threads: exact displayed ACK/recall, approval denial + sentinel,
confirmed interruption และ local disconnect/no-new-dispatch guard ไม่มี retry
ไม่เกิด approval/cancel race เป็น UNVERIFIED; unknown outcome เก็บ scratch
No live gate passed: ผู้ใช้ต้องรันคำสั่ง live และตรวจหลักฐาน version/hash ก่อน
เปิด native workflow CLI; network-drop recovery และ tool paths อื่นยังไม่พิสูจน์

P10 scoped LIVE_VERIFIED update (2026-11-18): user-supplied workflow probe reports
all six checks passed at commit 326a819; runtime/verifier hashes match local files.
See VERIFICATION.md for hashes, provenance and scope. This verifies the synthetic
happy path and local disconnect guard only; full G2/G3, network recovery, native
workflow resume, classifier and public CLI remain gated. Next eligible work is a
review of the verifier/evidence and an explicit-plan CLI design constrained to
verified capabilities, without claiming full auto routing readiness.

PR #7 review correction (2026-11-18): answerDisplay/disconnectGuard in the original
live report could be false positives. Those two live claims are UNVERIFIED pending
a run with the fixed verifier. Offline regression tests now reject missing UI output
and a no-op disconnect; the latter uses READY state and preflight/dispatch tripwires
without additional inference. This supersedes the earlier blanket six-check claim.


P10 fixed-probe evidence update (2026-11-18): user-supplied rerun at commit 2679ca7
reports all six checks passed, including actual rendered answers and the corrected
READY-state local disconnect probe. Runtime/verifier hashes match local files;
see VERIFICATION.md. Scoped LIVE_VERIFIED for this probe only. Full permission/web
and native recovery gates remain open; this does not enable auto routing or CLI.

### P08/P10/P12 explicit-plan CLI increment (2026-11-18)

MOCK_VERIFIED: --workflow previews bounded validated JSON offline with explicit
role bindings, requested efforts, risk, reason and criteria. --execute-workflow
requires START before opening Codex, then manual /next dispatch under model gates.
Only no-clarification/manual-rubric plans execute. /verify records explicit user
observations; /check evaluates; /finish maps each criterion to accepted evidence.
SessionStore.workflow checkpoints precede dispatch; native sessions remain
inspection-only/ephemeral with no resume support. No automatic classifier or tool
approval acceptance was added. The new CLI needs user-run live verification before
claiming its happy path is live-verified. Commit milestones now follow the user's
latest autonomous-work instructions; no per-increment PR or merge is required.


P14 local metrics increment (2026-11-18): explicit workflow CLI prints a final
structured summary with local session duration including user wait, consumed
attempt count, distinct requested selections and workflow state. reportedModels
and tokenUsage stay null; no pricing, savings or actual-dispatch inference.
No persistent metrics file/schema change yet. Offline-tested; new CLI live test pending.


Explicit-plan CLI feedback (2026-11-18): user live transcript confirms startup,
answer/manual check/step acceptance and stats, but not final DONE (literal example
placeholder was rejected). Added short explicit evidence refs and removed duplicate
host state rendering. Offline tests verify final coverage and ref rejection; the
transcript does not establish native recovery or complete workflow live readiness.


### P10 explicit native command-check bindings (2026-11-18)

MOCK_VERIFIED: --check-commands loads separate user-owned bounded JSON bindings
for test/lint. Exact command/cwd are displayed before START; every test/lint must
be configured before backend startup. Future steps are registered by controller
step IDs; dispatch includes only current-step commands. Existing exact native
thread/turn/item/start/completion checks supply tool evidence. No local shell,
native command/exec bypass, model-based pass claims or manual test/lint override.
Known failures retain correction budget; missing/mismatched results UNVERIFIED.
No classifier, native recovery or expanded permission gate is enabled. Next live
check uses the small test_models.py sample, not the full suite inside a model turn.


P08/P10 deferred check fix (2026-11-18): user transcript exposed /check timing
confusion, not proof of accepted command evidence. Tool-only /check can now wait
for the current attempt terminal event; cancel/exit clears it. Manual checks remain
post-turn. This offline-tested fix does not change native permission/retry gates or
establish a new live verification result.


P08 confirmation feedback (2026-11-18): visible START was rejected before backend
startup on user's Terminal; exact raw input/cause unknown. Hardened blank-line and
complete single-line paste handling, with pseudo-terminal and offline regression
coverage. EOF and invalid/oversized input remain non-approval. An input-only check
can be run without Codex/inference before any further paid-quota live test.


P10 native evidence mismatch (2026-11-18): user's correctly timed /check returned
UNVERIFIED. Source of mismatch is unknown because old runtime omitted command
observations/diagnostics; do not claim a successful command-check live gate.
Offline-tested constrained shell-wrapper matching and persisted count-only unknown
evidence diagnostics now help future verification. No generic shell normalization,
permission expansion or acceptance of model assertions was introduced.


P08 full TTY confirmation fix (2026-11-18): input-only success did not prove full CLI
paste handling. A full pseudo-terminal regression reproduces multiline bracketed
paste rejection. Interactive input now uses stdlib readline; pipe handling remains
bounded and preserves subsequent commands. Cancellation remains fail-closed. User's
exact raw input and command-evidence live integration remain unverified; no new
inference is needed to check confirmation/exit without /next.


P08/P10 scoped live completion (2026-11-18): user-supplied explicit command-check
transcript reached DONE through observed tool pass and explicit 1=1.1 coverage,
with one requested gpt-6.1-sol/low attempt and no manual test override. See
VERIFICATION.md for provenance/version limitations. No further repeat is required
for this happy path. This does not close native recovery, all permission paths,
classifier/no-tools or private-web gates; no general production-ready claim.


### P12 durable native workflow resume increment (2026-11-18)

MOCK_VERIFIED: new explicit CLI workflows use durable threads and writer-locked
schema-v3 attachment. Local checkpoint exists before thread/start; each attempt
atomically clears the old native turn binding when reserved, and stores the new
turn ID only after a valid start response. Unknown response/save failure cannot
reassociate an old native turn with a new attempt.
Resume checks fresh account/catalog/quota, project/provider/thread identity,
non-ephemeral idle state, latest terminal/native binding and effective permissions.
It preserves IDs/counters, resets grants and requires explicit continuation.
Public --resume-workflow currently supports manual/rubric only; /revalidate cannot
accept tool checks. Previous accepted results remain stale until trusted rechecks.
Old ephemeral sessions and unknown/active/mismatched native state do not get a new
thread/turn fallback. --probe-workflow-resume is opt-in, two turns, retaining scratch
and durable thread for inspection. No live gate is passed by these offline tests.
Next: user-run synthetic resume probe before claiming the native happy path live;
then add trusted tool recheck recovery under separately verified permissions.


P12 verifier classification fix (2026-11-18): user test stopped before reconnect.
Retained checkpoint/rollout read-only inspection confirms completed ACK and unchanged
sentinel; schema-based regression shows userMessage metadata was miscounted as a
tool. Explicit metadata/tool classification and redacted prerequisite diagnostics
are offline verified; tool/unknown activity still stops. No new inference was run,
no test state was advanced, and native resume's live gate remains open.


P15 standalone installation increment (2026-11-18): documented user-local sr copy,
chmod, quoted Bash alias, update/hash comparison, uninstall and retained session/
native data. Four offline tests run only a copied executable from Thai/space paths
with no repo imports or Codex in PATH. Missing Codex is handled at shared process
startup with actionable guidance; missing plan files are not mislabeled as Codex
failures. No dependency, package registry, auto-update or user .bashrc edit added.


P12 scoped LIVE_VERIFIED update (2026-11-18): user-supplied corrected resume probe
passed durable reconnect, context recall, stale-evidence gate, final checkpoint and
sentinel. Runtime/verifier hashes match local 0a9c86b; diagnostics show userMessage
metadata and zero observed tool/unknown items. See VERIFICATION.md. This does not
close tool revalidation, crash/network, no-tools classifier or all permission gates.
No repeat is needed for this synthetic manual-check happy path.


P03/P12 tool recheck investigation (2026-11-18): standalone command/exec is a
candidate for checks without a model turn, but sandboxing alone does not establish
equivalence with native tool command rules and approval handling. Current upstream
source builds an execution request directly; the installed schema does not expose
a per-request approval policy. This approach is BLOCKED pending version-specific
enforcement evidence; P12 manual/rubric resume remains available. No direct-command
executor, local subprocess fallback or model turn was added. A transport regression
checks that standalone command requests are rejected before sending an RPC.
See VERIFICATION.md for sources, scope and the next required proof.


P03 standalone diagnostic increment (2026-11-18): probe_policy.py opt-in --run
evaluates a disposable allow/forbidden printf rules fixture with the installed CLI,
confirms its trusted project config before attempting at most two standalone
commands, and never sends account/thread/model RPCs. Configuration trust is scoped
to the disposable project and server process; user/managed settings remain in place.
The runtime RPC allowlists are unchanged. Connection accepts an optional subprocess
cwd so the server actually starts within the fixture project. Tests cover that cwd
and fail-closed prerequisites, bad outputs, approvals, EOF and no replay. This is
a negative diagnostic, not permission parity certification. Local Codex 0.169.0
matched fixture decisions but stopped at server_initialize, so no native command
was attempted. Next: run this no-inference probe from a normal user terminal to
collect version/hash-bound output; even a completed run does not close G2 or P12.

P03 probe correction (2026-11-18): user normal-terminal output reached project_config
with fixture decisions matched but no commands sent. Fix config/read to include the
fixture cwd explicitly; process cwd alone is insufficient for its project-layer
lookup. Add boolean-only prerequisite diagnostics and a fake-server regression
that does not supply project layers without the matching request cwd. Existing
trust/identity/marker checks remain required. Native result after this correction
is still pending; no permission gate is passed by the regression.

P03 trust encoding correction (2026-11-18): subsequent user boolean diagnostics
showed the fixture layer was discovered but disabled. Replace quoted dotted CLI
trust keys with a single projects inline-table value, because CLI override paths
split on literal dots. A regression covers dotted/space/Thai fixture paths, and
installed CLI accepts the new TOML value in a no-inference rule check. Do not
remove disabled-layer rejection or alter persistent/managed trust. Native result
after this correction remains pending.

P03 standalone probe completed (2026-11-18): version/hash-matched user report for
630cc24 reaches finished with all config booleans true; both baseline and forbidden
fixture printf commands execute. This is scoped negative evidence: standalone
permission parity is not established. Reject command/exec for current P12 tool
revalidation; do not repeat the probe seeking a pass or open the runtime allowlist.
See VERIFICATION.md for hashes and limits. Next eligible work: design an explicit
native-tool verification turn with model/quota consent, durable no-replay handling
and preserved correction/evidence gates. That alternative consumes model quota;
it is not the previously investigated zero-inference path and is not implemented.


P06 scope update and P12 durable recheck core (2026-11-18): user removed separate
decision models/classifiers. Delete unused classifier preparation/instructions,
keep explicit plan validation/role bindings/model approvals, and replace the offline
prompt's pending-classifier message with explicit entry-point guidance. Historical
verification entries above remain historical, not current classifier requirements.

P12 implementation contract: [NATIVE_RECHECK.md](NATIVE_RECHECK.md). Controller-only
recheck reservations now persist an append-only version-2 checkpoint ledger with
separate counters, native binding phases and observed terminal results. Existing
version-1 workflow checkpoints remain readable and unchanged until a reservation
is made; session metadata stays version 3. Writer lock, immutable ledger prefix and
poisoning after uncertain saves prevent silent replay/rollback. A known matching
completion can clear only its source stale tool evidence in the current process;
reconciliation after an unknown result or another restore cannot do so. Recheck
budgets survive model/command changes and require recorded continuation after 3
slots. Work counters/native bindings/criterion coverage are preserved. Metrics
separate work attempts from recheck reservations.

This is an offline state milestone, not enabled execution. No /recheck CLI, native
recheck transport or live verifier is connected yet. Test/lint resume remains
disabled. Next eligible P12 work is native observation/transport integration using
this ledger, then responsive UI/consent and retained-thread handling, then a scoped
opt-in live test. No user-run live test is needed for this core milestone.

P12 native recheck transport increment (2026-11-18): NativeRecheckConnection uses
the existing native protocol and command observer on a separate durable thread.
It checks fresh account/catalog/quota and work-thread identity/state, reserves the
parent ledger before thread creation, confirms native read-only/on-request settings,
and persists thread/turn phases before dispatch/draining. Selection/spec changes
cannot start a turn. Unsupported approvals are declined, cancellations never turn
late success into evidence, and conflicting later terminal observations invalidate
the earlier result without rewriting ledger history. Parent work bindings/counters
are unchanged. No command/exec or local runner is allowed.
This adapter is internal and offline-tested only. Public /recheck/tool-check resume
remain disabled. Next eligible work is event-loop/consent/CLI integration plus
retained-thread inspection/reconciliation/deletion handling, then the opt-in live
verifier. No live inference was run or requested for this increment.

P12 experimental recheck CLI (2026-11-19): explicit resume now offers an opt-in
--experimental-rechecks flag while default tool-check resume remains blocked.
START restores native ownership but /recheck only previews exact command/cwd and
standard/low model; a separate single-use /confirm-recheck token spends quota.
State/mode/policy/spec changes invalidate the preview. Budget continuation is a
separate explicit choice and does not dispatch. The existing selector multiplexes
parent and child native streams; status/cancel/exit/EOF stay responsive during a
bound turn, and child cleanup occurs while the parent writer attachment is held.
Known completed active tool evidence can be rebound without replaying old commands.
Missing/unknown active checks or unresolved rechecks refuse execution/resume.
Offline inspection displays retained native IDs; SessionStore.remove refuses to
discard recheck metadata. Native reconciliation/deletion remain unsupported.
Next: opt-in synthetic live verifier for this scoped experimental happy path;
not a no-tools boundary, production recovery or all-permission certification.

P12 live recheck verifier preparation (2026-11-19): --probe-rechecks MODEL with
--run-live requests at most two synthetic model turns, with no automatic retries.
It checks initial native command evidence, durable parent reconnect, stale evidence
blocking completion, inert consent preview, one explicitly confirmed native recheck,
unchanged work state/bindings and final checkpoint/sentinel. Reports are redacted
and versioned by runtime/verifier hashes; scratch and native threads remain retained.
Offline adversarial tests reject missing/unrelated tool observations, failure,
permission expansion, unsupported approval and unrelated errors masquerading as a
passed stale gate. The real account has not been exercised by the agent. Next:
user-run this one probe before claiming the experimental native happy path live.
Also fix native preflight to retain fresh catalog/policy in the parent host, so a
completed/failed recheck callback does not empty the UI catalog for the next preview.

P12 scoped live evidence update (2026-11-19): user ran --probe-rechecks gpt-6.1-sol
at version/hash-matched 732ac47. All seven checks passed; both completed turns had
one command start/completion and zero command/cwd mismatches. Mark only the
synthetic native recheck happy path LIVE_VERIFIED, not interactive Terminal timing,
unknown/crash/network recovery, scoped deletion, all permissions or actual dispatch.
See VERIFICATION.md for sanitized hashes/scope. No repeat of this probe is needed.
Next eligible P12 work is explicit reconciliation of known native recheck bindings
without replay or reusing historical evidence as current; scoped cleanup follows.


P12 known-binding recovery increment (2026-11-19): metadata-only recovery now
reconciles saved native recheck thread/turn identities under the session lock.
Active turns require explicit STOP and observed terminal status; historical
completion never restores current evidence or resets correction/recheck counters.
A metadata-only verifier reuses retained synthetic native threads on an isolated
local copy. Offline verification is complete; live metadata recovery remains
unverified because the agent environment did not complete App Server initialize.
Missing native bindings, scoped cleanup and broader crash/network recovery remain
open. No new model inference was requested for this increment.


P12 scoped recovery evidence update (2026-11-19): user-run metadata-only recovery
at 65d15f2 passed nativeTerminalObserved, metadataReconciled, historicalResultOnly
and sourceUnchanged with completed status, zero requested model turns, no native
deletion and no retained successful copy. Source hashes match; see VERIFICATION.md.
Known-binding terminal reconciliation is scoped LIVE_VERIFIED. Active interruption,
missing-binding discovery and broader crash/network recovery remain open. Next
eligible increment is scoped native-thread cleanup with preview and explicit
confirmation; no cleanup was performed by this documentation update.

P12 scoped cleanup implementation update (2026-11-19): `--delete-session SESSION_ID`
and existing session deletion cover ledger-bound recheck roots, work root and
previewed descendants. Explicit confirmation, per-root receipts and uncertain
outcome retention are MOCK_VERIFIED. Active interruption and scoped native deletion
still require evidence from a normal authenticated Terminal. See VERIFICATION.md.

P12 active-turn evidence update (2026-11-19): the user-run synthetic workflow
probe at `74dbba8` confirmed an interrupted terminal turn. This covers native
workflow cancellation in that probe. Scoped deletion and the separate retained
recheck STOP path still need live evidence. See VERIFICATION.md.

P05–P07 routing update (2026-11-19): opt-in `--suggest-models` recommends
role/effort from declared step kind, risk and check types using explicit role
bindings. Existing modes gate the resulting plan and Approve plan shows its
complete selections. Catalog acceptance and quota checks remain distinct from
quality evaluation. This policy has offline coverage; live comparison is P16.

P14/P16 follow-up (2026-11-19): workflow status shows current chat elapsed time,
step progress and activity counts, with full criteria and choices in /workflow.
EVALUATION.md defines the 12 planned paired cases. Actual telemetry and paired
live results are still pending.

P12 scoped deletion evidence update (2026-11-19): user Terminal output confirms
deletion of the two previewed roots in the original synthetic recheck scratch.
Local inspection found no remaining session and the scratch sentinel was intact.
Retained recheck STOP, missing-binding discovery and broader crash/network
recovery remain open. See VERIFICATION.md.

P12 missing-binding diagnostics (2026-11-21): scoped live recovery of a known,
already interrupted turn is recorded in VERIFICATION.md. Recovery now reports
the last persisted dispatch phase when a native binding is incomplete.
Offline coverage checks that all three incomplete phases leave metadata intact
and start no native process. P12 remains IN_PROGRESS. Discovery requires evidence
that uniquely ties a native thread or turn to the saved operation after a crash.
A project match or recent timestamp alone cannot establish ownership.
Active retained STOP still needs a live observation of an active binding.

P12 schema inspection (2026-11-21): Codex CLI 0.171.0 exposes a candidate
correlation field for new `turn_pending` rechecks with a known thread ID.
Next eligible P12 work is an opt-in synthetic persistence probe for that
field across reconnect before using it in recovery. `reserved` discovery
still lacks a verified native correlation mechanism. See VERIFICATION.md.

P12 turn correlation probe prepared (2026-11-21): the opt-in
`--probe-turn-correlation MODEL` verifier exercises one synthetic turn using
a checkpoint without a native turn ID, then looks up the client ID across a
fresh connection. All 24 verifier tests and 521 offline tests passed, covering
matching, missing and ambiguous history and the live opt-in. The next P12
gate is the user-run probe in VERIFICATION.md.

P12 correlated terminal recovery (2026-11-21): the user-run correlation
probe at `59bc1f0` passed on Codex CLI 0.171.0. New rechecks durably record
the client message ID before turn/start. Explicit recovery can now reconcile
a uniquely matched terminal turn in a known native thread. This integration
is MOCK_VERIFIED. The opt-in integration probe now simulates a missing turn ID
on an isolated copy after a completed synthetic recheck. The next eligible
P12 gate is the user-run probe documented in VERIFICATION.md. The case
without a saved thread ID remains open.

P12 scoped live integration evidence (2026-11-21): the user-run probe at
`b9349f0` passed all four missing-turn-ID recovery checks on Codex CLI
0.171.0, with zero recovery model turns. The fake-server suite separately
covers loss of the turn/start reply before local binding. The next eligible
P12 gate is active retained STOP on a confirmed active binding. A session
without a saved thread ID still lacks a verified correlation mechanism.

P12 active retained STOP probe prepared (2026-11-21): the recovery connection
is initialized before recheck dispatch and still checks fresh identity
before interruption. The probe requires proof of an acknowledged STOP RPC
and a terminal interrupted observation. The 13 focused probe tests and all
527 offline tests passed, including the race where the turn settles before
STOP is sent. The next eligible gate is the user-run STOP probe documented
in VERIFICATION.md.

P12 prewarmed STOP live result (2026-11-21): at `f864913` the independent
observer again reported interrupted before STOP. The live gate remains
unverified. The revised opt-in probe samples the owning connection around
the outside observation to diagnose cross-process disagreement separately
from a turn that settles early. The next eligible live check is the
diagnostic STOP run in VERIFICATION.md.

P12 STOP activation timing (2026-11-21): the user-run diagnostic showed the
owner transition from idle to active across the outside observation. The probe
now waits for owner activation before the outside read. Live retained STOP
is still unverified. Next evidence is an outside observation bracketed by
owner activation, or an acknowledged STOP followed by interrupted status.

P12 cross-server STOP result (2026-11-21): at `3fecef1` the owner was active
on both sides of an interrupted observation from the separate App Server.
Retained STOP remains unverified on the current transport. The next eligible
P12 work is a metadata-only shared-server connection spike. The initial
private Unix-socket smoke produced a listener but neither proxy initialized.
See VERIFICATION.md. The separate missing-thread-ID case remains open.

P12 shared-server connection spike (2026-11-21): the previous proxy smoke
sent newline JSON to a WebSocket listener. The diagnostic bridge now uses
WebSocket frames over the private Unix socket. Codex CLI 0.171.0 initialized
two clients and kept the first usable after the second disconnected, with
zero inference. The opt-in shared-server STOP probe is ready for scoped live
verification. Production transport and the separate-server STOP gate are
unchanged. See VERIFICATION.md.

P12 shared-server STOP evidence (2026-11-21): the user-run probe at
`b92db7b` passed all eight checks on Codex CLI 0.171.0. The live scope is
two connections to one private server while the recheck owner is connected.
P12 remains IN_PROGRESS. The next eligible work is scoping shared-server
ownership and lifecycle, including approval routing and owner disconnect,
before considering a production transport change. Separate-server STOP and
missing-thread discovery remain unverified. See VERIFICATION.md.

P12 shared-server owner disconnect probe prepared (2026-11-21): the verifier
drops the active synthetic recheck owner, checks the unknown checkpoint,
and observes the same binding through the surviving connection. Offline
tests cover a surviving active turn and a terminal turn. Next eligible live
evidence is the opt-in owner-disconnect run in VERIFICATION.md. Approval
ownership remains a separate shared-server check.

P12 shared-server owner disconnect evidence (2026-11-21): the user-run probe
at `ee5bc76` passed all nine checks on Codex CLI 0.171.0. The recheck turn
remained active after owner disconnect and a surviving client interrupted
it without replay. Next eligible P12 work is a synthetic shared-server
approval routing and owner-loss probe that grants no approval. This evidence
does not widen runtime transport or permission policy. See VERIFICATION.md.

P12 shared-server pending file approval probe prepared (2026-11-22):
the diagnostic observes one owner-bound request alongside a passive
metadata client, closes the owner without replying, and checks for terminal
state and absence of the marker. The next eligible gate is the opt-in
one-turn run in VERIFICATION.md; active subscribers and other approval
types remain outside this probe.

P12 shared approval evidence (2026-11-22): the user-run probe at da10207
established owner receipt and passive observation for one file approval.
The turn remained active after owner disconnect and the marker was absent.
The new explicit `--stop-orphaned-approval` probe checks whether the
surviving client can settle that active binding without an approval reply.
Next eligible gate is the user-run opt-in check in VERIFICATION.md.

P12 shared approval STOP evidence (2026-11-22): at `00c742f` all four checks
passed on Codex CLI 0.171.0. A passive observer interrupted an active turn
after the file-approval owner disconnected without replying. Next eligible
work is to design a private shared-server lifecycle for the standalone
runtime, including server lifetime, endpoint identity and approval boundaries.
Approval routing with additional subscribed clients, server loss and
missing-thread discovery remain open. See VERIFICATION.md.

P12 private recheck server design (2026-11-22): documented the first runtime
scope in NATIVE_RECHECK.md. An attached workflow owns the private server and
writer lock. Recheck execution and passive recovery use that server while the
parent is open. The next eligible implementation is the offline Unix WebSocket
and endpoint lifecycle spike for the standalone runtime. Runtime integration,
process-loss recovery and missing-thread discovery remain open.

P12 private transport spike (2026-11-22): the isolated standard-library
Unix WebSocket and process lifecycle prototype passed socket tests outside
the restricted bind environment. A metadata-only Codex CLI 0.171.0 smoke
initialized two clients and kept the first usable after the second closed.
Next eligible implementation is integrating the transport with the existing
JSON-RPC reader and selector without changing approval or ledger ownership.
See VERIFICATION.md.

P12 shared JSON-RPC integration (2026-11-23): the optional WebSocket wire
now feeds the existing runtime parser and selector. Offline checks cover
partial frames, notification/RPC ordering and rejection of observer
approval requests. The two-client metadata smoke passed on Codex CLI 0.171.0.
Next eligible work is folding the transport into the single-file runtime
and wiring experimental rechecks and recovery to the owning workflow.
See VERIFICATION.md.

P12 experimental runtime wiring (2026-11-23): the private transport lives
in the single-file runtime. The optional `--experimental-shared-rechecks`
path gives an attached experimental workflow lifecycle ownership of one
private recheck server. It keeps the parent available after recheck-client
loss and offers in-session inspection and single-use STOP confirmation.
Reconciliation is written through the attached controller so the ledger
on disk and in memory remains aligned. Next eligible work is an opt-in
runtime integration verifier for this path, followed by live verification.

P12 runtime-owned STOP probe prepared (2026-11-23): the opt-in verifier now
drives shared recheck and recovery through the attached runtime's private
server and ChatShell handlers. The offline fixture checks exact STOP,
single-use confirmation and coherent historical reconciliation. Next
eligible evidence is the user-run opt-in probe in VERIFICATION.md.

P12 runtime-owned STOP evidence (2026-11-23): the user-run probe at
`132d80c` passed all ten checks on Codex CLI 0.171.0. Verified scope is
the attached runtime and ChatShell handlers after recheck client loss,
while the workflow and private server stay open. Next eligible work is
interactive Terminal coverage of the experimental CLI path. Loss of the
runtime/server and missing-thread-ID discovery remain open.
