import json, os, threading, urllib.request

# set SIEM_URL to an empty string to turn sending off (for online hosting)
SIEM_URL = os.environ.get("SIEM_URL", "http://127.0.0.1:5000/api/event")
API_KEY = "change-this-key"

def _post(event):
    try:
        req = urllib.request.Request(SIEM_URL, data=json.dumps(event).encode(),
              headers={"Content-Type": "application/json", "X-API-Key": API_KEY})
        urllib.request.urlopen(req, timeout=3)
    except Exception as e:
        print("SIEM send failed:", e)

def send(type, email, ip, detail=""):
    event = {"type": type, "email": email, "ip": ip, "detail": detail}
    if SIEM_URL:
        threading.Thread(target=_post, args=(event,), daemon=True).start()
