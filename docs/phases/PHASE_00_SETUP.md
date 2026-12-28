# Phase 0 — Setup and Tools

Requirements enabled: all (no requirement is delivered here). Gate checklist QA-02 starts here.
Estimated time: 2–4 hours including downloads. You are not writing app code in this phase.

---

## A. Phase overview

**What is built:** a working development machine and an empty but ready project folder.
- Python 3.13 installed and working.
- VS Code installed, with the Python extension.
- Git installed and a local repository started in the project folder.
- MySQL Server 8.4 installed, running as a Windows service, root password set.
- Project folder `rent-app` with a virtual environment `.venv`, a `.gitignore`, a first `README.md`, `DEVELOPMENT_SETUP.md`, `TROUBLESHOOTING.md`, `CHANGELOG.md`, the document files copied from this chat into `docs/`, and `scripts/check_env.py`.
- First Git commit made.

**Why this phase is necessary:** every later phase assumes these tools exist and can be run the same way every time. Half-installed tools cause the most confusing errors for beginners. A check script turns "I think it is installed" into "it printed ALL GOOD".

**After this phase you can:** open a terminal in the project folder, run a Python file, run the environment check, and see your work in Git history.

---

## B. Learning objectives

You will meet these ideas. Each has an example you can run.

### 1. Python interpreter, script, and terminal

- **Meaning:** Python is a program that reads a text file and does what it says. The terminal (PowerShell) is where you type the command that starts it: `python hello.py`.
- **Where used:** every phase. All project commands are typed in a terminal in a known folder.
- **Compare with JavaScript/Node:** `node app.js` is the same idea. Python's command is `python` (or `py` on Windows).
- **Complete example** (`hello.py`):

```python
name = "RentApp"
print(f"Hello from {name}!")
print("Python is running this file.")
```

Run it (see section G). Expected output: two lines.

### 2. Virtual environment (`.venv`)

- **Meaning:** a private box of Python packages for one project. `python -m venv .venv` makes the box; activating it makes `python` and `pip` use that box only.
- **Where used:** from Phase 0 onward. Each project phase installs packages into `.venv`, never into the whole computer.
- **Compare with npm:** like `node_modules`, except the box is created once and activation is a command you run in each terminal. `requirements.txt` (written in later phases) is like `package.json`'s dependency list; `pip install -r requirements.txt` is like `npm install`.
- **Complete example** (type in PowerShell, inside the project folder):

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python --version
```

Success looks like a prompt that starts with `(.venv)` and `Python 3.13.x`.

### 3. Reading a check script in Python

- **Meaning:** a script can ask the operating system questions. `sys.version` tells the Python version. `shutil.which("git")` looks for a program on PATH. `subprocess.run([...])` runs another program and captures its text output. `sys.exit(1)` ends the script with "failed".
- **Where used:** `scripts/check_env.py` (this phase) and later in the backup script.
- **Compare with JavaScript/Node:** `child_process.execFileSync("git", ["--version"])` is the close match. `process.exit(1)` matches `sys.exit(1)`.
- **Complete example** (`probe.py`):

```python
import shutil
import sys

