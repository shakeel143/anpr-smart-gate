
# 🚧 ANPR Smart Gate (Test Prototype)

A single-file, browser-based prototype of a university gate system. It reads vehicle number plates from a live camera, checks them against an authorized list, and uses a hybrid auto/guard decision flow. The barrier is simulated with an on-screen message for now.

**Live demo:** https://shakeel143.github.io/anpr-smart-gate/

## Features

- Live camera plate scanning (rear camera on phones), with multi-frame voting
- OCR in the browser using Tesseract.js (no server needed)
- Authorized vehicle list (plate, owner, designation) with CSV import/export
- Hybrid decision flow:
  - **Exact match** → gate opens automatically
  - **Close match** (1 character off, or O/0, B/8 style confusions) → guard confirms
  - **Unknown** → guard rejects, or asks and verifies (one-time, 24-hour temporary, or permanent)
  - **Blocked** plates never auto-open
- Event log and manual plate entry for testing
- Everything is stored locally in the browser (localStorage)

## How to use

1. Open the live demo link on your phone (HTTPS is required for the camera).
2. Tap **Start camera** and allow permission.
3. Fit the number plate inside the dashed box.
4. Watch the decision banner. Try the dummy plates, e.g. `ABC-123` (allowed), `LEA-999` (blocked).

No camera? Use **Take photo** or the **Manual test** box.

## Limitations

- Uses generic OCR with no plate detector, so the plate must sit inside the box.
- Accuracy on Pakistani plates (fonts, hand-painted plates, night, glare) is limited.
- This is a flow and UX test, not a production system.

## Development status and future work

The live demo uses the browser prototype on this branch. [Alpha 3](https://github.com/shakeel143/anpr-smart-gate/tree/feature/v2-alpha3) adds a local FastAPI and SQLite dashboard, admin and guard accounts, visitor passes and an activity log. The [Alpha 3 checkpoint](https://github.com/shakeel143/anpr-smart-gate/commit/3fc6cf641557b16a2e7bb4a2f73b70de18c78a7b) passed 8 Python and 15 Node.js tests. Field accuracy remains unmeasured.

| Planned stage | Work |
|---|---|
| Alpha 4 | Compare Tesseract with [PK-ALPR](https://github.com/Muzz698/pk-alpr) on identical cropped Pakistani plates after reviewing licenses. Record exact matches, errors and CPU latency. |
| Alpha 5 | Locate plates in full images, correct perspective and request another capture when frames are blurry or ambiguous. |
| Alpha 6 | Compare OCR engines across frames. Route conflicting reads to a guard and measure false approvals and rejections. |
| Alpha 7 | Generate synthetic Sindh and two-row plates on Windows with licensed fonts. |
| Alpha 8 | Compare real-only training with mixed synthetic and real data. Hold out vehicles, recording sessions and camera locations for testing. |
| Beta | Validate permissions, recovery, privacy, audit reporting and performance in different lighting conditions. |

[Detailed evaluation and verification checklist](https://github.com/shakeel143/anpr-smart-gate/blob/feature/v2-alpha3/TODO.md#resume-after-parking)

The barrier stays simulated. Any future hardware integration requires independent safety sensors and a separate safety review.

## Tech

HTML, CSS, JavaScript, [Tesseract.js](https://github.com/naptha/tesseract.js)
