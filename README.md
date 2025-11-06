# Web interface for gym_schedule

This tiny app serves the room availability in the browser.

Quick start

1. Install dependencies (preferably in a virtualenv):

```markdown
# Gym Schedule — Web UI

This small project provides a browser-based view of room availability. It reuses
the existing `reservation.py` helpers to fetch reservations, merge busy intervals,
and compute free slots.

Prerequisites
- Python 3.8+ (this repo was developed/tested with Python 3.12)
- git (optional)

Quick start (recommended: use a virtual environment)

```bash
# create and activate a venv (macOS / Linux / zsh)
python3 -m venv .venv
source .venv/bin/activate

# install dependencies
pip install -r requirements.txt

# start the web UI (the server will auto-open a browser when possible)
python3 web_reservation.py
```

Open http://127.0.0.1:8000 in your browser if it doesn't open automatically.
Use the date picker to change the displayed day. The timeline shows busy and free
blocks; the right-hand panels list the free slots and current bookings.

Files of interest
- `web_reservation.py` — Flask-based web UI (timeline, lists, simple date picker).
- `reservation.py` — core helpers: fetching JSON, parsing intervals, merging busy
	intervals and computing free slots. This is used by both the GUI and the web UI.
- `gui_reservation.py` — original Tkinter GUI (kept for reference). The web UI is
	the recommended interface.

Configuration notes
- The room id and open/close times are defined in `reservation.py` as constants
	(e.g. `ROOM_ID`, `OPEN_TIME`, `CLOSE_TIME`, `MIN_FREE_DURATION`). Edit there
	if you need to view another room or change analysis hours.
- To change the web server port, modify the `app.run(...)` call at the bottom of
	`web_reservation.py`.

Troubleshooting
- Address already in use: stop the process using the port or change the port in
	`web_reservation.py`.
- Network / fetch errors: `reservation.fetch_json` calls the remote API. If the
	remote endpoint is unreachable the web UI will show an error. Check your
	network and any proxy/firewall settings.
- Python syntax errors after edits: run

```bash
python3 -m py_compile *.py
```

and fix the reported file/line.

Development notes
- The timeline rendering is server-side (Jinja2). If you want a richer client
	experience (drag to reserve, month calendar), consider adding a small JS
	frontend and an API endpoint in `web_reservation.py`.

License & contact
- This is a small personal script; no license file is included. If you want me
	to add a license or tests, tell me which one you prefer.

```