print("Python:", sys.version.split()[0])
git_path = shutil.which("git")
print("git found at:", git_path if git_path else "NOT FOUND")
sys.exit(0 if git_path else 1)
```

### 4. Git basics: init, status, add, commit, log

- **Meaning:** Git saves snapshots of your folder. `git init` starts a repository. `git status` shows what changed. `git add <file>` chooses what goes in the snapshot. `git commit -m "message"` saves it. `git log --oneline` lists snapshots.
- **Where used:** the end of every phase has one local commit. Phase 3 goes deeper (branches, ignoring secrets, reading history).
- **Compare with JavaScript/Node:** identical tool and commands; nothing Python-specific.
- **Example** (PowerShell, in the project folder):

```powershell
git status
git add .
git commit -m "Phase 0: project skeleton and environment check"
git log --oneline
```

### 5. `.gitignore` — what must never be committed

- **Meaning:** a list of files Git must ignore. Secrets (`.env`), the virtual environment (`.venv/`), caches, logs and build output stay out of history.
- **Where used:** from this phase; checked again in Phase 16 with `git grep`.
- **Rule:** if a secret was ever committed, removing the file is not enough; the secret must be changed. So secrets never enter the repository at all.

### 6. What "PATH" means

- **Meaning:** the list of folders Windows searches when you type a program name. "Python is not recognised" usually means its folder is not on PATH.
- **Fix habit:** when a tool is "not found", the first check is `where.exe <tool>` in PowerShell, then repairing the install (for Python: re-run the installer and tick "Add python.exe to PATH").

---

## C. Prerequisites

- A Windows 10 or 11 PC (64-bit) that you can install software on. Administrator rights needed for installers (VS Code, Git, MySQL, Python).
- About 3 GB free disk space.
- An internet connection for downloads.
- A MySQL root password you will remember (write it in a password manager or on paper kept safely; **never** in a file inside the project).
- Your Android phone(s) are **not** needed until Phase 7. You only need one of them to hand by then.

---

## D. Environment preparation (you do these steps)

Do the steps in order. After each step, the check is written beside it.

### Step 1 — Python 3.13 `[PowerShell]`

1. Download "Python 3.13.x" (Windows installer 64-bit) from python.org.
2. Run the installer. **Tick "Add python.exe to PATH"** on the first screen. Choose "Install Now".
3. Open a **new** PowerShell window (old windows do not see the new PATH). Check:

```powershell
py --version
python --version
```

Expected: both print `Python 3.13.x`. If `python --version` opens the Microsoft Store, close it and use `py` for now, or repair Python from "Apps & features" → Modify → tick the PATH option.

### Step 2 — VS Code `[PowerShell]` / `[VS Code]`

1. Download and install VS Code from code.visualstudio.com (tick "Add to PATH" and "Open with Code" during setup).
2. Open VS Code → Extensions (Ctrl+Shift+X) → search **Python** (publisher: Microsoft) → Install.
3. Optional but useful: extension **SQLTools** and its MySQL driver, for looking at the database tables later.

Check: in VS Code, Ctrl+Shift+P → type "Python: Select Interpreter" — the command exists.

### Step 3 — Git `[PowerShell]`

1. Install Git for Windows from git-scm.com. Accept the default options (line endings: "Checkout Windows-style, commit Unix-style" is fine).
2. Open a new PowerShell window and check:

```powershell
git --version
```

Expected: `git version 2.x`. Also set your name and email once (used on commits):

```powershell
git config --global user.name "<Your Name>"
git config --global user.email "<you@example.com>"
```

### Step 4 — MySQL Server 8.4 LTS `[PowerShell]`

1. Download the **MySQL Installer for Windows** (Community) from dev.mysql.com. Choose "Server only" (or "Custom" with Server and MySQL Workbench). Version: 8.4 LTS.
2. In the setup choose **"Use Strong Password Encryption"** (default) and set a root password you will remember. Keep "Configure MySQL Server as a Windows Service" ticked, start at system startup.
3. Check the service and the client. Windows service names look like `MySQL84`:

```powershell
Get-Service *mysql*
mysql --version
```

Expected: the service shows `Running`; the client prints `mysql  Ver 8.4.x for Win64`. If `mysql` is not found, the client is in `C:\Program Files\MySQL\MySQL Server 8.4\bin`; add that folder to PATH or use MySQL Workbench instead (either is fine for `[MySQL]` commands).
4. Quick login test: `[MySQL]`

```
mysql -u root -p
```

Type the root password. You should see `mysql>`. Type `SELECT VERSION();` then `EXIT;`. Expected: the 8.4 version line.

If the service is not running: `[PowerShell]` (as Administrator) `Start-Service MySQL84`, then re-check.

### Step 5 — Project folder and virtual environment `[PowerShell]`

```powershell
mkdir C:\Users\<you>\Projects\rent-app
cd C:\Users\<you>\Projects\rent-app
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python --version
pip --version
```

Success: prompt shows `(.venv)` and both versions print.

**If activation is blocked** ("running scripts is disabled on this system"), run once:

```powershell
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
```

Close and reopen PowerShell, activate again. (This allows locally written scripts to run; it is the normal setting for developers.)

### Step 6 — Open the folder in VS Code `[VS Code]`

1. VS Code → File → Open Folder → `C:\Users\<you>\Projects\rent-app`.
2. Ctrl+Shift+P → "Python: Select Interpreter" → choose the one inside `.venv` (`...\rent-app\.venv\Scripts\python.exe`).
3. Open a new terminal inside VS Code: Ctrl+` (backtick). It should already be in the project folder with `(.venv)` active. If not, run `.\.venv\Scripts\Activate.ps1`.

### Step 7 — Copy the documents into `docs/` `[VS Code]`

Create a folder `docs` inside the project folder. Copy these files from this chat into `docs/` (they are delivered with this playbook):

