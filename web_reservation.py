#!/usr/bin/env python3
"""Lightweight web server to display room availability in the browser.

This module reuses the helper functions in `reservation.py` to fetch and
normalize reservations, compute merged busy intervals and free slots, and
render a simple timeline + lists in a responsive HTML page.

Features added:
- Automatic browser open when run from the command line
- Visual timeline where both busy and free blocks are shown
- Small spacing between adjacent busy blocks so visual gaps are clearer
"""
from datetime import datetime, date
import threading
import webbrowser
from flask import Flask, render_template_string, request
import reservation

app = Flask(__name__)

TEMPLATE = """
<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Availability — Gymnasium </title>
    <style>
      :root{
        --muted:#6b7280;
        --accent:#2563eb;
        --busy:#ef6c4f;
        --card:#ffffff;
        --bg:#f7fafc;
        --gutter:72px;
      }
      html,body{height:100%;}
      body{font-family: Inter, system-ui, -apple-system, Roboto, Arial, sans-serif; margin:0; background:var(--bg); color:#0f172a}
      .container{max-width:1200px;margin:24px auto;padding:16px}
      header{display:flex;align-items:center;justify-content:space-between;gap:12px;margin-bottom:18px}
      h1{font-size:20px;margin:0}
      .controls{display:flex;gap:12px;align-items:center}
      .controls input[type=date]{padding:8px;border-radius:6px;border:1px solid #e6edf3}
      .controls button{background:var(--accent);color:white;border:none;padding:8px 12px;border-radius:6px;cursor:pointer}
      .controls a{color:var(--accent);text-decoration:none;font-size:14px}

      .main{display:flex;gap:18px;height:calc(100vh - 160px)}
      .timeline-panel{flex:2;min-width:0}
      .side{flex:1;display:flex;flex-direction:column;gap:12px}

      .card{background:var(--card);border-radius:10px;padding:14px;box-shadow:0 6px 18px rgba(12,17,31,0.04);height:100%;overflow:auto}

      .timeline{
        position:relative;
        border-radius:8px;
        background:#fff;
        height:100%;
        border:1px solid #e6edf3;
        padding-left:var(--gutter);
      }

      .tick{
        position:absolute;
        left:8px;
        width:calc(var(--gutter) - 16px);
        text-align:right;
        font-size:12px;
        color:var(--muted);
        transform:translateY(-50%);
        z-index:3;
        pointer-events:none;
      }

      .rule{
        position:absolute;
        left:var(--gutter);
        right:8px;
        height:1px;
        background:#eef2f7;
        transform:translateY(-50%);
        z-index:1;
        pointer-events:none;
      }

      .layer{ position:absolute; inset:0; z-index:2; }

      .block{
        position:absolute;
        left:calc(var(--gutter) + 6px);
        right:12px;
        border-radius:7px;
        display:flex;align-items:center;justify-content:center;
        font-size:12px;
        line-height:1;
        padding:4px 6px;
        box-shadow:0 2px 8px rgba(0,0,0,0.06);
        overflow:hidden;
        white-space:nowrap;
        text-overflow:ellipsis;
      }
      .free{ background:#e8fff1; color:#0a5130; border:1px solid #b8f0cf; }
      .busy{ background:var(--busy); color:#fff; }

      table{width:100%;border-collapse:collapse}
      table th{font-size:13px;color:var(--muted);text-align:left;padding:8px 6px;border-bottom:1px solid #f1f5f9}
      table td{padding:10px 6px;border-bottom:1px solid #fafafa}
      .muted{color:var(--muted);font-size:13px}

      @media (max-width:900px){
        .main{flex-direction:column;height:auto}
      }
    </style>
  </head>
  <body>
    <div class="container">
      <header>
        <h1>Room {{ room_id }} — Availability</h1>
        <div class="controls">
          <form method="get" action="/">
            <label for="d">Date</label>
            <input id="d" type="date" name="d" value="{{ selected_date.isoformat() }}">
            <button type="submit">Show</button>
            <a href="/">Today</a>
          </form>
        </div>
      </header>

      <div class="main">
        <div class="timeline-panel">
          <div class="card timeline" id="timeline">
            {% for t in ticks %}
              <div class="tick" style="top:{{ t.top }}%">{{ t.label }}</div>
              <div class="rule" style="top:{{ t.top }}%"></div>
            {% endfor %}
            <div class="layer">
              {% for f in free %}
                <div class="block free" title="Free {{ f.start }}–{{ f.end }}" style="top:{{ f.top }}%; height:{{ f.height }}%">{{ f.start }}–{{ f.end }}</div>
              {% endfor %}
              {% for b in busy %}
                <div class="block busy" title="{{ b.title }}" style="top:{{ b.top }}%; height:{{ b.height }}%">{{ b.label }}</div>
              {% endfor %}
            </div>
          </div>
          <div class="muted" style="margin-top:8px">Time window: {{ open_time }}–{{ close_time }} · Minimum free duration: {{ min_free }}</div>
        </div>

        <div class="side">
          <div class="card">
            <h3 style="margin-top:0;margin-bottom:8px">Free Slots</h3>
            {% if free %}
              <table>
                <thead><tr><th>Start</th><th>End</th></tr></thead>
                <tbody>
                  {% for f in free %}
                  <tr><td>{{ f.start }}</td><td>{{ f.end }}</td></tr>
                  {% endfor %}
                </tbody>
              </table>
            {% else %}
              <div class="muted">No free slots ≥ minimum duration</div>
            {% endif %}
          </div>

          <div class="card">
            <h3 style="margin-top:0;margin-bottom:8px">Busy</h3>
            {% if busy %}
              <table>
                <thead><tr><th>Start</th><th>End</th><th>Title</th></tr></thead>
                <tbody>
                  {% for b in busy %}
                  <tr><td>{{ b.start }}</td><td>{{ b.end }}</td><td>{{ b.title }}</td></tr>
                  {% endfor %}
                </tbody>
              </table>
            {% else %}
              <div class="muted">No bookings</div>
            {% endif %}
          </div>
        </div>
      </div>
    </div>
  </body>
</html>
"""

