# Development Setup

How to prepare a Windows PC to work on RentApp. Do the steps in order. Run the environment check at the end.

## 1. What to install

| Tool | Version | Notes |
|---|---|---|
| Python | 3.13.x | On the first installer screen, tick "Add python.exe to PATH". |
| VS Code + Python extension | latest stable | Extension publisher: Microsoft. |
| Git for Windows | latest stable | Default options. Set your name and email once. |
| MySQL Server | 8.4 LTS | "Use Strong Password Encryption". Run as a Windows service. |

Set your Git name and email once in PowerShell:

```powershell
git config --global user.name "<Your Name>"
git config --global user.email "<you@example.com>"
```

## 2. Create and activate the virtual environment (Windows PowerShell)

Open PowerShell in the repository folder:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python --version
pip --version
```

A good result shows `(.venv)` at the start of the prompt and prints Python 3.13.x.

If activation fails with "running scripts is disabled on this system", run this once:

```powershell
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
```

Close the terminal, open a new one, and activate again. This setting allows locally written scripts to run.

## 3. Open the folder in VS Code

1. VS Code → File → Open Folder → the repository folder.
2. Ctrl+Shift+P → "Python: Select Interpreter" → choose `.venv\Scripts\python.exe`.
3. Open the terminal (Ctrl+`). It opens in the repository folder. If the prompt does not start with `(.venv)`, run `.\.venv\Scripts\Activate.ps1`.

## 4. Run the environment check

From the repository root with `.venv` active:

```powershell
python scripts/check_env.py
$LASTEXITCODE
```

Success: each line is OK, the last line says `Result: ALL GOOD`, and the exit code is `0`. Exit code `1` means something is missing; read the lines above the result.

## 5. Tool versions found on this machine

Recorded on 28 December 2026:

| Tool | Found |
|---|---|
| VS Code | 1.151.1 (user install) with Python extension ms-python.python 2026.14.0 |
| Python (system) | 3.14.7 |
| Python (project, `py -3.13`) | 3.13.17 |
| Git | git version 2.56.0.windows.2 |
| MySQL client | mysql 8.4.9 on PATH (user PATH updated; open a new terminal to see it) |
| MySQL service | MySQL84 running, start type Automatic |
| `.venv` | created with Python 3.13.17 |

Update this table after installing the missing tools and running the check again.

## 5a. Shared package and tests

Install the pinned packages and the shared `rentcore` package in editable mode (edits to `packages/rentcore` take effect at once):

```powershell
pip install -r requirements.txt
```

Run all tests from the repository root with `.venv` active:

```powershell
python -m pytest -q
```

Installed versions: pytest 9.2.0; rentcore 0.1.0 (editable install from `./packages/rentcore`).

## 6. Environments and secrets

The project uses three environments:

| Name | Database | Use |
|---|---|---|
| Development (dev) | `rentdb_dev` | Build and learn. Fake data only. |
| Testing (test) | `rentdb_test` | Automated tests only. |
| Production (prod) | `rentdb` | Real tenants and real money. Never used for experiments. |

Database names and other settings live in `.env`. Secrets live only in `.env`, which is git-ignored and must never be committed. Never put a password in a documented file inside the project.