`REQUIREMENTS.md`, `ARCHITECTURE.md`, `DECISIONS.md`, `GLOSSARY.md`, `PHASE_PROGRESS.md`, `HANDOVER_PROTOCOL.md`, `IMPLEMENTATION_PLAYBOOK.md`, `PHONE_MOCKUPS.md`, `EXAMPLE_PHASE_PROMPT.md`, and the folder `phases/` (this file and the others as they arrive).

Do not copy `EXAMPLE_PHASE_PROMPT.md` into the repo if you prefer a smaller docs folder; it is reference only. The rest are project documents and must be committed.

---

## E. Implementation prompt — copy to Agent 2

```text
You are Agent 2 (implementation agent) for the Rent Management Application. You write and change files only. Agent 1 (planner) owns architecture, requirements and phase gates. Do the work in this prompt only.

## 1. Goal of this phase (Phase 0 — Setup and tools)
Create the project documentation skeleton and the environment check script in the existing local repository. The owner has already installed Python 3.13, VS Code, Git and MySQL 8.4, created the virtual environment .venv, and copied the project documents into docs/. You do not install system software and you do not write application code.

Requirements covered: none directly (enables all). QA-02 checklist starts here.

## 2. Read these first (do not edit them)
- docs/REQUIREMENTS.md section 1 (scope summary)
- docs/ARCHITECTURE.md section 3 (repository layout) and section 5 (conventions)
- docs/IMPLEMENTATION_PLAYBOOK.md sections 4, 6, 9 (documentation set, versions, recovery habits)

Assumed state: the repository folder exists and contains docs/ (documents listed above). Python 3.13 is on PATH, the virtual environment .venv exists, Git is installed and configured. MySQL 8.4 is installed and the Windows service is running.

If anything in the assumed state is missing, stop and report exactly what is missing. Do not install system software yourself.

## 3. Allowed dependencies (exact list, no others)
None to add. Use only the Python standard library for scripts/check_env.py.

## 4. Files to create or modify
Create at the repository root:
- .gitignore
- README.md
- docs/DEVELOPMENT_SETUP.md
- docs/TROUBLESHOOTING.md
- docs/CHANGELOG.md
- scripts/check_env.py
- requirements.txt (empty except a comment for now; no packages yet)

Modify: none of the documents in docs/ except the three above (DEVELOPMENT_SETUP.md, TROUBLESHOOTING.md, CHANGELOG.md). Do not edit REQUIREMENTS.md, ARCHITECTURE.md, DECISIONS.md, GLOSSARY.md, PHASE_PROGRESS.md, HANDOVER_PROTOCOL.md, IMPLEMENTATION_PLAYBOOK.md, PHONE_MOCKUPS.md or any file in docs/phases/.

## 5. Behaviour and content

**.gitignore** must ignore at least: .venv/, __pycache__/, *.pyc, .env, *.log, .pytest_cache/, .ruff_cache/, build/, dist/, *.egg-info/, .vscode/settings.json (personal settings), and the default backup folder if it were ever placed inside the repo. Add a short comment above each group.

**README.md** (about 30 lines): project name, one-paragraph description, the folder map from ARCHITECTURE.md §3 (short), "Requirements and design live in docs/", "To start developing see docs/DEVELOPMENT_SETUP.md", and a phase status line "Current phase: 0 (setup); see docs/PHASE_PROGRESS.md".

**docs/DEVELOPMENT_SETUP.md**: what to install (Python 3.13 with PATH option, VS Code + Python extension, Git, MySQL 8.4 LTS with service), how to create and activate .venv on Windows PowerShell, the execution policy note, how to open the folder in VS Code and select the .venv interpreter, how to run scripts/check_env.py, the tool versions found on this machine (fill in from the check output), the three environment names (dev/test/prod) and where each database name lives (.env, never committed), and the rule "secrets live only in .env, which is git-ignored".

**docs/TROUBLESHOOTING.md**: start a table with columns: Error message (exact text) | Cause | Fix | Phase. Add the common Windows setup errors you can see from this phase: "python is not recognized", "running scripts is disabled on this system" (activation), "mysql is not recognized", "Cannot connect to MySQL service". Keep each row short and exact.

**docs/CHANGELOG.md**: newest first. First entry: "Phase 0 — project skeleton, environment check script, documentation set".

**scripts/check_env.py**: a small script that prints an environment report and exits 0 if all good, 1 otherwise. It must check: Python version >= 3.13 (report exact version), git found and its version line, mysql client found and its version line, whether the current folder contains .venv, and whether the current folder contains docs/REQUIREMENTS.md. It must work when run from the repository root on Windows PowerShell: `python scripts/check_env.py`. It must not need any package. It must not print any environment variables or secrets. Include a module docstring and type hints on functions.

## 6. Out of scope — do not build
Application code, database work, Flask/FastAPI, Flet, tests, CI, linters unless a formatter already exists in the repo, any package installation, any Git remote, any change to project documents owned by Agent 1.

## 7. Tests performed by you before reporting
- Run `python scripts/check_env.py` inside the activated .venv from the repository root. Record the full output.
- Run it once more with MySQL stopped (if stopping the service is not permitted, skip this and say so) and confirm the script reports the problem and exits with code 1. Check the exit code with `$LASTEXITCODE` in PowerShell. Restart the service if you stopped it.
- Run it from a different folder (for example `cd docs` then `python ..\scripts\check_env.py`) and record what it reports about .venv and docs (it should report them missing; that is correct behaviour, not a bug).
- `git status` and `git log --oneline -3`.

No automated tests in this phase. QA-01 starts in Phase 3.

## 8. Acceptance criteria (Agent 1 will check each)
- .gitignore covers every pattern listed in §5; `git status --ignored` shows .venv ignored.
- README.md, DEVELOPMENT_SETUP.md, TROUBLESHOOTING.md, CHANGELOG.md exist with the content described.
- scripts/check_env.py runs on Windows PowerShell from the repository root, prints a clear OK/TOO OLD/NOT FOUND line for each item, and returns exit code 0 when all good and 1 otherwise.
- The script is pure standard library; requirements.txt lists no packages.
- No file owned by Agent 1 was modified. No application code exists yet.
- The owner's local commit is created: message "Phase 0: project skeleton and environment check". `git status` is clean after the commit.
- The three environment names and the secrets rule are written in DEVELOPMENT_SETUP.md.

## 9. Commands you may run
From the repository root with .venv active: `python scripts/check_env.py`, `git status`, `git add ...`, `git commit -m "..."`, `git log`. Do not stop or start system services unless the owner has approved it in the message. Do not run `git push` or rewrite history. Do not connect to MySQL with any password; do not create databases.

## 10. Report back
Return the filled-in handover template from docs/HANDOVER_PROTOCOL.md section A (all 10 numbered sections, no section left out, "none" where it applies). Paste exact command outputs. The owner will add the handover to docs/ via the next review round, so do not edit docs/PHASE_PROGRESS.md.

If any instruction conflicts with ARCHITECTURE.md or REQUIREMENTS.md, stop and report the conflict instead of guessing.
```

