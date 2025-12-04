import sys
import requests

BASE_URL = "http://localhost:8000"

def main() -> int:
    try:
        resp = requests.get(f"{BASE_URL}/ui", timeout=5)
    except requests.RequestException as exc:
        print(f"[UI] FAILED: unable to reach /ui: {exc}")
        return 1

    if resp.status_code != 200 or "Sentinel Gateway Demo" not in resp.text:
        print(f"[UI] FAILED: unexpected status or body (status={resp.status_code})")
        return 1

    print("[UI] OK: /ui is reachable and looks correct")
    return 0

if __name__ == "__main__":
    sys.exit(main())
