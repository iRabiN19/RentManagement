# Troubleshooting

Exact errors met while setting up or running the project, with their fixes.

| Error message (exact text) | Cause | Fix | Phase |
|---|---|---|---|
| `python : The term 'python' is not recognized as the name of a cmdlet, function, script file, or operable program.` | Python is not on PATH, or the terminal was opened before installing Python. | Open a new terminal. If it still fails, repair the Python install and tick "Add python.exe to PATH". Use `py` in the meantime. | 0 |
| `.\\.venv\\Scripts\\Activate.ps1 cannot be loaded because running scripts is disabled on this system.` | PowerShell execution policy blocks activation scripts. | Run `Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned`, open a new terminal, activate again. | 0 |
| `mysql : The term 'mysql' is not recognized as the name of a cmdlet, function, script file, or operable program.` | MySQL `bin` folder is not on PATH. | Add `C:\Program Files\MySQL\MySQL Server 8.4\bin` to PATH, or call the full path to `mysql.exe`, or use MySQL Workbench. | 0 |
| `Cannot connect to MySQL service` | The MySQL Windows service is not running. | Open PowerShell as Administrator and run `Start-Service MySQL84` (use the name shown by `Get-Service *mysql*`). | 0 |
| `Failed: DID NOT RAISE RuleViolation` in `test_month_status_negative_balance_raises` | The test used `month_status(10550, 0, 10001, False)`. `10550 - 10001 = 549`, so the balance is positive and no error is raised. | Use a paid value larger than the bill, for example `month_status(10550, 0, 10551, False)`, so the balance is negative. | 3 |
