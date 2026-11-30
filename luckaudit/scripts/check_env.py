"""Check interpreter and the exact supported calendar dependency."""
import sys
from importlib.metadata import PackageNotFoundError, version

REQUIRED_LUNAR = "1.4.8"


def check_environment():
    if sys.version_info < (3, 9):
        raise RuntimeError("Python 3.9+ is required")
    try:
        installed = version("lunar-python")
    except PackageNotFoundError:
        raise RuntimeError("Install lunar-python==1.4.8 from requirements.txt") from None
    if installed != REQUIRED_LUNAR:
        raise RuntimeError("Expected lunar-python==1.4.8; installed " + installed)
    import lunar_python  # noqa: F401


if __name__ == "__main__":
    try:
        check_environment()
    except (RuntimeError, ImportError) as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(2)
    print("OK: Python 3.9+ / lunar-python==1.4.8")
