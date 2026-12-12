"""Keep the automated suite offline even when a developer has backend/.env configured."""

import atexit
import os
import tempfile

_tmp_rl_fd, _tmp_rl_path = tempfile.mkstemp(prefix="briefready-pytest-rl-", suffix=".sqlite3")
os.close(_tmp_rl_fd)


def _cleanup_rl_db() -> None:
    for suffix in ("", "-wal", "-shm"):
        try:
            os.remove(f"{_tmp_rl_path}{suffix}")
        except OSError:
            pass


atexit.register(_cleanup_rl_db)

os.environ["ANALYSIS_MODE"] = "fallback"
os.environ["GEMINI_API_KEY"] = ""
os.environ["ANALYSIS_RATE_LIMIT_DB"] = _tmp_rl_path
