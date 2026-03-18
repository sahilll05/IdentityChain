"""
Week 3-4 Testing Script
Validates blockchain integration, Merkle trees, and batching

Run with: python scripts/test_week3-4.py
"""

import sys
import json
import hashlib
import logging
from pathlib import Path

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Color codes for terminal output
GREEN = '\033[92m'
RED = '\033[91m'
YELLOW = '\033[93m'
BLUE = '\033[94m'
RESET = '\033[0m'


def print_header(text):
    """Print section header"""
    print(f"\n{BLUE}{'='*60}{RESET}")
    print(f"{BLUE}{text}{RESET}")
    print(f"{BLUE}{'='*60}{RESET}\n")


def print_success(text):
    """Print success message"""
    print(f"{GREEN}✓ {text}{RESET}")


def print_error(text):
    """Print error message"""
    print(f"{RED}✗ {text}{RESET}")


def print_info(text):
    """Print info message"""
    print(f"{YELLOW}→ {text}{RESET}")


def test_imports():
    """Test that all required imports work"""
    print_header("Testing Imports")
    
    try:
        from app.core.merkle import MerkleTree, batch_credentials, hash_credential_data
        print_success("Merkle tree module imported")
    except ImportError as e:
        print_error(f"Failed to import merkle module: {e}")
        return False
    
    try:
        from app.services.blockchain import BlockchainService
        print_success("Blockchain service imported")
    except ImportError as e:
        print_error(f"Failed to import blockchain service: {e}")
        return False
    
    try:
        from app.workers.batching_worker import (
            batch_and_anchor_credentials,
            check_blockchain_health,
        )
        print_success("Batching worker imported")
    except ImportError as e:
        print_error(f"Failed to import batching worker: {e}")
        return False
    
    return True


def test_merkle_tree():
    """Test Merkle tree functionality"""
    print_header("Testing Merkle Tree")
    
    from app.core.merkle import MerkleTree, hash_credential_data
    
    # Create test data
    cred_ids = [f"credential-{i:03d}" for i in range(10)]
    leaves = [hash_credential_data(cid) for cid in cred_ids]
    
    print_info(f"Creating Merkle tree with {len(leaves)} credentials")
    
    # Build tree
    tree = MerkleTree(leaves)
    root = tree.root
    
    if not root:
        print_error("Failed to create Merkle tree")
        return False
    
    print_success(f"Merkle tree created")
    print_info(f"Root: {root.hex()[:16]}...")
    print_info(f"Tree has {len(tree.tree)} levels")
    
    # Test proof generation
    print_info("Testing proof generation...")
    for i in range(min(3, len(leaves))):
        proof = tree.get_proof(i)
        
        if not proof:
            print_error(f"Failed to generate proof for leaf {i}")
            return False
        
        # Verify proof
        is_valid = tree.verify_proof(leaves[i], proof)
        if not is_valid:
            print_error(f"Proof verification failed for leaf {i}")
            return False
        
        print_success(f"Proof {i}: generated and verified")
    
    # Test proof with wrong leaf
    print_info("Testing invalid proof detection...")
    proof = tree.get_proof(0)
    wrong_leaf = hash_credential_data("wrong-credential")
    
    if tree.verify_proof(wrong_leaf, proof):
        print_error("Invalid proof was accepted!")
        return False
    
    print_success("Invalid proof correctly rejected")
    
    return True


def test_merkle_proof_format():
    """Test that Merkle proofs have correct format"""
    print_header("Testing Merkle Proof Format")
    
    from app.core.merkle import batch_credentials
    
    tree = batch_credentials(["cred-1", "cred-2", "cred-3"])
    proof = tree.get_proof(1)
    
    if not proof:
        print_error("Failed to generate proof")
        return False
    
    # Check required fields
    required_fields = ["leaf_index", "proof_path", "root"]
    for field in required_fields:
        if not hasattr(proof, field):
            print_error(f"Proof missing field: {field}")
            return False
        print_success(f"Proof has field: {field}")
    
    # Check proof can be serialized to dict
    proof_dict = proof.to_dict()
    if not all(f in proof_dict for f in ["leaf_index", "proof_path", "root"]):
        print_error("Proof dict missing required fields")
        return False
    
    print_success(f"Proof serializable: {json.dumps(proof_dict, indent=2)[:100]}...")
    
    return True


