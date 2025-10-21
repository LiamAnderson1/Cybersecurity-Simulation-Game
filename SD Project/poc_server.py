#!/usr/bin/env python3
"""poc_server.py
A tiny Flask wrapper that runs the PoC script and returns JSON results at /run?seed=NN
Not production-ready — intended for local demo only.
Usage:
  pip install Flask
  python poc_server.py
Then visit: http://127.0.0.1:5000/run?seed=42
"""
from flask import Flask, request, jsonify
import os, sys, subprocess, shlex, tempfile, json

app = Flask(__name__)
SCRIPT = os.path.join(os.path.dirname(__file__), "poc_terminal.py")

def run_poc_seed(seed):
    cmd = [sys.executable, SCRIPT, "--seed", str(seed)]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    out = proc.stdout
    err = proc.stderr
    # simple parse (reuse same heuristics as grade_scenario)
    result = {"seed": seed, "stdout": out, "stderr": err, "returncode": proc.returncode}
    return result

@app.route("/run")
def run_route():
    seed = request.args.get("seed", default="42")
    try:
        seed_i = int(seed)
    except ValueError:
        return jsonify({"error": "seed must be integer"}), 400
    res = run_poc_seed(seed_i)
    return jsonify(res)

@app.route("/")
def index():
    return "<p>PoC server running. Use /run?seed=42 to run a demo.</p>"

if __name__ == "__main__":
    app.run(debug=True)