---

## F. Code walkthrough

### `scripts/check_env.py`

The script Agent 2 writes follows this pattern (reference version, so you know what you are reading):

```python
"""Check that this machine has the tools the project needs.

Run from the repository root:  python scripts/check_env.py
Exit code 0 = all good, 1 = something is missing.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

MIN_PYTHON = (3, 13)
TOOLS = ["git", "mysql"]


def first_line_containing(text: str) -> str:
    """Return the first non-empty line, or 'ok' when there is none."""
    for line in text.splitlines():
        if line.strip():
            return line.strip()
    return "ok"


def tool_version(name: str) -> tuple[bool, str]:
    """Find a program on PATH and return (found, description)."""
    path = shutil.which(name)
    if path is None:
        return False, "NOT FOUND on PATH"
    try:
        result = subprocess.run(
            [name, "--version"], capture_output=True, text=True, timeout=10
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return True, f"found at {path} but could not run: {exc}"
    output = result.stdout or result.stderr
    return True, f"{first_line_containing(output)}  ({path})"


def main() -> int:
    print("RentApp environment check")
    print("-------------------------")
    all_good = True

    v = sys.version_info
    py_ok = v.major == 3 and (v.major, v.minor) >= MIN_PYTHON
    print(f"Python {v.major}.{v.minor}.{v.micro}: {'OK' if py_ok else 'TOO OLD (need 3.13+)'}")
    all_good = all_good and py_ok

    for tool in TOOLS:
        found, description = tool_version(tool)
        print(f"{tool}: {description}")
        all_good = all_good and found

    root = Path.cwd()
    has_venv = (root / ".venv").is_dir()
    has_docs = (root / "docs" / "REQUIREMENTS.md").is_file()
    print(f".venv in current folder: {'OK' if has_venv else 'not found'}")
    print(f"docs/REQUIREMENTS.md in current folder: {'OK' if has_docs else 'not found'}")

    print("-------------------------")
    if all_good and has_venv and has_docs:
        print("Result: ALL GOOD")
        return 0
    print("Result: SOMETHING IS MISSING (see lines above)")
    return 1


if __name__ == "__main__":
    sys.exit(main())
```

