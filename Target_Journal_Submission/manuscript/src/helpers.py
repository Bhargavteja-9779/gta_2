# Executed by build.py in the template namespace (S, M, T, audit available).
import json as _json
GSTI_COMMIT = open(__import__("os").path.join(ROOT_DIR, "code", "data", "raw", "gsti_database", "COMMIT.txt")).read().split()[0][:12] if __import__("os").path.exists(__import__("os").path.join(ROOT_DIR, "code", "data", "raw", "gsti_database", "COMMIT.txt")) else "83a7921f5a79"
