# 04 — Coding Standards

## Language & Tools

- **Python:** 3.12+ only
- **Package manager:** `uv` (commands: `uv add`, `uv sync`, `uv run`)
- **Linter:** `ruff` (config in pyproject.toml)
- **Type checker:** `mypy` strict mode
- **Formatter:** `ruff format`

## MUST Follow

### 1. Type hints

ทุก function ต้องมี type hints:

```python
# ✅ GOOD
async def fetch_section(url: str, timeout: float = 30.0) -> LawSection:
    ...

# ❌ BAD
async def fetch_section(url, timeout=30):
    ...
```

### 2. Pydantic v2 for data models

```python
from pydantic import BaseModel, Field
from typing import Annotated

class LawSection(BaseModel):
    section_num: Annotated[int, Field(ge=1)]
    text: str
```

### 3. Async/await for I/O

```python
# ✅ GOOD — async DB query
async with db.session() as session:
    result = await session.execute(query)

# ❌ BAD — sync in async context
result = db.query(Model).filter(...).first()
```

### 4. Logging via `rich`

```python
# ✅ GOOD
from rich.console import Console
console = Console()
console.log("Fetched section", section_num=575)

# ❌ BAD
print(f"Fetched section {section_num}")
```

### 5. Specific exception handling

```python
# ✅ GOOD
try:
    response = await client.get(url)
    response.raise_for_status()
except httpx.HTTPStatusError as e:
    logger.warning("HTTP error", url=url, status=e.response.status_code)
    raise
except httpx.TimeoutException:
    logger.warning("Timeout", url=url)
    raise

# ❌ BAD
try:
    ...
except Exception as e:
    print(e)
```

### 6. Imports order

```python
# Standard library
import asyncio
from datetime import date
from pathlib import Path

# Third-party
import httpx
from pydantic import BaseModel

# Local
from app.config import settings
from app.models import LawSection
```

## File Limits

- **File length:** ไม่เกิน 300 บรรทัด — ถ้าเกิน split
- **Function length:** ไม่เกิน 50 บรรทัด — ถ้าเกิน refactor
- **Class length:** ไม่เกิน 150 บรรทัด

## Naming Conventions

```python
# Files: snake_case
scrape_krisdika.py

# Classes: PascalCase
class LawSection: ...

# Functions/variables: snake_case
def fetch_section(): ...

# Constants: UPPER_SNAKE_CASE
DEFAULT_TIMEOUT = 30.0

# Private: leading underscore
def _internal_helper(): ...
```

## Comments

- **English only ใน code comments** (convention)
- **ไทยได้ใน docstring** ถ้าอธิบาย Thai-specific concept
- **Avoid obvious comments** — comment "why" not "what"

```python
# ✅ GOOD
# Rate limit at 2 sec to respect krisdika.go.th policy
RATE_LIMIT = 2.0

# ❌ BAD
# Set rate limit to 2 seconds
RATE_LIMIT = 2.0
```

## Testing

- เขียน test เฉพาะตอน user ขอ
- หรือเฉพาะ critical path: parsing, retrieval scoring, citation extraction
- ไม่ต้อง 100% coverage
- ใช้ `pytest` + `pytest-asyncio`

## Anti-patterns to Avoid

- ❌ `from module import *`
- ❌ Mutable default arguments (`def f(x=[])`)
- ❌ Bare `except:` clauses
- ❌ Global mutable state
- ❌ `print()` for logging
- ❌ Magic numbers without constants
- ❌ Premature abstraction (สร้าง class/interface ที่ใช้แค่ครั้งเดียว)
