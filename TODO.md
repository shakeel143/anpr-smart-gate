# P010 · ANPR Smart Gate | Alpha 3 handoff

[Repository](https://github.com/shakeel143/anpr-smart-gate) · [Static demo](https://shakeel143.github.io/anpr-smart-gate/) · [Alpha 3 branch after push](https://github.com/shakeel143/anpr-smart-gate/tree/feature/v2-alpha3)

## Close Alpha 3 on Windows
- [ ] Run the Python and Node suites. Check git diff --cached --check and the staged file list. Keep credentials, local databases, virtual environments and camera captures private.
- [ ] Start Start-Setup.cmd, create Admin and Guard once and open http://127.0.0.1:8091. Use fictional plates only. Existing accounts skip setup.
- [ ] Admin signs in, adds a fictional vehicle, blocks it and signs out. Guard signs in, sees the block and cannot edit the registry.
- [ ] Check ABC-123 authorized, LEA-999 blocked, ABC-1234 requires review, XYZ-987 prompts for visitor details. Test pass issuance and revocation. Verify activity and totals.
- [ ] Stop with Ctrl+C. Restart the launcher. Verify both logins and registry persistence. Record failures before closing.
- [ ] Commit and push feature/v2-alpha3 only. Verify matching local and remote hashes and clean status. Record SHA and smoke results in private developer memory. Leave main and Pages unchanged.

## Resume after parking
1. Fetch origin and switch to feature/v2-alpha3. Confirm clean status and matching upstream. Re-run tests and check login. Branch with git switch -c feature/v2-alpha4.
2. Alpha 4. Benchmark Tesseract against [PK-ALPR](https://github.com/Muzz698/pk-alpr) v0.1.0 and v0.2.0 on identical cropped plates. Check code attribution, model AGPL terms and dataset permissions first. Isolate ML dependencies. Record versions, hardware and CPU latency. Keep inference observation-only, separate from access decisions.
3. Use permissioned or fictional data. Keep real test plates separate by vehicle, camera and session. Include Sindh, Punjab, Islamabad, motorcycles, night, glare and unreadable images. Record sample counts, exact matches, character errors, abstentions, false authorizations and rejections, median and p95 latency. Never publish raw personal data.
4. Alpha 5. Add full-frame detection, perspective correction and quality checks. Measure missed detections and end-to-end reads separately. Handle multiple vehicles explicitly.
5. Alpha 6. Compare multi-frame and hybrid OCR against baselines. Review disagreements, stale frames and uncertain reads. Test block priority, camera failure and invalid input. Keep the simulated barrier closed on failures.
6. Alpha 7–8. Port synthetic templates to Windows with licensed fonts. Expand Sindh and two-row designs. Compare real-only training to synthetic pretraining and mixed fine-tuning on untouched real data.
7. Beta. Test camera permissions, mobile layouts, offline OCR dependencies, role restrictions, session expiry, concurrency, backups, recovery, retention, audit logging and dependency updates including the Starlette test client warning. Define acceptance thresholds before final evaluation. Keep hardware disconnected. Any production deployment needs a separate safety and security review.
