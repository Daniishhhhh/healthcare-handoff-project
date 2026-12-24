# Known open issues

Found by the reviews and confirmed, but not fixed. None of them matters for a demo with made-up data on one laptop. All of them would before anything wider. What the idea itself cannot do is in the README under Limitations.

## Security
- **Anyone can register**, as an intern or nurse, and any signed-in account can list the emails and roles of all active users (`GET /users`, used to pick a receiver). A real deployment needs approval of new accounts or an allowed email domain.
- **The login limit is kept in memory**, per process. It counts 50 failures per network address in 5 minutes, so people behind one shared address can lock each other out for a few minutes.
- **The API's own documentation pages are public** whenever the app runs on SQLite, which is the default.
- **`npm audit` reports 26 known vulnerabilities in the web packages** (24 December 2026). Five are in packages that ship with the page: axios, follow-redirects, form-data, react-router and react-router-dom. The rest, including the two critical ones (Vite and cross-spawn), are build tools. `npm audit fix` offers updates. They were not applied, because the screens would have to be tested again.

## Receiver check
- **Time zones.** The page uses the browser's time zone data and the check uses the server's. In a few zones the two can differ if the browser's data is old, so someone who did read could be marked wrong on a time.
- **An escalation by the sender closes an open check as void**, even if an answer was already wrong, so that attempt is not counted. The receiver cannot cause this alone.

## Handoffs and tasks
- **The due date of a draft task can be changed but not removed.**
- **Nothing escalates by itself.** The code for overdue handoffs exists but nothing schedules it. If that changes, it must skip tasks it has already escalated.
- **One gate message has a grammar mistake** ("A unstable patient has no contingency plan"). The gate had to stay as it was when it was scored.

## Not tested
PostgreSQL (including the downgrade of the database), several server processes at once, browsers other than Edge, and screen readers. Focus handling has no automated test.
