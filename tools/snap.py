#!/usr/bin/env python3
"""Tiny WebDriver helper for headless Firefox screenshots.

Usage: python3 tools/snap.py OUT.png URL [WAIT_SECONDS] [WIDTH] [HEIGHT]
"""
import base64
import json
import subprocess
import sys
import time

import requests

GECKO = "/tmp/geckodriver"
PORT = 4455
BASE = f"http://127.0.0.1:{PORT}"


class Firefox:
    def __init__(self, width=1280, height=800):
        self.proc = subprocess.Popen(
            [GECKO, "--port", str(PORT), "--host", "127.0.0.1"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        for _ in range(50):
            try:
                requests.get(BASE + "/status", timeout=1)
                break
            except Exception:
                time.sleep(0.1)
        caps = {
            "capabilities": {
                "alwaysMatch": {
                    "browserName": "firefox",
                    "moz:firefoxOptions": {
                        "args": ["-headless"],
                        "prefs": {
                            "dom.max_script_run_time": 0,
                            "browser.cache.disk.enable": True,
                            "media.autoplay.default": 5,
                        },
                    },
                }
            }
        }
        r = requests.post(BASE + "/session", json=caps, timeout=60)
        r.raise_for_status()
        self.sid = r.json()["value"]["sessionId"]
        self.resize(width, height)

    def resize(self, width, height):
        requests.post(
            f"{BASE}/session/{self.sid}/window/rect",
            json={"width": width, "height": height, "x": 0, "y": 0},
            timeout=10,
        )

    def goto(self, url, timeout=60):
        r = requests.post(
            f"{BASE}/session/{self.sid}/url", json={"url": url}, timeout=timeout
        )
        return r.status_code == 200

    def js(self, script, *args):
        r = requests.post(
            f"{BASE}/session/{self.sid}/execute/sync",
            json={"script": script, "args": list(args)},
            timeout=30,
        )
        return r.json().get("value")

    def shot(self, path):
        r = requests.get(f"{BASE}/session/{self.sid}/screenshot", timeout=60)
        r.raise_for_status()
        with open(path, "wb") as f:
            f.write(base64.b64decode(r.json()["value"]))

    def close(self):
        try:
            requests.delete(f"{BASE}/session/{self.sid}", timeout=10)
        except Exception:
            pass
        try:
            self.proc.terminate()
            self.proc.wait(timeout=5)
        except Exception:
            pass


def main():
    out = sys.argv[1]
    url = sys.argv[2]
    wait = float(sys.argv[3]) if len(sys.argv) > 3 else 6.0
    w = int(sys.argv[4]) if len(sys.argv) > 4 else 1280
    h = int(sys.argv[5]) if len(sys.argv) > 5 else 800
    ff = Firefox(w, h)
    try:
        ff.goto(url)
        time.sleep(wait)
        ff.shot(out)
        print("saved", out)
    finally:
        ff.close()


if __name__ == "__main__":
    main()
