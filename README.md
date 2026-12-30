# Account Takeover Early Warning

Flask app with new device/network alerts, typing pattern check, Panic Lock, recovery code unlock and Mini SIEM integration. Student project.

## Setup

```
1. Login app:  cd login_app ; pip install -r requirements.txt ; python app.py
   Open http://127.0.0.1:5001
2. SIEM: copy siem_addon/app_events.py into your Mini SIEM folder. In its app.py, after app = Flask(__name__), add:
       from app_events import bp
       app.register_blueprint(bp)
   Start the SIEM (port 5000) and open http://127.0.0.1:5000/app-logins
3. Set the same new API_KEY in siem_sender.py and app_events.py.
```
