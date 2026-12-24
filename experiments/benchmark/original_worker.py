"""Runs the ORIGINAL ReadinessService, extracted from git, in its own process.

    python -I -B original_worker.py <extracted healthcare-handoff-backend folder>

One JSON request per input line, one JSON answer per output line. Nothing here imports
this repository: ``app`` is the extracted 2026 package, which has the same name as ours.
The requests are built by gates.original_input.
"""

import json
import sys
from datetime import datetime
from pathlib import Path


def main() -> None:
    backend = Path(sys.argv[1]).resolve()
    sys.path.insert(0, str(backend))

    import app
    if backend not in Path(app.__file__).resolve().parents:
        raise SystemExit(f"imported the wrong app package: {app.__file__}")

    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from sqlalchemy.pool import StaticPool

    from app.db.base import Base
    from app.models import Handoff, HandoffItem
    from app.services.readiness_service import ReadinessService

    engine = create_engine("sqlite://", poolclass=StaticPool)
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)

    for line in sys.stdin:
        request = json.loads(line)
        # The original reads the real clock. The cases have their own "now", so every date
        # is moved by the difference; the original code is not touched.
        shift = datetime.utcnow() - datetime.fromisoformat(request["now"])

        def moved(value):
            return datetime.fromisoformat(value) + shift if value else None

        with Session() as db:
            row = dict(request["handoff"])
            row["follow_up_deadline"] = moved(row["follow_up_deadline"])
            handoff = Handoff(**row)
            db.add(handoff)
            for item in request["items"]:
                item = dict(item, due_date=moved(item["due_date"]))
                db.add(HandoffItem(handoff_id=handoff.id, **item))
            db.flush()
            result = ReadinessService(db).validate_handoff(handoff)
            db.rollback()
        print(json.dumps({"failures": result["failures"], "warnings": result["warnings"]}),
              flush=True)


if __name__ == "__main__":
    main()
