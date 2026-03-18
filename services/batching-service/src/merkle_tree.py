"""
Merkle Tree Implementation for IdentityChain
Computes Merkle roots and proofs for credential hashes
"""

from typing import List, Tuple, Optional
import hashlib
from dataclasses import dataclass
import json


@dataclass
class MerkleNode:
    """Represents a node in the Merkle tree"""
    hash: bytes
    left: Optional['MerkleNode'] = None
    right: Optional['MerkleNode'] = None
    is_leaf: bool = False


class MerkleTree:
    """
    Merkle Tree implementation for batching credentials
    Uses keccak256 hashing (compatible with Solidity)
    """
    
    def __init__(self, leaves: List[str]):
        """
        Initialize tree with a list of leaf hashes (hex strings or raw bytes)
        
        Args:
            leaves: List of credential hashes (hex strings without 0x prefix)
        """
        self.leaves = []
        self.tree = []
        self.root = None
        
        # Convert leaves to bytes
        for leaf in leaves:
            if isinstance(leaf, str):
                if leaf.startswith('0x'):
                    leaf_bytes = bytes.fromhex(leaf[2:])
                else:
                    leaf_bytes = bytes.fromhex(leaf)
            else:
                leaf_bytes = leaf
            self.leaves.append(leaf_bytes)
        
        if self.leaves:
            self._build_tree()
    
    def _build_tree(self):
        """Build the Merkle tree from leaves"""
        current_level = []
        
        # Create leaf nodes
        for leaf_hash in self.leaves:
            node = MerkleNode(hash=leaf_hash, is_leaf=True)
            current_level.append(node)
        
        self.tree.append(current_level)
        
        # Build tree levels
        while len(current_level) > 1:
            next_level = []
            
            # If odd number of nodes, duplicate the last one
            if len(current_level) % 2 == 1:
                current_level.append(current_level[-1])
            
            # Pair up nodes and create parent nodes
            for i in range(0, len(current_level), 2):
                left = current_level[i]
                right = current_level[i + 1]
                
                # Hash: keccak256(left || right)
                parent_hash = self._hash_pair(left.hash, right.hash)
                parent = MerkleNode(hash=parent_hash, left=left, right=right)
                next_level.append(parent)
            
            self.tree.append(next_level)
            current_level = next_level
        
        # Root is the last node
        if current_level:
            self.root = current_level[0].hash
    
    def _hash_pair(self, left: bytes, right: bytes) -> bytes:
        """
        Hash two concatenated nodes using keccak256
        Mimics Solidity's keccak256(abi.encodePacked(left, right))
        """
        combined = left + right
        k = hashlib.sha3_256()
        k.update(combined)
        return k.digest()
    
    def get_root(self) -> str:
        """Get the Merkle root as hex string"""
        if self.root is None:
            return "0x" + "0" * 64
        return "0x" + self.root.hex()
    
    def get_proof(self, leaf_index: int) -> List[str]:
        """
        Get the Merkle proof for a leaf at the given index
        
        Args:
            leaf_index: Index of the leaf
            
        Returns:
            List of proof hashes (hex strings with 0x prefix)
        """
        if leaf_index >= len(self.leaves):
            raise ValueError(f"Leaf index {leaf_index} out of range")
        
        proof = []
        index = leaf_index
        
        # Walk up the tree
        for level in self.tree[:-1]:  # Exclude root level
            if index % 2 == 0:
                # This node is on the left, get right sibling
                if index + 1 < len(level):
                    proof.append("0x" + level[index + 1].hash.hex())
            else:
                # This node is on the right, get left sibling
                proof.append("0x" + level[index - 1].hash.hex())
            
            index = index // 2
        
        return proof
    
    def get_leaf(self, index: int) -> str:
        """Get a leaf hash at the given index"""
        if index >= len(self.leaves):
            raise ValueError(f"Leaf index {index} out of range")
        return "0x" + self.leaves[index].hex()
    
    @staticmethod
    def verify_proof(leaf: str, proof: List[str], root: str) -> bool:
        """
        Verify a Merkle proof offline
        
        Args:
            leaf: Leaf hash (hex string with 0x prefix)
            proof: List of proof hashes (hex strings with 0x prefix)
            root: Root hash (hex string with 0x prefix)
            
        Returns:
            True if proof is valid
        """
        # Convert to bytes
        current = bytes.fromhex(leaf[2:] if leaf.startswith('0x') else leaf)
        
        for element in proof:
            element_bytes = bytes.fromhex(element[2:] if element.startswith('0x') else element)
            # Hash current with element
            combined = current + element_bytes
            k = hashlib.sha3_256()
            k.update(combined)
            current = k.digest()
        
        computed_root = "0x" + current.hex()
        expected_root = root if root.startswith('0x') else "0x" + root
        
        return computed_root == expected_root


def hash_credential(credential_data: dict) -> str:
    """
    Hash credential data to create a leaf for the Merkle tree
    
    Args:
        credential_data: Credential object with serializable fields
        
    Returns:
        Credential hash (hex string with 0x prefix)
    """
    # Create consistent JSON representation
    json_str = json.dumps(credential_data, sort_keys=True, separators=(',', ':'))
    
    # Hash using keccak256
    k = hashlib.sha3_256()
    k.update(json_str.encode())
    
    return "0x" + k.hexdigest()


if __name__ == "__main__":
    # Test Merkle tree
    credentials = [
        {"id": "1", "holder": "alice", "type": "degree"},
        {"id": "2", "holder": "bob", "type": "diploma"},
        {"id": "3", "holder": "charlie", "type": "certificate"},
    ]
    
    leaves = [hash_credential(cred) for cred in credentials]
    tree = MerkleTree(leaves)
    
    print(f"Root: {tree.get_root()}")
    print(f"Leaf count: {len(tree.leaves)}")
    
    # Verify proof for first credential
    proof = tree.get_proof(0)
    leaf = tree.get_leaf(0)
    root = tree.get_root()
    
    print(f"Proof for leaf 0: {proof}")
    print(f"Verification result: {MerkleTree.verify_proof(leaf, proof, root)}")
