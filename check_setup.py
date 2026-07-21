# Run this script to verify your development environment is correctly configured.
# Usage: .\.venv\Scripts\python.exe check_setup.py

import subprocess
import sys


def check(name: str, fn) -> bool:
    try:
        result = fn()
        print(f"  [OK] {name}: {result}")
        return True
    except Exception as e:
        print(f"  [FAIL] {name}: {e}")
        return False


print("=" * 50)
print("  Environment Check")
print("=" * 50)
print()

results = []

print("[1] Python")
py_version = (
    f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
)
py_ok = "(OK >=3.11)" if sys.version_info >= (3, 11) else "(UPGRADE NEEDED - must be 3.11+)"
results.append(
    check(
        "Python version",
        lambda: f"{py_version} {py_ok}",
    )
)
print()

print("[2] Core packages")


def import_check(package: str, import_name: str | None = None):
    mod = import_name or package
    module = __import__(mod)
    version = getattr(module, "__version__", "installed")
    return version


results.append(check("fastapi", lambda: import_check("fastapi")))
results.append(check("uvicorn", lambda: import_check("uvicorn")))
results.append(check("sqlalchemy", lambda: import_check("sqlalchemy")))
results.append(check("pydantic", lambda: import_check("pydantic")))
results.append(check("pydantic-settings", lambda: import_check("pydantic_settings")))
results.append(check("alembic", lambda: import_check("alembic")))
results.append(check("python-dotenv", lambda: import_check("dotenv")))
results.append(check("httpx", lambda: import_check("httpx")))
results.append(check("pytest", lambda: import_check("pytest")))
print()

print("[3] PostgreSQL")


def check_postgres():
    import asyncio
    import os

    from dotenv import load_dotenv

    load_dotenv()
    db_url = os.environ.get("DATABASE_URL", "")
    if not db_url:
        raise ValueError(
            "DATABASE_URL not set in .env — did you create your .env file?"
        )

    import asyncpg

    async def _connect():
        url = db_url.replace("postgresql+asyncpg://", "postgresql://")
        conn = await asyncpg.connect(url, timeout=5)
        version = await conn.fetchval("SELECT version()")
        await conn.close()
        return version.split(",")[0]

    return asyncio.run(_connect())


results.append(check("PostgreSQL connection", check_postgres))
print()

print("[4] Redis")


def check_redis():
    import os

    from dotenv import load_dotenv

    load_dotenv()
    redis_url = os.environ.get("REDIS_URL", "redis://localhost:6379/0")

    import redis as redis_lib

    client = redis_lib.from_url(redis_url, socket_timeout=3)
    response = client.ping()
    client.close()
    if response:
        return f"PONG received from {redis_url}"
    raise ConnectionError("Redis did not respond to PING")


results.append(check("Redis connection", check_redis))
print()

print("[5] Git")


def check_git():
    result = subprocess.run(
        ["git", "--version"], capture_output=True, text=True, timeout=5
    )
    return result.stdout.strip()


results.append(check("git", check_git))
print()

print("[6] Docker")


def check_docker():
    result = subprocess.run(
        ["docker", "--version"], capture_output=True, text=True, timeout=5
    )
    return result.stdout.strip()


results.append(check("docker", check_docker))
print()

passed = sum(results)
total = len(results)
print("=" * 50)
if passed == total:
    print(f"  All {total} checks passed! You're ready to start.")
else:
    print(f"  {passed}/{total} checks passed.")
    print(f"  {total - passed} check(s) failed. See the errors above.")
    print("  Check roadmap/intern/docs/00-getting-started/README.md for help.")
print("=" * 50)
