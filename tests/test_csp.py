"""The Content-Security-Policy in site/_headers must match the inline scripts of every page."""
import os, subprocess, sys
root = os.path.join(os.path.dirname(__file__), "..")
r = subprocess.run([sys.executable, os.path.join(root, "tools", "csp.py"), os.path.join(root, "site"), "--check"], capture_output=True, text=True)
print(r.stdout.strip())
print("1/1 checks passed" if r.returncode == 0 else "FAIL content security policy out of date")
sys.exit(r.returncode)
