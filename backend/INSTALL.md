# DocuFlow AI — Backend Installation Guide

## 1. Requirements

- Windows 10/11
- Python 3.11.x
- Git
- PowerShell

## 2. Open the Backend Directory

```powershell
cd D:\project\DocuFlow-AI\backend
```

## 3. Create a Virtual Environment

```powershell
py -3.11 -m venv ..\.venv
```

Activate it:

```powershell
..\.venv\Scripts\Activate.ps1
```

Verify Python:

```powershell
python --version
```

Expected: Python 3.11.x

## 4. Upgrade Build Tools

```powershell
python -m pip install --upgrade pip setuptools wheel
```

## 5. Install Development Dependencies

SQLAlchemy must be built without its compiled C extensions on systems where Windows Code Integrity blocks those extensions.

Run:

```powershell
$env:DISABLE_SQLALCHEMY_CEXT = "1"

python -m pip install --no-binary sqlalchemy -r requirements-dev-lock.txt

Remove-Item Env:\DISABLE_SQLALCHEMY_CEXT
```

This installs the pinned development dependencies from the lockfile and builds SQLAlchemy in Pure Python mode.

## 6. Verify Installation

Check dependency consistency:

```powershell
python -m pip check
```

Verify core imports:

```powershell
python -c "import fastapi, sqlalchemy, alembic, pg8000, pydantic, pytest; print('Backend imports: PASS')"
```

Verify SQLAlchemy uses Pure Python:

```powershell
python -c "import sqlalchemy; from pathlib import Path; p=Path(sqlalchemy.__file__).parent; f=list(p.rglob('*.pyd')); print('Compiled extensions:', len(f)); print('Pure Python:', len(f)==0)"
```

Expected:

```text
Compiled extensions: 0
Pure Python: True
```

## 7. Dependency Management

Dependency input files:

- `requirements.in` — direct production dependencies.
- `requirements-dev.in` — direct development dependencies.

Generated lockfiles:

- `requirements-lock.txt` — pinned production dependencies.
- `requirements-dev-lock.txt` — pinned development dependencies.

When changing dependencies, update the input files and regenerate the lockfiles using `pip-tools`.

Do not manually edit generated lockfiles.

## 8. Important Notes

- Never commit `.env` files or API keys.
- Do not disable Windows security or Code Integrity policies.
- Use the development lockfile for local development and testing.
- A successful SQLAlchemy engine creation does not prove that a PostgreSQL server is reachable. Test actual database connectivity separately after configuring the database.