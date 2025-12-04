import argparse
import requests
import sys
import os
import time

GATEWAY_URL = "http://localhost:8000"
REMEDIATOR_URL = "http://localhost:8100"

def check_health():
    # Gateway
    try:
        resp = requests.get(f"{GATEWAY_URL}/health")
        if resp.status_code != 200:
            print(f"❌ GATEWAY HEALTH FAILED: {resp.status_code}")
            return False
    except Exception as e:
        print(f"❌ GATEWAY HEALTH FAILED: {e}")
        return False

    # Remediator
    try:
        resp = requests.get(f"{REMEDIATOR_URL}/health")
        if resp.status_code != 200:
            print(f"❌ REMEDIATOR HEALTH FAILED: {resp.status_code}")
            return False
    except Exception as e:
        print(f"❌ REMEDIATOR HEALTH FAILED: {e}")
        return False
        
    print("✅ Health Checks: OK")
    return True

def run_e2e(mode, tenant, recover):
    print(f"Running Sentinel E2E Check (Mode: {mode}, Tenant: {tenant})...")
    
    if mode == "real":
        if os.getenv("USE_MOCK_LLM", "true").lower() == "true":
            print("⚠️  WARNING: Running in REAL mode but USE_MOCK_LLM is true!")
        if not os.getenv("GCP_PROJECT_ID"):
            print("⚠️  WARNING: GCP_PROJECT_ID not set for REAL mode.")

    # Step 1: Baseline Chat
    print(f"\nStep 1: Baseline Chat for {tenant}...")
    try:
        resp = requests.post(f"{GATEWAY_URL}/chat", json={"message": "E2E Test", "tenant_id": tenant})
        if resp.status_code == 200:
            data = resp.json()
            if "reply" in data:
                print("✅ STEP 1: BASELINE CHAT ... OK")
            else:
                print(f"❌ STEP 1: FAILED (Missing reply: {data})")
                return False
        else:
            print(f"❌ STEP 1: FAILED (Status: {resp.status_code}, Body: {resp.text})")
            return False
    except Exception as e:
        print(f"❌ STEP 1: FAILED (Connection error: {e})")
        return False

    # Step 2: Trigger Remediation
    print(f"\nStep 2: Trigger Remediation (cost_spike) for {tenant}...")
    try:
        resp = requests.post(f"{REMEDIATOR_URL}/simulate-remediation", 
                             json={"tenant_id": tenant, "scenario": "cost_spike"})
        if resp.status_code == 200:
            data = resp.json()
            if data.get("status") == "remediation_applied":
                print("✅ STEP 2: REMEDIATION ... OK")
            else:
                print(f"❌ STEP 2: FAILED (Unexpected status: {data})")
                return False
        else:
            print(f"❌ STEP 2: FAILED (Status: {resp.status_code}, Body: {resp.text})")
            return False
    except Exception as e:
        print(f"❌ STEP 2: FAILED (Connection error: {e})")
        return False

    # Step 3: Chat After Remediation (Should be Blocked)
    print(f"\nStep 3: Chat After Remediation for {tenant}...")
    try:
        resp = requests.post(f"{GATEWAY_URL}/chat", json={"message": "E2E Test Blocked", "tenant_id": tenant})
        if resp.status_code == 403:
            if "suspended" in resp.text.lower():
                print("✅ STEP 3: CHAT BLOCKED ... OK")
            else:
                print(f"❌ STEP 3: FAILED (403 but unexpected message: {resp.text})")
                return False
        else:
            print(f"❌ STEP 3: FAILED (Expected 403, got {resp.status_code})")
            return False
    except Exception as e:
        print(f"❌ STEP 3: FAILED (Connection error: {e})")
        return False

    # Step 4: Recovery (Optional)
    if recover:
        print(f"\nStep 4: Recovery for {tenant} (Not Implemented in Remediator yet)...")
        # Placeholder for future implementation
        print("⚠️  Recovery scenario not yet available in Remediator.")

    print("\n✅ All E2E checks passed")
    return True

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Sentinel E2E Check")
    parser.add_argument("--mode", choices=["mock", "real"], default="mock", help="Execution mode")
    parser.add_argument("--tenant", default="tenant-e2e", help="Tenant ID to use")
    parser.add_argument("--recover", action="store_true", help="Attempt recovery (optional)")
    
    args = parser.parse_args()
    
    if not check_health():
        sys.exit(1)
        
    success = run_e2e(args.mode, args.tenant, args.recover)
    sys.exit(0 if success else 1)
