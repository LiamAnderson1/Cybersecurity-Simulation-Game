#!/usr/bin/env python3
"""grade_scenario.py
Run the PoC headless (non-interactive) and output a small JSON summary useful for grading.
Usage:
    python grade_scenario.py --seed 42
Returns JSON to stdout with keys: seed, score, reasons, stats, raw_output_path
"""
import argparse, subprocess, sys, json, shlex, tempfile, os, re

SCRIPT = os.path.join(os.path.dirname(__file__), "poc_terminal.py")

def parse_output(output):
    # find Final Score line and Details and Stats
    score = None
    reasons = []
    stats = {}
    for line in output.splitlines():
        if "Final Score:" in line:
            m = re.search(r"Final Score:\s*(\d+)", line)
            if m:
                score = int(m.group(1))
        if "Details:" in line:
            # capture Python list repr after 'Details:'
            idx = line.find("Details:")
            details_text = line[idx + len("Details:"):].strip()
            try:
                reasons = eval(details_text)
            except Exception:
                reasons = [details_text]
        if "Stats:" in line:
            idx = line.find("Stats:")
            stats_text = line[idx + len("Stats:"):].strip()
            try:
                stats = eval(stats_text)
            except Exception:
                stats = {}
    return score, reasons, stats

def run(seed):
    cmd = [sys.executable, SCRIPT, "--seed", str(seed)]
    # run and capture output
    proc = subprocess.run(cmd, capture_output=True, text=True)
    out = proc.stdout
    err = proc.stderr
    score, reasons, stats = parse_output(out + "\\n" + err)
    # save raw output for inspection
    fd, path = tempfile.mkstemp(prefix="poc_raw_", suffix=".log", text=True)
    with os.fdopen(fd, "w") as f:
        f.write(out)
        f.write("\\n=== STDERR ===\\n")
        f.write(err)
    return {"seed": seed, "score": score, "reasons": reasons, "stats": stats, "raw_output_path": path, "returncode": proc.returncode}

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    result = run(args.seed)
    print(json.dumps(result, indent=2))
