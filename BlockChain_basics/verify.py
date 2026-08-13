import os
import json
import hashlib
import requests
from dotenv import load_dotenv
from web3 import Web3

load_dotenv()

RPC_URL = os.getenv("SEPOLIA_RPC_URL")
CONTRACT_ADDRESS = os.getenv("CONTRACT_ADDRESS")

w3 = Web3(Web3.HTTPProvider(RPC_URL))

# Ensure address checksum
checksum_address = Web3.to_checksum_address(CONTRACT_ADDRESS)

# Check if contract code actually exists at address
code = w3.eth.get_code(checksum_address)
if code == b'' or code == '0x':
    print(f"❌ ERROR: No smart contract code found at {checksum_address}.")
    print("Check your .env file to ensure CONTRACT_ADDRESS is correct.")
    exit(1)

# Include your ABI list here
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

contract = w3.eth.contract(address=checksum_address, abi=CONTRACT_ABI)


def verify_record(index: int, ipfs_cid: str):
    # 1. Check total count first to avoid index-out-of-bounds
    total_records = contract.functions.getCount().call()
    print(f"Total On-Chain Records Found: {total_records}")

    if total_records == 0:
        print("⚠️ No datasets stored in contract yet!")
        print("Run `python oracle_bridge.py` first to submit a valuation.")
        return

    if index >= total_records:
        print(
            f"❌ Index {index} is out of bounds. Valid indexes are 0 to {total_records - 1}.")
        return

    # 2. Retrieve record safely
    dataset = contract.functions.getDataset(index).call()
    on_chain_hash = dataset[0]
    oracle_address = dataset[1]

    print(f"\n--- Verifying On-Chain Record #{index} ---")
    print(f"On-Chain Hash:     {on_chain_hash}")
    print(f"Submitted By:      {oracle_address}")

    # 3. Retrieve report from IPFS gateway
    ipfs_url = f"https://gateway.pinata.cloud/ipfs/{ipfs_cid}"
    report_data = requests.get(ipfs_url).json()

    # 4. Compute local SHA-256 hash
    local_hash = f"0x{hashlib.sha256(json.dumps(report_data, sort_keys=True).encode('utf-8')).hexdigest()}"
    print(f"Re-computed Hash:  {local_hash}")

    # 5. Verify match
    if on_chain_hash == local_hash:
        print("\n✅ MATCH CONFIRMED: Valuation report is authentic & unmodified!")
    else:
        print("\n❌ VERIFICATION FAILED: Hashes do not match! Data has been altered.")


if __name__ == "__main__":
    INDEX_TO_VERIFY = 0
    IPFS_CID_TO_VERIFY = "bafkreihhfrwhzhnv2bhzja3nkyrigy6hf3hhiehftvmja3anm2qxhg33ly"
    verify_record(INDEX_TO_VERIFY, IPFS_CID_TO_VERIFY)
