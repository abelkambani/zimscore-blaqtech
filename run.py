#!/usr/bin/env python3
"""
BlaqTech ZimScore — One-click launcher
Usage: python run.py
"""
import subprocess, sys, os, time, webbrowser, threading

def check_dep(pkg):
    try:
        __import__(pkg)
        return True
    except ImportError:
        return False

def install(pkg):
    subprocess.check_call([sys.executable, "-m", "pip", "install", pkg, "--break-system-packages", "-q"])

print("\n" + "="*55)
print("  BlaqTech ZimScore  |  2026")
print("  Zimbabwe AI-Powered SME Credit Platform")
print("="*55)

# Check Flask
if not check_dep("flask"):
    print("  Installing Flask...")
    install("flask")
    print("  Flask installed.")

print("  Starting server at http://127.0.0.1:5000 ...")
print("  Press Ctrl+C to stop\n")

# Auto-open browser after 1.5s
def open_browser():
    time.sleep(1.5)
    try:
        webbrowser.open("http://127.0.0.1:5000")
    except:
        pass

threading.Thread(target=open_browser, daemon=True).start()

# Run app
os.chdir(os.path.dirname(os.path.abspath(__file__)))
from app import app
app.run(debug=False, host="127.0.0.1", port=5000)
