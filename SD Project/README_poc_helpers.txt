
Cybersecurity Game Simulator - PoC helpers
----------------------------------------

Files added:
- poc_terminal.py        : core terminal PoC (already created)
- grade_scenario.py      : headless grader; runs poc_terminal.py and prints JSON result
- poc_server.py          : tiny Flask wrapper to run PoC via HTTP (for local demos)
- poc_logs.sqlite        : created after running PoC (log DB)

Quick usage (local machine):
1) Ensure poc_terminal.py and these files are in the same folder.
2) Run headless grade:
   python grade_scenario.py --seed 42
   -> prints JSON with score and paths to raw log file.

3) Run Flask demo (optional):
   pip install Flask
   python poc_server.py
   Open: http://127.0.0.1:5000/run?seed=42

Notes:
- These helpers call poc_terminal.py as a subprocess to avoid import/refactor issues.
- The grade_scenario output includes raw_output_path where the captured stdout/stderr are saved.
- Use different seeds to produce deterministic but varied scenarios.
