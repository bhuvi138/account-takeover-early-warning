from db import get_db

def too_many_fails(email, ip):
    conn = get_db()
    n = conn.execute("SELECT COUNT(*) FROM failed_attempts WHERE (email=? OR ip=?) "
                     "AND created_at > datetime('now','-10 minutes')", (email, ip)).fetchone()[0]
    conn.close()
    return n >= 5

def record_fail(email, ip):
    conn = get_db()
    with conn:
        conn.execute("INSERT INTO failed_attempts (email, ip) VALUES (?,?)", (email, ip))
    conn.close()

def check_suspicious(user, ip, device, speed):
    conn = get_db()
    def seen(column, value):  # column names are fixed strings below
        return conn.execute(f"SELECT 1 FROM login_history WHERE user_id=? AND success=1 AND {column}=?",
                            (user["id"], value)).fetchone()
    reasons = []
    if conn.execute("SELECT 1 FROM login_history WHERE user_id=? AND success=1", (user["id"],)).fetchone():
        if not seen("device", device): reasons.append("new device")
        if not seen("ip", ip): reasons.append("new network")
    conn.close()
    avg = user["typing_avg"]
    if user["typing_count"] >= 3 and speed and avg and abs(speed - avg) / avg > 0.5:
        reasons.append("typing pattern different")
    return ", ".join(reasons)

def update_typing(user, speed):
    if not speed:
        return
    n = user["typing_count"]
    conn = get_db()
    with conn:
        conn.execute("UPDATE users SET typing_avg=?, typing_count=? WHERE id=?",
                     ((user["typing_avg"] * n + speed) / (n + 1), n + 1, user["id"]))
    conn.close()