def prepare_for_template(selected_date):
    yyyymmdd = selected_date.strftime("%Y%m%d")
    try:
        data = reservation.fetch_json(yyyymmdd, reservation.ROOM_ID)
    except Exception as e:
        return {"error": str(e)}
    records = data if isinstance(data, list) else data.get("items") or []
    if not isinstance(records, list):
        return {"error": "Unexpected server response"}

    intervals = []
    day_dt = datetime.combine(selected_date, reservation.OPEN_TIME)
    for rec in records:
        parsed = reservation.coerce_interval(rec, day_dt)
        if parsed:
            intervals.append(parsed)

    busy = reservation.merge_intervals(intervals) if intervals else []
    free = reservation.compute_free(datetime.combine(selected_date, reservation.OPEN_TIME), busy)

    # Build timeline positions (percent)
    day_open = datetime.combine(selected_date, reservation.OPEN_TIME)
    day_close = datetime.combine(selected_date, reservation.CLOSE_TIME)
    total_sec = max(1, (day_close - day_open).total_seconds())

    # Tick generation: one tick per full hour
    ticks = []
    start_hr = reservation.OPEN_TIME.hour
    end_hr = reservation.CLOSE_TIME.hour
    for h in range(start_hr, end_hr + 1):
        tick_dt = datetime.combine(selected_date, reservation.OPEN_TIME.replace(hour=h, minute=0))
        top = ((tick_dt - day_open).total_seconds() / total_sec) * 100
        ticks.append({"label": f"{h:02d}:00", "top": max(0, min(100, top))})

    busy_items = []
    for s, e, title in busy:
        top = ((s - day_open).total_seconds() / total_sec) * 100
        height = ((e - s).total_seconds() / total_sec) * 100
        # Gap visuel très léger pour éviter que deux blocs se touchent visuellement
        gap = 0.4  # en pourcentage, très discret
        top = max(0.0, top + gap * 0.5)
        height = max(0.6, height - gap)  # min 0.6% de hauteur
        busy_items.append({
            "top": round(top, 6),
            "height": round(height, 6),
            "label": f"{s.strftime('%H:%M')}–{e.strftime('%H:%M')}",
            "title": title or "Reserved",
            "start": s.strftime('%H:%M'),
            "end": e.strftime('%H:%M')
        })

    free_items = []
    for s, e in free:
        top = ((s - day_open).total_seconds() / total_sec) * 100
        height = ((e - s).total_seconds() / total_sec) * 100
        inset = 0.3  # micro-inset
        top = max(0.0, top + inset)
        height = max(0.8, height - inset * 2)  # min 0.8%
        free_items.append({
            "top": round(top, 6),
            "height": round(height, 6),
            "start": s.strftime('%H:%M'),
            "end": e.strftime('%H:%M')
        })

    return {
        "busy": busy_items,
        "free": free_items,
        "ticks": ticks,
        "open_time": reservation.OPEN_TIME.strftime('%H:%M'),
        "close_time": reservation.CLOSE_TIME.strftime('%H:%M'),
        "min_free": str(reservation.MIN_FREE_DURATION),
    }


@app.route('/')
def index():
    d = request.args.get('d')
    if d:
        try:
            selected = datetime.strptime(d, '%Y-%m-%d').date()
        except Exception:
            return 'Invalid date', 400
    else:
        selected = date.today()

    ctx = prepare_for_template(selected)
    if 'error' in ctx:
        return f"Error: {ctx['error']}", 500

    return render_template_string(TEMPLATE,
                                  room_id=reservation.ROOM_ID,
                                  selected_date=selected,
                                  busy=ctx['busy'],
                                  free=ctx['free'],
                                  ticks=ctx['ticks'],
                                  open_time=ctx['open_time'],
                                  close_time=ctx['close_time'],
                                  min_free=ctx['min_free'])


if __name__ == '__main__':
  # If invoked directly, open the browser automatically after server starts.
  try:
    # small delay to let the server bind, then open the default browser
    threading.Timer(0.6, lambda: webbrowser.open('http://127.0.0.1:8000')).start()
  except Exception:
    # non-fatal if webbrowser fails on headless systems
    pass
  app.run(host='127.0.0.1', port=8000)
