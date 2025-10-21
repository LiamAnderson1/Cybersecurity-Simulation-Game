
#!/usr/bin/env python3
# Proof-of-Concept terminal simulator for the Cybersecurity Game Simulator
# Save as poc_terminal.py and run with: python poc_terminal.py --seed 42
import argparse
import random
import sqlite3
import time
import os
from datetime import datetime, timezone

DB_PATH = "poc_logs.sqlite"

def now_ts():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')

def log_to_db(conn, event_type, details):
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO events (timestamp, event_type, details) VALUES (?, ?, ?);",
        (now_ts(), event_type, details)
    )
    conn.commit()

class Monitor:
    def __init__(self, conn):
        self.conn = conn
        self.alerts = []

    def emit(self, event_type, details):
        print(f"[{now_ts()}] {event_type}: {details}")
        log_to_db(self.conn, event_type, details)
        if event_type == "ALERT":
            self.alerts.append(details)

class RateLimiter:
    def __init__(self, threshold=5):
        self.threshold = threshold
        self.attempts = {}

    def on_event(self, monitor, event):
        ip = event.get("ip", "unknown")
        if event["type"] in ("CONN_ATTEMPT", "LOGIN_ATTEMPT"):
            self.attempts[ip] = self.attempts.get(ip, 0) + 1
            if self.attempts[ip] > self.threshold:
                detail = f"RateLimiter blocked {ip} after {self.attempts[ip]} attempts"
                monitor.emit("DEFENSE_ACTION", detail)
                return {"action": "block", "reason": "rate_limit"}
        return {"action": "allow"}

class BasicIDS:
    def __init__(self, fail_threshold=3):
        self.fail_threshold = fail_threshold
        self.failed_logins = {}

    def on_event(self, monitor, event):
        if event["type"] == "LOGIN_ATTEMPT":
            ip = event.get("ip", "unknown")
            success = event.get("success", False)
            if not success:
                self.failed_logins[ip] = self.failed_logins.get(ip, 0) + 1
                if self.failed_logins[ip] >= self.fail_threshold:
                    detail = f"IDS detected suspicious login attempts from {ip} ({self.failed_logins[ip]} fails)"
                    monitor.emit("ALERT", detail)
                    return {"alerted": True}
        return {"alerted": False}

class PortScanAttack:
    def __init__(self, ip="127.0.0.1", ports=None, intensity=10):
        self.ip = ip
        self.ports = ports or [22, 80, 443, 8080, 3306]
        self.intensity = intensity

    def run(self, monitor, defenses):
        blocked = False
        for i in range(self.intensity):
            port = random.choice(self.ports)
            ev = {"type": "CONN_ATTEMPT", "ip": self.ip, "target": f"port:{port}"}
            monitor.emit("EVENT", f"Port scan attempt on {port} from {self.ip}")
            for d in defenses:
                res = d.on_event(monitor, ev)
                if res.get("action") == "block":
                    blocked = True
                    monitor.emit("EVENT", f"Port {port} probes blocked by defense")
                    return {"type": "port_scan", "mitigated": blocked}
            time.sleep(0.12)
        return {"type": "port_scan", "mitigated": blocked}

class BruteForceAttack:
    def __init__(self, ip="192.168.1.100", attempts=12):
        self.ip = ip
        self.attempts = attempts

    def run(self, monitor, defenses):
        mitigated = False
        success = False
        for i in range(self.attempts):
            attempt_success = random.random() < 0.08
            ev = {"type": "LOGIN_ATTEMPT", "ip": self.ip, "target": "web-login", "success": attempt_success}
            monitor.emit("EVENT", f"Login attempt #{i+1} from {self.ip} (success={attempt_success})")
            for d in defenses:
                res = d.on_event(monitor, ev)
                if res.get("action") == "block":
                    mitigated = True
                    monitor.emit("EVENT", f"Brute-force attempts blocked by defense at try #{i+1}")
                    return {"type": "brute_force", "mitigated": mitigated, "breach": success}
                if res.get("alerted"):
                    pass
            if attempt_success:
                success = True
                monitor.emit("EVENT", f"*** Breach! Successful login from {self.ip} ***")
                break
            time.sleep(0.12)
        return {"type": "brute_force", "mitigated": mitigated, "breach": success}

def compute_score(log_conn):
    cur = log_conn.cursor()
    cur.execute("SELECT event_type, COUNT(*) FROM events GROUP BY event_type;")
    rows = cur.fetchall()
    counts = {r[0]: r[1] for r in rows}
    score = 0
    reasons = []
    alerts = counts.get("ALERT", 0)
    defenses = counts.get("DEFENSE_ACTION", 0)
    breaches = 0
    cur.execute("SELECT details FROM events WHERE event_type='EVENT';")
    evs = cur.fetchall()
    for (d,) in evs:
        if "Breach!" in d or "Breach" in d:
            breaches += 1
    score += min(alerts * 10, 40)
    if alerts:
        reasons.append(f"Detected alerts: {alerts} (+{min(alerts*10,40)})")
    score += min(defenses * 10, 40)
    if defenses:
        reasons.append(f"Defenses triggered: {defenses} (+{min(defenses*10,40)})")
    if breaches > 0:
        penalty = breaches * 30
        score -= penalty
        reasons.append(f"Breach(es) occurred: {breaches} (-{penalty})")
    score = max(0, min(100, score))
    return score, reasons, {"alerts": alerts, "defenses": defenses, "breaches": breaches}

def setup_db(path=DB_PATH):
    first = not os.path.exists(path)
    conn = sqlite3.connect(path, check_same_thread=False)
    if first:
        cur = conn.cursor()
        cur.execute("""
            CREATE TABLE events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT,
                event_type TEXT,
                details TEXT
            );
        """)
        conn.commit()
    return conn

def run_poc(seed):
    random.seed(seed)
    conn = setup_db(DB_PATH)
    monitor = Monitor(conn)
    conn.execute("DELETE FROM events;")
    conn.commit()
    monitor.emit("INFO", f"Starting PoC simulation with seed={seed}")
    attacks = [PortScanAttack(intensity=8), BruteForceAttack(attempts=10)]
    attack = random.choice(attacks)
    monitor.emit("INFO", f"Selected attack: {attack.__class__.__name__}")
    defenses = [RateLimiter(threshold=4), BasicIDS(fail_threshold=3)]
    monitor.emit("INFO", "Defenses initialized: RateLimiter(threshold=4), BasicIDS(fail_threshold=3)")
    result = attack.run(monitor, defenses)
    monitor.emit("INFO", f"Attack finished: {result}")
    score, reasons, stats = compute_score(conn)
    monitor.emit("RESULT", f"Final Score: {score}/100")
    monitor.emit("RESULT", f"Details: {reasons}")
    monitor.emit("RESULT", f"Stats: {stats}")
    print("\\nLog stored at:", DB_PATH)
    conn.close()

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="PoC Terminal for Cybersecurity Game Simulator")
    parser.add_argument("--seed", type=int, default=42, help="Random seed for deterministic scenarios")
    args = parser.parse_args()
    run_poc(args.seed)
