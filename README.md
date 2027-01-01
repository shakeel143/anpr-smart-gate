# ANPR Smart Gate · v2 alpha 3
Local simulation only. Use fictional plates. Do not connect a barrier or expose the server to a network.

## Windows Git Bash · Python 3.12
```bash
python -m venv .venv
source .venv/Scripts/activate
python -m pip install -r requirements.txt
python -m pytest -q
node --test policy.test.js
./Start-Setup.cmd
```

Double-click Start-Setup.cmd for first setup and later starts. The first run needs Python with Tkinter and two different passwords of 12–256 characters. Save both privately. Existing accounts skip setup. Open http://127.0.0.1:8091 after startup. Stop with Ctrl+C. See [TODO.md](TODO.md) for verification and the next milestone. All writes require the X-Gate header with value simulation. The dashboard sets it automatically.

Both roles can check plates, confirm a single close match and issue or revoke visitor passes. Only admins can add, block or activate registry entries. Reviews expire after two minutes and are rechecked at submission. Check ABC-123, LEA-999 and XYZ-987. A new scan replaces an outstanding review. Daily totals use server local time. The latest 100 completed decisions are searchable. Reload after changes by another operator.

The SQLite file lives in ~/.anpr-smart-gate/gate.sqlite3. Keep this file private. It contains passwords hashed with Argon2, session digests and unencrypted demo records. Sessions expire after eight hours. Use only on a trusted machine with one operator at a time. This prototype has no production TLS, rate limits or tamper-resistant audit log. Camera OCR loads third-party Tesseract.js resources. Accuracy remains unmeasured.

## Earlier browser-only prototype
The remaining notes describe index.html, retained for static hosting. Its CSV tools, reset, permanent visitor option and browser records stay separate from Alpha 3. No automatic data migration.

A browser-based prototype of a university gate system. It reads vehicle number plates from a live camera, checks them against an authorized list, and uses a hybrid auto/guard decision flow. The barrier is simulated with an on-screen message for now.

**Existing public prototype:** https://shakeel143.github.io/anpr-smart-gate/

## Features

- Live camera plate scanning (rear camera on phones), with multi-frame voting
- OCR in the browser using Tesseract.js (no server needed)
- Authorized vehicle list (plate, owner, designation) with CSV import/export
- Hybrid decision flow:
  - **Exact match** → gate opens automatically
  - **Close match** (1 character off, or O/0, B/8 style confusions) → guard confirms
  - **Unknown** → guard rejects, or asks and verifies (one-time, 24-hour temporary, or permanent)
  - **Blocked** records take priority over passes. Conflicting matches stay closed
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

## Roadmap

- [ ] Plate detector (YOLO) plus fine-tuned OCR on local plates
- [ ] Python/FastAPI backend with a database and guard dashboard
- [ ] Real barrier control (relay via Arduino/ESP32/Raspberry Pi) with a loop or radar safety sensor
- [ ] Audit reports and privacy policy for stored plate images

## Tech

HTML, CSS, JavaScript, [Tesseract.js](https://github.com/naptha/tesseract.js)

## Alpha 1 · local simulation
Run `node --test policy.test.js` and `python -m http.server 8090 --bind 127.0.0.1`. Open http://127.0.0.1:8090. Use fictional records only. Manual testing works without camera access. Live OCR requires the external Tesseract resources.

Try ABC123, LEA999, LEA998, ABC124, XYZ987 and !!! in sequence. Expect authorized, blocked, review required, guard confirmation, unknown and invalid. Check that only the first opens automatically. Review required calls for an independent check and a new scan.

Camera votes require at least three matching reads, a strict majority and a matching latest read within eight seconds. These defaults need camera testing. CSV requires the header `plate,owner,designation,status` and active or blocked status. Use simple fields without quoted values or commas. Alpha storage is separate from the original browser keys.

This simulation has editable local records and no authenticated access control. Never connect it to a barrier. Next steps are a labeled OCR evaluation, a detector comparison and an authenticated backend with auditable guard decisions.

## Alpha 2 dashboard
Run the same commands as Alpha 1. Monitor shows the latest five matching decisions. Activity searches the last 100. Today uses the browser date within that history. Pending is the current unresolved guard prompt. Manual input has no OCR score. Tesseract confidence describes recognition, never authorization. Visitors lists unexpired 24-hour passes and supports revocation. Leaving Monitor stops the camera. Use one tab and fictional records. Browser storage is editable and limited to this origin.
