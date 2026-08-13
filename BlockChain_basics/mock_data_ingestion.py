import os
import json
import hashlib
import requests
from dotenv import load_dotenv
from web3 import Web3

load_dotenv()

# Environment Configuration
RPC_URL = os.getenv("SEPOLIA_RPC_URL")
PRIVATE_KEY = os.getenv("PRIVATE_KEY")
CONTRACT_ADDRESS = os.getenv("CONTRACT_ADDRESS")
PINATA_JWT = os.getenv("PINATA_JWT")

w3 = Web3(Web3.HTTPProvider(RPC_URL))
account = w3.eth.account.from_key(PRIVATE_KEY)

# Contract ABI Definition
CONTRACT_ABI_STRING = """[
    {
        "inputs": [],
        "stateMutability": "nonpayable",
        "type": "constructor"
    },
    {
        "anonymous": false,
        "inputs": [
            {
                "indexed": true,
                "internalType": "uint256",
                "name": "index",
                "type": "uint256"
            },
            {
                "indexed": false,
                "internalType": "string",
                "name": "hash",
                "type": "string"
            },
            {
                "indexed": true,
                "internalType": "address",
                "name": "researcher",
                "type": "address"
            },
            {
                "indexed": false,
                "internalType": "uint256",
                "name": "previousVersion",
                "type": "uint256"
            }
        ],
        "name": "DatasetStored",
        "type": "event"
    },
    {
        "inputs": [
            {
                "internalType": "string",
                "name": "_hash",
                "type": "string"
            },
            {
                "internalType": "uint256",
                "name": "_previousVersion",
                "type": "uint256"
            }
        ],
        "name": "storeDataset",
        "outputs": [
            {
                "internalType": "uint256",
                "name": "",
                "type": "uint256"
            }
        ],
        "stateMutability": "nonpayable",
        "type": "function"
    },
    {
        "inputs": [
            {
                "internalType": "uint256",
                "name": "",
                "type": "uint256"
            }
        ],
        "name": "datasets",
        "outputs": [
            {
                "internalType": "string",
                "name": "hash",
                "type": "string"
            },
            {
                "internalType": "address",
                "name": "researcher",
                "type": "address"
            },
            {
                "internalType": "uint256",
                "name": "timestamp",
                "type": "uint256"
            },
            {
                "internalType": "uint256",
                "name": "previousVersion",
                "type": "uint256"
            }
        ],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "inputs": [],
        "name": "getCount",
        "outputs": [
            {
                "internalType": "uint256",
                "name": "",
                "type": "uint256"
            }
        ],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "inputs": [
            {
                "internalType": "uint256",
                "name": "_index",
                "type": "uint256"
            }
        ],
        "name": "getDataset",
        "outputs": [
            {
                "internalType": "string",
                "name": "hash",
                "type": "string"
            },
            {
                "internalType": "address",
                "name": "researcher",
                "type": "address"
            },
            {
                "internalType": "uint256",
                "name": "timestamp",
                "type": "uint256"
            },
            {
                "internalType": "uint256",
                "name": "previousVersion",
                "type": "uint256"
            }
        ],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "inputs": [],
        "name": "owner",
        "outputs": [
            {
                "internalType": "address",
                "name": "",
                "type": "address"
            }
        ],
        "stateMutability": "view",
        "type": "function"
    }
] """

CONTRACT_ABI = json.loads(CONTRACT_ABI_STRING)


contract = w3.eth.contract(address=Web3.to_checksum_address(
    CONTRACT_ADDRESS), abi=CONTRACT_ABI)


def upload_dummy_to_ipfs(dummy_data: dict) -> str:
    """Uploads dummy JSON data to IPFS via Pinata API"""
    url = "https://uploads.pinata.cloud/v3/files"
    headers = {"Authorization": f"Bearer {PINATA_JWT}"}

    file_bytes = json.dumps(dummy_data, indent=2).encode("utf-8")
    files = {"file": ("mock_valuation.json", file_bytes, "application/json")}
    payload = {"network": "public"}

    response = requests.post(url, headers=headers,
                             files=files, data=payload, timeout=15)
    response.raise_for_status()

    cid = response.json()["data"]["cid"]
    print(f"✅ Uploaded to IPFS successfully!")
    print(f"📦 IPFS CID: {cid}")
    return cid


def compute_hash(data: dict) -> str:
    """Computes SHA-256 fingerprint for data integrity verification"""
    encoded = json.dumps(data, sort_keys=True).encode("utf-8")
    sha_hash = f"0x{hashlib.sha256(encoded).hexdigest()}"
    print(f"🔑 SHA-256 Hash: {sha_hash}")
    return sha_hash


def store_on_chain(report_hash: str):
    """Submits the SHA-256 hash to the Sepolia Smart Contract"""
    nonce = w3.eth.get_transaction_count(account.address)

    tx = contract.functions.storeDataset(report_hash, 0).build_transaction({
        'from': account.address,
        'nonce': nonce,
        'gas': 150000,
        'gasPrice': w3.eth.gas_price
    })

    signed_tx = w3.eth.account.sign_transaction(tx, private_key=PRIVATE_KEY)
    tx_hash = w3.eth.send_raw_transaction(signed_tx.raw_transaction)
    print(f"⏳ Submitting transaction to Sepolia... Tx Hash: {tx_hash.hex()}")

    receipt = w3.eth.wait_for_transaction_receipt(tx_hash)
    print(f"🎉 Confirmed in Block #{receipt['blockNumber']}!")
    return tx_hash.hex()


if __name__ == "__main__":
    # Sample Dummy Valuation Report
    dummy_valuation_report = {
        "property_id": "PROP-DEMO-101",
        "address": "123 Innovation Way, Tech Park",
        "area_sqft": 1850,
        "estimated_value_usd": 625000,
        "valuation_date": "2026-08-11",
        "model_version": "v2.1-hybrid-avm",
        "confidence_score": 0.94,
        "inspector_notes": "Sample test record for IPFS provenance tracking."
    }

    print("--- Running Mock Data Upload to IPFS & Blockchain ---")
    cid = upload_dummy_to_ipfs(dummy_valuation_report)
    data_hash = compute_hash(dummy_valuation_report)
    tx_hash = store_on_chain(data_hash)

    print("\n--- Summary ---")
    print(f"Copy this CID for viewing: \"{cid}\"")
