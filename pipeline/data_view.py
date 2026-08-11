import json
import hashlib
import requests


def fetch_and_view_ipfs_data(cid: str):
    """Retrieves and prints JSON content stored on IPFS using public gateways"""
    print(f"🔍 Fetching content for CID: {cid} ...\n")

    # List of public IPFS gateways for fallback reliability
    gateways = [
        f"https://gateway.pinata.cloud/ipfs/{cid}",
        f"https://ipfs.io/ipfs/{cid}",
        f"https://cloudflare-ipfs.com/ipfs/{cid}"
    ]

    data = None
    successful_gateway = None

    for gateway in gateways:
        try:
            response = requests.get(gateway, timeout=10)
            if response.status_code == 200:
                data = response.json()
                successful_gateway = gateway
                break
        except Exception:
            continue

    if not data:
        print("❌ Failed to retrieve file from IPFS gateways. Ensure the CID is valid.")
        return

    print(f"✅ Successfully fetched data from: {successful_gateway}\n")
    print("--- Stored IPFS JSON Content ---")
    print(json.dumps(data, indent=4))

    # Calculate hash to verify local integrity
    encoded_bytes = json.dumps(data, sort_keys=True).encode("utf-8")
    local_hash = f"0x{hashlib.sha256(encoded_bytes).hexdigest()}"

    print("\n--- Verification Info ---")
    print(f"Re-computed SHA-256 Hash: {local_hash}")


if __name__ == "__main__":
    # Replace this string with the CID output from mock_upload.py
    TARGET_IPFS_CID = "bafkreib25xwcuulbofafb6ql6fkmvcb3vgxmrgc422cvjzsoaayrmyfidi"

    fetch_and_view_ipfs_data(TARGET_IPFS_CID)
