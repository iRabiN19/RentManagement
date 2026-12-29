# APK Update Log

One row for each APK built for the phones. Update the "Phones received" column when a build is installed.

- Build: `.venv/Scripts/python.exe scripts/build_mobile.py` from the repository root.
- APK path: `apps/mobile/build/apk/rent-mobile.apk`.
- Android updates in place only when the app ID, signing key and a newer or same version number match. See the update plan in the Phase 7 handover notes.
- Record each installed build in `docs/PHONE_VERIFICATION.md`.

| Date | Phase | Version | SHA-1 | Size (bytes) | Phones received | Notes |
|---|---|---|---|---|---|---|
| 2026-12-29 | 7 | 0.1.0 | `3b144e67ee9212dd4b55e02e8de2f92de097b183` | 145,971,175 | None yet (awaiting owner) | Latest build: device model in App info, bundled Noto Sans Devanagari font, single version source, reduced local DB (`meta`, `pending_operations`) |
| 2026-12-29 | 7 | 0.1.0 | `12744438dd6914627b0748c22e38f45cbfa3185c` | 145,971,139 | None | Superseded. Same changes as the latest build |
| 2026-12-29 | 7 | 0.1.0 | `3c02275e8f97ac570f4868051b6a0f9b246a268d` | 145,970,703 | None | Superseded. First build with the bundled Nepali font |
| 2026-12-29 | 7 | 0.1.0 | `2498d56fe0a58207392171499f5ed4da3735f719` | 145,618,759 | None | Superseded. First one-command build with `scripts/build_mobile.py` |
| 2026-12-29 | 7 | 0.1.0 | `29e9129362ad91f4580f488cfce2330b01419a98` | 145,618,923 | None | Superseded. Rebuild after `local_db.py` table reduction |
| 2026-12-29 | 7 | 0.1.0 | `9e5cd7b283ac257f13655a00fbbc3803e81cdc1b` | 145,617,539 | None | Superseded. First rebuild after `local_db.py` table reduction |
| 2026-12-29 | 7 | 0.1.0 | `c500213b92269875af897a504508f8942ce38254` | 145,618,111 | None | Superseded. Token-storage fallback and localized diagnostics screen |

## Phones

| Phone label | Model | Android version | API level |
|---|---|---|---|
| Phone 1 | | | |
| Phone 2 | | | |
| Phone 3 (optional) | | | |