def test_blockchain_service():
    """Test blockchain service initialization"""
    print_header("Testing Blockchain Service")
    
    import os
    from app.services.blockchain import BlockchainService
    
    rpc_url = os.getenv("CELO_RPC", "https://alfajores-forno.celo-testnet.org")
    merkle_anchor = os.getenv("MERKLE_ANCHOR_CONTRACT")
    issuer_registry = os.getenv("ISSUER_REGISTRY_CONTRACT")
    
    if not merkle_anchor or not issuer_registry:
        print_error("Blockchain addresses not configured in environment")
        print_info("Set MERKLE_ANCHOR_CONTRACT and ISSUER_REGISTRY_CONTRACT in .env")
        return False
    
    try:
        service = BlockchainService(
            rpc_url=rpc_url,
            merkle_anchor_address=merkle_anchor,
            issuer_registry_address=issuer_registry,
        )
        print_success("BlockchainService initialized")
    except Exception as e:
        print_error(f"Failed to initialize BlockchainService: {e}")
        return False
    
    # Test connection
    try:
        is_connected = service.is_connected()
        if is_connected:
            print_success("Connected to blockchain")
        else:
            print_error("Not connected to blockchain")
            return False
    except Exception as e:
        print_error(f"Connection test failed: {e}")
        return False
    
    # Get network info
    try:
        network_info = service.get_network_info()
        print_success(f"Network info: {network_info['network']} (chain {network_info['chain_id']})")
        print_info(f"Latest block: {network_info['latest_block']}")
    except Exception as e:
        print_error(f"Failed to get network info: {e}")
        return False
    
    return True


def test_api_endpoints():
    """Test blockchain API endpoints"""
    print_header("Testing API Endpoints")
    
    import os
    import requests
    
    api_base = os.getenv("API_URL", "http://localhost:8000")
    blockchain_status_url = f"{api_base}/api/v1/blockchain/status"
    
    print_info(f"Testing {blockchain_status_url}")
    
    try:
        response = requests.get(blockchain_status_url, timeout=5)
        
        if response.status_code != 200:
            print_error(f"Status endpoint returned {response.status_code}")
            print_info(f"Response: {response.text[:200]}")
            return False
        
        data = response.json()
        print_success("Status endpoint working")
        print_info(f"Response: {json.dumps(data, indent=2)[:200]}...")
        
        # Check required fields
        required_fields = ["connected", "network"]
        for field in required_fields:
            if field not in data:
                print_error(f"Status response missing field: {field}")
                return False
            print_success(f"Status has field: {field}")
        
    except requests.exceptions.ConnectionError:
        print_error(f"Cannot connect to API at {api_base}")
        print_info("Make sure the API is running: docker-compose up")
        return False
    except requests.exceptions.Timeout:
        print_error("API request timed out")
        return False
    except Exception as e:
        print_error(f"API test failed: {e}")
        return False
    
    return True


def test_database_schema():
    """Test that database schema is updated"""
    print_header("Testing Database Schema")
    
    try:
        from sqlalchemy import inspect
        from app.models.credential import Credential, MerkleBatch
        from app.database import SessionLocal
        
        db = SessionLocal()
        
        # Check Credential table has merkle_proof column
        inspector = inspect(Credential)
        columns = [c.name for c in inspector.columns]
        
        required_columns = ["merkle_proof", "batch_id"]
        for col in required_columns:
            if col not in columns:
                print_error(f"Credential table missing column: {col}")
                db.close()
                return False
            print_success(f"Credential table has column: {col}")
        
        # Check MerkleBatch table exists
        try:
            inspector = inspect(MerkleBatch)
            print_success("MerkleBatch table exists")
        except Exception as e:
            print_error(f"MerkleBatch table missing: {e}")
            db.close()
            return False
        
        db.close()
        return True
    
    except Exception as e:
        print_error(f"Database schema test failed: {e}")
        return False


def run_all_tests(quick=False):
    """Run all tests"""
    print_header("Week 3-4 Integration Tests")
    
    tests = [
        ("Imports", test_imports),
        ("Merkle Tree", test_merkle_tree),
        ("Merkle Proof Format", test_merkle_proof_format),
        ("Blockchain Service", test_blockchain_service),
        ("Database Schema", test_database_schema),
    ]
    
    if not quick:
        tests.append(("API Endpoints", test_api_endpoints))
    
    results = {}
    for test_name, test_func in tests:
        try:
            results[test_name] = test_func()
        except Exception as e:
            print_error(f"Test {test_name} crashed: {e}")
            results[test_name] = False
    
    # Print summary
    print_header("Test Summary")
    
    passed = sum(1 for v in results.values() if v)
    total = len(results)
    
    for test_name, result in results.items():
        status = f"{GREEN}PASS{RESET}" if result else f"{RED}FAIL{RESET}"
        print(f"  {status} - {test_name}")
    
    print(f"\nTotal: {passed}/{total} tests passed")
    
    if passed == total:
        print(f"\n{GREEN}All tests passed! ✓{RESET}")
        return True
    else:
        print(f"\n{RED}{total - passed} test(s) failed{RESET}")
        return False


def main():
    """Main entry point"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Week 3-4 Integration Tests")
    parser.add_argument("--quick", "-q", action="store_true", help="Skip slow tests")
    args = parser.parse_args()
    
    success = run_all_tests(quick=args.quick)
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