What to notice:

| Piece | Meaning | Compare with JS/PHP |
|---|---|---|
| `from __future__ import annotations` | Lets newer type-hint style work on older Python versions too | No direct need in JS (TS compiles types away) |
| `import shutil`, `subprocess`, `sys` | Brings in standard-library modules. No `pip install` needed | Like `require("node:fs")` |
| `def main() -> int:` | A function that returns an integer: 0 good, 1 bad | `function main(): number` |
| `f"...{value}..."` | f-string: puts a value inside text | Template literal `` `...${value}...` `` |
| `subprocess.run([...], capture_output=True, text=True, timeout=10)` | Runs a program, captures its output as text | `execFileSync` |
| `except (OSError, subprocess.TimeoutExpired) as exc:` | If the program cannot run, keep going and report | `try { } catch (e) { }` |
| `Path.cwd() / "docs" / "REQUIREMENTS.md"` | Joins folder names safely; `/` builds a path | `path.join(process.cwd(), "docs", "REQUIREMENTS.md")` |
| `if __name__ == "__main__":` | Runs `main()` only when the file is executed directly, not when imported | Like a `if (require.main === module)` guard |

**Data flow:** start script → check Python version → for each tool: find on PATH, run `--version`, print one line → check `.venv` and `docs/REQUIREMENTS.md` in the current folder → print result → exit code tells PowerShell success or failure.

