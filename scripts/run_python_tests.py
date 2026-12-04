"""Run the repository's Python tests without ambient package discovery."""
from pathlib import Path
import sys
import unittest


def main():
    root = Path(__file__).resolve().parents[1]
    suite_dir = root / "tests"
    if not suite_dir.is_dir() or suite_dir.resolve() != suite_dir:
        print("Repository Python test directory is missing or redirected.", file=sys.stderr)
        return 2
    sys.path.insert(0, str(root))
    try:
        suite = unittest.TestLoader().discover(str(suite_dir))
        if not suite.countTestCases():
            print("Repository Python test suite is empty.", file=sys.stderr)
            return 2
        return 0 if unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful() else 1
    finally:
        sys.path.remove(str(root))


if __name__ == "__main__":
    raise SystemExit(main())
