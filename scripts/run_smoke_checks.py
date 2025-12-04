import sys
import requests
import os

BASE_URL = "http://localhost:8000"

def run_checks():
    print(f"Running Sentinel Gateway smoke checks against {BASE_URL}...\n")
    all_passed = True
    
    # 1. Check /health
    try:
        resp = requests.get(f"{BASE_URL}/health")
        if resp.status_code == 200 and resp.json().get("status") == "ok":
            print("✅ HEALTH: OK")
        else:
            print(f"❌ HEALTH: FAILED (Status: {resp.status_code}, Body: {resp.text})")
            all_passed = False
    except Exception as e:
        print(f"❌ HEALTH: FAILED (Connection error: {e})")
        all_passed = False

    # 2. Check /chat OK path
    try:
        payload = {"message": "Smoke test message", "tenant_id": "smoke-tenant"}
        resp = requests.post(f"{BASE_URL}/chat", json=payload)
        if resp.status_code == 200:
            data = resp.json()
            if "reply" in data and data.get("tenant_id") == "smoke-tenant":
                print("✅ CHAT: OK")
            else:
                print(f"❌ CHAT: FAILED (Invalid response structure: {data})")
                all_passed = False
        else:
            print(f"❌ CHAT: FAILED (Status: {resp.status_code}, Body: {resp.text})")
            all_passed = False
    except Exception as e:
        print(f"❌ CHAT: FAILED (Connection error: {e})")
        all_passed = False

    # 3. Check /chat validation error
    try:
        # Missing message
        payload = {"tenant_id": "smoke-tenant"}
        resp = requests.post(f"{BASE_URL}/chat", json=payload)
        if resp.status_code in [400, 422]:
            print("✅ CHAT VALIDATION: OK")
        else:
            print(f"❌ CHAT VALIDATION: FAILED (Expected 4xx, got {resp.status_code})")
            all_passed = False
    except Exception as e:
        print(f"❌ CHAT VALIDATION: FAILED (Connection error: {e})")
        all_passed = False

    # 4. Optional Datadog Sanity
    dd_service = os.getenv("DD_SERVICE")
    if not dd_service:
        print("⚠️  WARNING: DD_SERVICE env var not set (local check only)")
    
    if all_passed:
        print("\nAll smoke checks passed ✅")
        return True
    else:
        print("\nSome checks failed ❌")
        return False

if __name__ == "__main__":
    success = run_checks()
    sys.exit(0 if success else 1)
