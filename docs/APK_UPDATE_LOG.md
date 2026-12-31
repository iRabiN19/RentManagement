# APK Update Log

One row for each APK built for the phones. Update the "Phones received" column when a build is installed.

- Build: `.venv/Scripts/python.exe scripts/build_mobile.py` from the repository root.
- APK path: `apps/mobile/build/apk/rent-mobile.apk`.
- Android updates in place only when the app ID, signing key and a newer or same version number match. See the update plan in the Phase 7 handover notes.
- Record each installed build in `docs/PHONE_VERIFICATION.md`.

| Date | Phase | Version | SHA-1 | Size (bytes) | Phones received | Notes |
|---|---|---|---|---|---|---|
| 2026-12-31 | 8 | 0.1.0 | `650901d9fc08fad8c4a02dc073edb89c2efb1158` | 145,870,963 | None yet (awaiting owner) | Latest build (file on disk): clean working tree at `d7a2ea1`, App info shows `commit=d7a2ea1`; adds phone login screen using paired_request and /auth/me, plus QR pairing through a `gharbhadha://pair` deep link scanned by the phone camera; typed 6-digit code and TOFU fingerprint fallback remain; pairing smoke passed both flows including login and revoked-device checks; signed with the release keystore (`CN=RentApp`, SHA-256 `c1e1b910…`). Updates in place |
| 2026-12-31 | 8 | 0.1.0 | `c0e54ac444a47d7b17a6b0ce4d4adfe2b7a42688` | 145,862,603 | None yet (awaiting owner) | Latest build (file on disk): clean working tree at `1d99be2`, App info shows `commit=1d99be2`; stores the PC port with the pairing and adds `paired_request` (saved token is sent only after the live certificate matches the pinned fingerprint, D-24); first-use fingerprint comparison with the desktop dialog; pairing smoke passed both flows (in-process and HTTPS 8443 listener) plus the emulator check; signed with the release keystore (`CN=RentApp`, SHA-256 `c1e1b910…`). Updates in place over the earlier Phase 8 build |
| 2026-12-31 | 8 | 0.1.0 | `0211fc0ccf6fe1125c16aa9aeebbbdf4d966821f` | 145,862,111 | None | Superseded. Shows build commit `38bd185`; first pinned-client Phase 8 build |
| 2026-12-31 | 8 | 0.1.0 | `52e76ed376bf99a19c8c0df8c363b6f2500c383e` | 145,861,287 | None | Superseded. Shows build commit `f77d6b7`; first Phase 8 pairing build |
| 2026-12-29 | 7 | 0.1.0 | `1d10d8df8e324765191378c325a7cc030969f718` | 145,852,827 | None | Superseded. Shows build commit `609700e`; glass-style panels and refreshed app icon |
| 2026-12-29 | 7 | 0.1.0 | `43307ca6f9e987e05dc05111473cdca4a533d45a` | 145,845,775 | None | Superseded. Shows build commit `3f23572` |
| 2026-12-29 | 7 | 0.1.0 | `0e9b9d863695cbfe2c04e240f841f4da54166802` | 145,844,783 | None | Superseded. Shows build commit `0f89393` |
| 2026-12-29 | 7 | 0.1.0 | `cf5c7accf20c2ab1f8596513e312ab7a5b19763f` | 145,968,423 | None | Superseded. Shows build commit `3d300f7` |
| 2026-12-29 | 7 | 0.1.0 | `b8416398ef95362357bbb83b8a2287b3a1b62b9e` | 145,968,347 | None | Superseded. Shows build commit `e810687` |
| 2026-12-29 | 7 | 0.1.0 | `14514cab1e589a9a0f0f956dbafe24d57aa2d57d` | 145,968,335 | None | Superseded. Shows build commit `1138730` |
| 2026-12-29 | 7 | 0.1.0 | `2cd0f0a69d8251ea262a9c403190d1e4fd48040e` | 145,968,327 | None | Superseded. Shows build commit `3b4c24d` |
| 2026-12-29 | 7 | 0.1.0 | `0a480774024cf13eb14744c78a4f7876cb33b751` | 145,968,307 | None | Superseded. Shows build commit `fd1cd52` |
| 2026-12-29 | 7 | 0.1.0 | `d28a7e5965108c2e93498ebf6b36aa3ede73e788` | 145,968,439 | None | Superseded. Shows build commit `8e88f08` |
| 2026-12-29 | 7 | 0.1.0 | `d574e7c38758093e8d499bfb8d5349f9cd031702` | 145,968,343 | None | Superseded. Shows build commit `641f86f` |
| 2026-12-29 | 7 | 0.1.0 | `1ed17e031e8886c4e6bb057d3a0c7afc0749e3e3` | 145,971,631 | None | Superseded. Shows build commit `adcbf45` |
| 2026-12-29 | 7 | 0.1.0 | `e862517181ac588b44d0b0750146dafb0a35e26e` | 145,971,683 | None | Superseded. Shows build commit `7eece32` |
| 2026-12-29 | 7 | 0.1.0 | `e4de71afef8fc424b71846d8cce3981a9421e168` | 145,971,443 | None | Superseded. Shows build commit `76a3476` |
| 2026-12-29 | 7 | 0.1.0 | `07aab383495bc56ac164fab39d48ec7ac5c9a444` | 145,971,487 | None | Superseded. Shows build commit `1b6f4ee-dirty` |
| 2026-12-29 | 7 | 0.1.0 | `8e211f992c2c644fcde5c09ee438895b0224da26` | 145,971,439 | None | Superseded. First build with the commit hash in App info |
| 2026-12-29 | 7 | 0.1.0 | `c4e2781e02174e52dcb5aa1ac0822ad022c17f0b` | 145,971,175 | None | Superseded. First build signed with the release keystore |
| 2026-12-29 | 7 | 0.1.0 | `3b144e67ee9212dd4b55e02e8de2f92de097b183` | 145,971,175 | None | Superseded. Signed with the debug key. Device model in App info, bundled font, single version source |
| 2026-12-29 | 7 | 0.1.0 | `12744438dd6914627b0748c22e38f45cbfa3185c` | 145,971,139 | None | Superseded. Same changes as the latest build |
| 2026-12-29 | 7 | 0.1.0 | `3c02275e8f97ac570f4868051b6a0f9b246a268d` | 145,970,703 | None | Superseded. First build with the bundled Nepali font |
| 2026-12-29 | 7 | 0.1.0 | `2498d56fe0a58207392171499f5ed4da3735f719` | 145,618,759 | None | Superseded. First one-command build with `scripts/build_mobile.py` |
| 2026-12-29 | 7 | 0.1.0 | `29e9129362ad91f4580f488cfce2330b01419a98` | 145,618,923 | None | Superseded. Rebuild after `local_db.py` table reduction |
| 2026-12-29 | 7 | 0.1.0 | `9e5cd7b283ac257f13655a00fbbc3803e81cdc1b` | 145,617,539 | None | Superseded. First rebuild after `local_db.py` table reduction |
| 2026-12-29 | 7 | 0.1.0 | `c500213b92269875af897a504508f8942ce38254` | 145,618,111 | None | Superseded. Token-storage fallback and localized diagnostics screen |

## Release keystore backups

Backups hold `rentapp-release.jks` and `release-keystore.properties` (the password file). Each file is limited to the Windows user account. Passwords are not written in this log.

| Backup date | Folder | Notes |
|---|---|---|
| 2026-12-29 | `C:\Users\PREDATOR\Documents\RentAppKeyBackup` | Local copy. Files match the originals in `C:\Users\PREDATOR\rentapp-keys`. |
| 2026-12-29 | `C:\Users\PREDATOR\OneDrive\RentAppKeyBackup` | OneDrive copy. Files match the originals. |

If the keystore is lost, every phone must uninstall the app and pair again.

## Phones

| Phone label | Model | Android version | API level |
|---|---|---|---|
| Phone 1 | | | |
| Phone 2 | | | |
| Phone 3 (optional) | | | |
