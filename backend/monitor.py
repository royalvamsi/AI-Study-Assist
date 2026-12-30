"""Run outside the application host. Send only state changes to an HTTPS webhook."""

import os
import time

import httpx


class Monitor:
    def __init__(self):
        self.failures = 0
        self.alerted = False

    def poll(self, client, probe, webhook):
        try:
            response = client.get(probe)
            ok = response.status_code == 200 and response.json().get("status") == "ok"
        except (httpx.HTTPError, ValueError, AttributeError):
            ok = False
        self.failures = 0 if ok else self.failures + 1
        if self.alerted == ok and (ok or self.failures >= 3):
            state = "recovered" if ok else "degraded"
            try:
                client.post(
                    webhook, json={"text": f"AI Study Assist {state}"}
                ).raise_for_status()
            except httpx.HTTPError:
                print("Alert delivery failed. Retrying on next check.", flush=True)
                return
            self.alerted = not ok


if __name__ == "__main__":
    target = os.environ["STATUS_URL"]
    hook = os.environ["ALERT_WEBHOOK"]
    if not all(url.startswith("https://") for url in (target, hook)):
        raise SystemExit("Both endpoints must use HTTPS.")
    monitor = Monitor()
    with httpx.Client(timeout=8) as session:
        while True:
            monitor.poll(session, target, hook)
            time.sleep(30)
