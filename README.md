# GharBhada

A rent management application for a landlord in Nepal. It tracks properties, units, tenants, agreements, monthly rent and utility charges, payments, receipts, dues and reports. It runs as a Windows desktop app and as an Android phone app, with Nepali and English text and BS/AD dates.

## Folder map

```
rent-app/
├── docs/            project documents and phase files
├── packages/        rentcore shared library (standard library only)
├── backend/         FastAPI backend, services, database, migrations, tests
├── apps/
│   ├── desktop/     Flet desktop application
│   └── mobile/      Flet mobile application
├── scripts/         helper scripts (backup, restore, check_env.py)
└── requirements.txt Python packages (pinned)
```

## Documents

Requirements and design live in `docs/`. Start with `docs/IMPLEMENTATION_PLAYBOOK.md`.

## Development

To start developing see `docs/DEVELOPMENT_SETUP.md`.

To check this machine, run `python scripts/check_env.py` from the repository root.

Run the tests: `python -m pytest -q` from the repository root.

Build the Android APK and run its smoke tests: `python scripts/build_mobile.py`.

Current phase: 7 (Android app foundation, in progress; waits for on-phone results); see `docs/PHASE_PROGRESS.md`.
