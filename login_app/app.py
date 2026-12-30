import os, secrets, sqlite3
from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
from db import get_db, init_db
from security import too_many_fails, record_fail, check_suspicious, update_typing
from siem_sender import send

app = Flask(__name__)
app.secret_key = os.environ.get("ATEW_SECRET") or secrets.token_hex(32)
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax")
if os.environ.get("ATEW_PROXY"):  # set this only behind a hosting proxy
    from werkzeug.middleware.proxy_fix import ProxyFix
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1)
init_db()

def query(sql, args=()):
    conn = get_db()
    with conn:
        rows = conn.execute(sql, args).fetchall()
    conn.close()
    return rows

def csrf_token():
    session.setdefault("csrf", secrets.token_hex(16))
    return session["csrf"]
app.jinja_env.globals["csrf_token"] = csrf_token

@app.before_request
def protect():
    if request.method == "POST":
        if not session.get("csrf") or session["csrf"] != request.form.get("csrf"):
            return "Invalid request", 400
    if "uid" in session:  # Panic Lock logs out every session
        rows = query("SELECT locked FROM users WHERE id=?", (session["uid"],))
        if not rows or rows[0]["locked"]:
            session.clear()

@app.route("/")
def home():
    return redirect(url_for("dashboard" if "uid" in session else "login"))

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        email = request.form["email"].strip().lower()
        password = request.form["password"]
        if len(password) < 8:
            flash("Password must be at least 8 characters.")
        else:
            try:
                code = secrets.token_hex(8)
                query("INSERT INTO users (email, password_hash, recovery_hash) VALUES (?,?,?)",
                      (email, generate_password_hash(password), generate_password_hash(code)))
                flash(f"Registered. Save this recovery code now, it is shown only once: {code}")
                return redirect(url_for("login"))
            except sqlite3.IntegrityError:
                flash("Email already registered.")
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method != "POST":
        return render_template("login.html")
    email = request.form["email"].strip().lower()
    try:
        speed = float(request.form.get("typing_speed") or 0)
    except ValueError:
        speed = 0
    ip = request.remote_addr
    device = request.headers.get("User-Agent", "unknown")[:200]
    add = ("INSERT INTO login_history (user_id, ip, device, typing_speed, success, suspicious, reason) "
           "VALUES (?,?,?,?,?,?,?)")
    if too_many_fails(email, ip):
        send("blocked", email, ip, "too many attempts")
        flash("Too many attempts. Try again in 10 minutes.")
        return render_template("login.html")
    rows = query("SELECT * FROM users WHERE email=?", (email,))
    user = rows[0] if rows else None
    if not user or not check_password_hash(user["password_hash"], request.form["password"]):
        record_fail(email, ip)
        if user:
            query(add, (user["id"], ip, device, speed, 0, 0, "wrong password"))
        send("login_failed", email, ip)
        flash("Wrong email or password.")
        return render_template("login.html")
    if user["locked"]:
        send("locked_attempt", email, ip)
        flash("Account is frozen by Panic Lock.")
        return render_template("login.html")
    reason = check_suspicious(user, ip, device, speed)
    query(add, (user["id"], ip, device, speed, 1, int(bool(reason)), reason))
    if not reason:
        update_typing(user, speed)
    send("suspicious_login" if reason else "login_ok", email, ip, reason)
    session.clear()
    session.update(uid=user["id"], email=email)
    return redirect(url_for("dashboard"))

@app.route("/unlock", methods=["GET", "POST"])
def unlock():
    if request.method == "POST":
        email = request.form["email"].strip().lower()
        ip = request.remote_addr
        if too_many_fails(email, ip):
            flash("Too many attempts. Try again in 10 minutes.")
            return render_template("unlock.html")
        rows = query("SELECT * FROM users WHERE email=?", (email,))
        u = rows[0] if rows else None
        if (u and u["recovery_hash"] and check_password_hash(u["password_hash"], request.form["password"])
                and check_password_hash(u["recovery_hash"], request.form["code"].strip().lower())):
            code = secrets.token_hex(8)
            query("UPDATE users SET locked=0, recovery_hash=? WHERE id=?", (generate_password_hash(code), u["id"]))
            send("account_unlocked", email, ip)
            flash(f"Unlocked. Your new recovery code, shown only once: {code}")
            return redirect(url_for("login"))
        record_fail(email, ip)
        send("unlock_failed", email, ip)
        flash("Details do not match.")
    return render_template("unlock.html")

@app.route("/dashboard")
def dashboard():
    if "uid" not in session:
        return redirect(url_for("login"))
    history = query("SELECT * FROM login_history WHERE user_id=? ORDER BY id DESC LIMIT 20", (session["uid"],))
    return render_template("dashboard.html", history=history, email=session["email"])

@app.route("/panic", methods=["POST"])
def panic():
    if "uid" in session:
        query("UPDATE users SET locked=1 WHERE id=?", (session["uid"],))
        send("panic_lock", session["email"], request.remote_addr)
        session.clear()
        flash("Panic Lock on. Account frozen.")
    return redirect(url_for("login"))

@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return redirect(url_for("login"))

if __name__ == "__main__":
    app.run(port=5001)
