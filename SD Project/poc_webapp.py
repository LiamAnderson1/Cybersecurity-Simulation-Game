from flask import Flask, render_template_string, request
import subprocess, sys, os, json

app = Flask(__name__)

SCRIPT = os.path.join(os.path.dirname(__file__), "poc_terminal.py")

HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>Cybersecurity Game Simulator</title>
    <style>
        body { background:#121212; color:#e0e0e0; font-family: Consolas, monospace; padding:20px; }
        h1 { color:#4CAF50; }
        form { margin-bottom:20px; }
        input, select, button { margin:5px; padding:6px; font-size:16px; }
        pre { background:#1e1e1e; padding:10px; border-radius:8px; overflow-x:auto; }
    </style>
</head>
<body>
    <h1>Cybersecurity Game Simulator - PoC</h1>
    <form method="POST">
        <label>Seed: <input type="number" name="seed" value="{{ seed }}"></label><br>
        <label>Attack Type:</label>
        <select name="attack">
            <option value="auto" {% if attack == 'auto' %}selected{% endif %}>Random</option>
            <option value="port_scan" {% if attack == 'port_scan' %}selected{% endif %}>Port Scan</option>
            <option value="brute_force" {% if attack == 'brute_force' %}selected{% endif %}>Brute Force</option>
        </select><br>
        <label>RateLimiter Threshold: <input type="number" name="rl_threshold" value="{{ rl }}"></label><br>
        <label>IDS Fail Threshold: <input type="number" name="ids_threshold" value="{{ ids }}"></label><br>
        <button type="submit">Run Simulation</button>
    </form>

    {% if output %}
        <h3>Simulation Results:</h3>
        <pre>{{ output }}</pre>
    {% endif %}
</body>
</html>
"""

@app.route("/", methods=["GET", "POST"])
def index():
    seed = request.form.get("seed", 42)
    attack = request.form.get("attack", "auto")
    rl = request.form.get("rl_threshold", 4)
    ids = request.form.get("ids_threshold", 3)
    output = ""

    if request.method == "POST":
        cmd = [sys.executable, SCRIPT, "--seed", str(seed)]
        # Run the script and capture the output
        proc = subprocess.run(cmd, capture_output=True, text=True)
        output = proc.stdout + ("\nERRORS:\n" + proc.stderr if proc.stderr else "")

    return render_template_string(HTML, output=output, seed=seed, attack=attack, rl=rl, ids=ids)

if __name__ == "__main__":
    app.run(debug=True)
