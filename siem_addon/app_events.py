import sqlite3
from flask import Blueprint, request, render_template_string

bp = Blueprint("app_events", __name__)
API_KEY = "change-this-key"

def db():
    conn = sqlite3.connect("app_events.db")
    conn.execute("CREATE TABLE IF NOT EXISTS events (time TIMESTAMP DEFAULT CURRENT_TIMESTAMP, "
                 "type TEXT, email TEXT, ip TEXT, detail TEXT)")
    return conn

@bp.route("/api/event", methods=["POST"])
def add_event():
    if request.headers.get("X-API-Key") != API_KEY:
        return {"error": "unauthorized"}, 401
    e = request.get_json(silent=True) or {}
    conn = db()
    with conn:
        conn.execute("INSERT INTO events (type, email, ip, detail) VALUES (?,?,?,?)",
                     [str(e.get(k, ""))[:200] for k in ("type", "email", "ip", "detail")])
    conn.close()
    return {"ok": True}

PAGE = """<meta http-equiv="refresh" content="10"><h2>App logins</h2>
<ul>{% for t, n in counts %}<li>{{ t }}: {{ n }}</li>{% endfor %}</ul>
<table border="1" cellpadding="5"><tr><th>Time (UTC)</th><th>Type</th><th>Email</th><th>IP</th><th>Detail</th></tr>
{% for r in rows %}<tr>{% for c in r %}<td>{{ c }}</td>{% endfor %}</tr>{% endfor %}</table>"""

@bp.route("/app-logins")
def page():
    conn = db()
    counts = conn.execute("SELECT type, COUNT(*) FROM events GROUP BY type").fetchall()
    rows = conn.execute("SELECT * FROM events ORDER BY rowid DESC LIMIT 50").fetchall()
    conn.close()
    return render_template_string(PAGE, counts=counts, rows=rows)
