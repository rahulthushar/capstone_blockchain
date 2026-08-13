import os
import json
import hashlib
import requests
from dotenv import load_dotenv
from web3 import Web3

load_dotenv()

# Setup Configurations from Environment Variables
RPC_URL = os.getenv("SEPOLIA_RPC_URL")
PRIVATE_KEY = os.getenv("PRIVATE_KEY")
CONTRACT_ADDRESS = os.getenv("CONTRACT_ADDRESS")
PINATA_JWT = os.getenv("PINATA_JWT")

w3 = Web3(Web3.HTTPProvider(RPC_URL))
account = w3.eth.account.from_key(PRIVATE_KEY)

# Smart Contract ABI

# Paste your copied Remix ABI directly inside the triple quotes ''' '''
CONTRACT_ABI_STRING = '''
[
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
]
'''

# Convert the JSON string into a Python list
CONTRACT_ABI = json.loads(CONTRACT_ABI_STRING)

# Create the contract instance
contract = w3.eth.contract(
    address=Web3.to_checksum_address(CONTRACT_ADDRESS),
    abi=CONTRACT_ABI
)


def upload_to_ipfs(report_data: dict) -> str:
    """Uploads AI valuation JSON report to IPFS via Pinata API"""
    url = "https://uploads.pinata.cloud/v3/files"
    headers = {"Authorization": f"Bearer {PINATA_JWT}"}

    file_bytes = json.dumps(report_data).encode("utf-8")
    files = {"file": ("valuation_report.json", file_bytes, "application/json")}
    payload = {"network": "public"}

    response = requests.post(url, headers=headers, files=files, data=payload)
    response.raise_for_status()
    cid = response.json()["data"]["cid"]
    print(f"✅ Uploaded Report to IPFS. CID: {cid}")
    return cid


def generate_sha256(report_data: dict) -> str:
    """Creates cryptographic SHA-256 fingerprint of the report"""
    encoded_data = json.dumps(report_data, sort_keys=True).encode("utf-8")
    sha_hash = hashlib.sha256(encoded_data).hexdigest()
    print(f"🔑 Generated SHA-256 Hash: 0x{sha_hash}")
    return f"0x{sha_hash}"


def submit_to_blockchain(hash_str: str, prev_version: int = 0):
    """Submits SHA-256 hash to Sepolia Smart Contract via Web3.py"""
    nonce = w3.eth.get_transaction_count(account.address)

    tx = contract.functions.storeDataset(hash_str, prev_version).build_transaction({
        'from': account.address,
        'nonce': nonce,
        'gas': 150000,
        'gasPrice': w3.eth.gas_price
    })

    signed_tx = w3.eth.account.sign_transaction(tx, private_key=PRIVATE_KEY)
    tx_hash = w3.eth.send_raw_transaction(signed_tx.raw_transaction)
    print(f"⏳ Submitting transaction to Sepolia... Tx Hash: {tx_hash.hex()}")

    receipt = w3.eth.wait_for_transaction_receipt(tx_hash)
    print(f"🎉 Transaction Confirmed in Block #{receipt['blockNumber']}!")
    return receipt, tx_hash.hex()


if __name__ == "__main__":
    # Example JSON Output from AI Model
    ai_valuation_output = {
        "propertyId": "PROP-2026-XYZ",
        "estimatedPrice": 475000,
        "confidenceScore": 92,
        "aiModelVersion": "v3.2-multimodal",
        "timestamp": 1713398400
    }

    print("\n--- Running Oracle Bridge Pipeline ---")
    ipfs_cid = upload_to_ipfs(ai_valuation_output)
    report_hash = generate_sha256(ai_valuation_output)
    receipt, tx_hash = submit_to_blockchain(report_hash, prev_version=0)