**Safe to change yourself:** the printed wording, the minimum Python version if we ever raise it, the `TOOLS` list (add a tool when a later phase installs one).
**Do not change without understanding:** the `timeout=10`, the `subprocess.run([name, "--version"])` (the tool name comes from a fixed list, never from user input), the exit codes (the owner's habits and later scripts rely on 0 = good).

### `.gitignore` (what each line protects)

| Pattern | Protects |
|---|---|
| `.venv/` | thousands of package files; rebuilt any time with `pip install -r requirements.txt` |
| `.env` | **secrets** (database password). Never committed, ever |
| `__pycache__/`, `*.pyc` | Python byte-code caches, machine-specific |
| `.pytest_cache/`, `.ruff_cache/` | tool caches |
| `build/`, `dist/`, `*.egg-info/` | packaged output |
| `*.log` | logs, which may contain paths and identifiers |

---

## G. Execution instructions

All commands below are typed in the VS Code terminal (Ctrl+`) or a PowerShell window, with `(.venv)` at the start of the prompt.

| Step | Folder | Command | Success looks like |
|---|---|---|---|
| Activate the box (if the prompt has no `(.venv)`) | `<repo>` | `.\.venv\Scripts\Activate.ps1` | prompt starts with `(.venv)` |
| Run environment check | `<repo>` | `python scripts/check_env.py` | lines with Python OK, git OK, mysql OK, .venv OK, docs OK, then `Result: ALL GOOD` |
| Check exit code | `<repo>` | `$LASTEXITCODE` | `0` |
| Save the first snapshot | `<repo>` | `git status`, `git add .`, `git commit -m "Phase 0: project skeleton and environment check"`, `git log --oneline` | one commit line listed; `git status` says nothing to commit |
| Stop the running check | — | it ends by itself; nothing stays running | — |
| Restart/re-run | `<repo>` | `python scripts/check_env.py` | same output |

**Common errors and fixes**

| Error you see | Cause | Fix |
|---|---|---|
| `python : The term 'python' is not recognized...` | Python not on PATH, or the terminal was opened before install | Open a new terminal; if still failing, repair Python install with "Add to PATH" ticked; use `py` meanwhile |
| `.\.venv\Scripts\Activate.ps1 cannot be loaded because running scripts is disabled` | PowerShell execution policy | `Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned`, reopen terminal |
| `python` opens Microsoft Store | Windows Store shortcut wins over PATH | Use `py -3.13` or fix Python PATH order in "Apps & features" → Python → Modify |
| Prompt has no `(.venv)` after activation attempt | You are in the wrong folder | `cd C:\Users\<you>\Projects\rent-app` then activate |
| `mysql : The term 'mysql' is not recognized` | MySQL `bin` folder not on PATH | Use full path `& "C:\Program Files\MySQL\MySQL Server 8.4\bin\mysql.exe" --version`, or add to PATH, or skip — check_env reports NOT FOUND and tells you |
| `Get-Service *mysql*` shows Stopped | Service not started | Administrator PowerShell: `Start-Service MySQL84` (use the name shown by Get-Service) |
| `Access is denied` when starting/stopping the service for the negative test | PowerShell not Administrator | Skip the negative test and note it in the handover (section 7 of the prompt allows skipping) |
| `git commit` asks for name/email | Git identity not set | Run the two `git config --global user.name/email` commands from Step 3 |

---

## H. Testing and verification checklist

**Functional**
- [ ] `py --version` and `python --version` (inside `.venv`) both print 3.13.x.
- [ ] `git --version` prints a version.
- [ ] `Get-Service *mysql*` shows the MySQL service Running; `mysql -u root -p` login succeeds and `SELECT VERSION();` shows 8.4.x.
- [ ] `python scripts/check_env.py` from `<repo>` with `.venv` active prints `Result: ALL GOOD`; `$LASTEXITCODE` is 0.
- [ ] VS Code terminal opens in `<repo>` with `(.venv)` active; interpreter selected is the one inside `.venv`.
- [ ] `git log --oneline` shows the first commit; `git status` is clean.
- [ ] `docs/` contains the documents; the repo root has `README.md`, `.gitignore`, `scripts/check_env.py`, the three docs files and `requirements.txt`.

**Negative**
- [ ] Run the check from `docs` (`cd docs; python ..\scripts\check_env.py; cd ..`): it must report `.venv` and `docs/REQUIREMENTS.md` as not found and exit 1. It is not a bug; it shows the checks work.
- [ ] (If you can stop the service as Administrator) stop MySQL, rerun the check: it reports mysql NOT FOUND or a service error and exits 1. Start the service again and rerun: ALL GOOD.
- [ ] `git status --ignored` lists `.venv/` as ignored; there is no `.env` file in the repository.
- [ ] Run `python scripts/check_env.py` when the prompt does **not** show `(.venv)` (fresh PowerShell window, not activated): Python version may still pass (system Python), which is fine; note in your report whether the script ran with system Python and why that matters (packages would be missing later).

**Regression (first gate)**
- [ ] Check again after 24 hours (or after any install): the same command still prints ALL GOOD. Setup drift is the most common "phase 1 won't run" cause.

---

## I. Completion gate

A phase is Done only when all of these are true:
- [ ] Section H checklist ticks with evidence in the handover (exact outputs).
- [ ] Agent 2's handover has all 10 sections filled; no section says "done" without evidence.
- [ ] README.md, DEVELOPMENT_SETUP.md, TROUBLESHOOTING.md, CHANGELOG.md exist and match section E §5.
- [ ] No file owned by Agent 1 was modified; no application code exists yet.
- [ ] The local commit exists (`git log --oneline` shows it).
- [ ] Agent 1's review verdict is DONE; `PHASE_PROGRESS.md` updated by Agent 1.
- [ ] You can answer the knowledge checkpoint below without looking.

**Knowledge checkpoint**

1. What is the difference between `python` and `.venv`?
2. What does the prompt showing `(.venv)` tell you?
3. Why is `.env` in `.gitignore`?
4. What does exit code 0 mean for `scripts/check_env.py`?
5. Name the three environment names and say which one you never use for experiments.

Self-check answers:
1. `python` is the program that runs code; `.venv` is a private folder of packages (and its own `python` shortcut) for this project only.
2. You are using the packages inside `.venv`; commands like `pip install` affect only this project.
3. `.env` will hold the database password and other secrets; files in Git history are hard to remove, so secrets must never be committed.
4. Every check passed (ALL GOOD).
5. Development (`rentdb_dev`), testing (`rentdb_test`), production (`rentdb`). Never experiment on production.

---

## J. Handover to the next phase

**Send to Agent 1 with the handover (so the next prompt can be accurate):**
- The exact tool versions from the check output (Python, git, mysql client) and the MySQL service name.
- The full path of the project folder.
- Whether the negative test with the stopped service was done (yes/no and why, if skipped).
- Whether `docs/phases/` is present (Phase 1 does not need it, Phase 3 does).

**Files the next phase needs preserved (do not delete or move):**
- `.venv/`, `.gitignore`, `scripts/check_env.py`, `docs/` (all documents), `README.md`, the `.git` folder.

**What Phase 1 needs from you:** an activated `.venv` terminal, the repository committed, and `docs/` copied. Nothing else.
