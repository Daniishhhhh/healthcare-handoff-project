"""One uvicorn process of one build. Run by races.py inside that build's folder:

    python serve.py ROOT PORT

For the crash test, CRASH_LOG names a file that every write and commit is appended to once
the file CRASH_ARMED exists, and CRASH_AT=n makes the process exit at the n-th of them.
This only listens to SQLAlchemy events; no application code is changed.
"""

import os
import re
import sys

import common

CRASH_EXIT = 77


def install_crash_points(engine) -> None:
    from sqlalchemy import event
    from sqlalchemy.orm import Session

    log, armed = os.environ["CRASH_LOG"], os.environ["CRASH_ARMED"]
    crash_at = int(os.environ.get("CRASH_AT", "-1"))
    seen = [0]

    def point(name: str) -> None:
        if not os.path.exists(armed):
            return
        with open(log, "a", encoding="utf-8") as f:
            f.write(name + "\n")
        if seen[0] == crash_at:
            os._exit(CRASH_EXIT)
        seen[0] += 1

    def after_write(conn, cursor, statement, parameters, context, executemany):
        match = re.match(r"\s*(INSERT INTO|UPDATE|DELETE FROM)\s+(\w+)", statement, re.I)
        if match:
            point(f"after {match[1].split()[0].upper()} {match[2]}")

    event.listen(engine, "after_cursor_execute", after_write)
    event.listen(engine, "commit", lambda conn: point("before COMMIT"))
    event.listen(Session, "after_commit", lambda session: point("after COMMIT"))


def main() -> None:
    root, port = sys.argv[1], int(sys.argv[2])
    common.use_build(root)

    import logging
    logging.disable(logging.CRITICAL)
    import uvicorn
    from app.db.database import engine
    from app.main import app

    if os.environ.get("CRASH_LOG"):
        install_crash_points(engine)
    uvicorn.run(app, host="127.0.0.1", port=port, log_level="critical", access_log=False)


if __name__ == "__main__":
    main()
