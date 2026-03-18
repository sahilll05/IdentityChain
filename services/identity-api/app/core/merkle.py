"""
Merkle Tree Implementation for Credential Batching
"""

import hashlib
from typing import List, Optional
from dataclasses import dataclass


@dataclass
class MerkleProof:
    """Represents a Merkle proof for a leaf"""
    leaf_index: int
    proof_path: List[bytes]
    root: bytes
    
    def to_dict(self):
        """Convert to dictionary for JSON serialization"""
        return {
            "leaf_index": self.leaf_index,
            "proof_path": [p.hex() for p in self.proof_path],
            "root": self.root.hex(),
        }


class MerkleTree:
    """
    Binary Merkle Tree implementation for credential batching.
    
    Used to create a compact proof that multiple credentials belong to a batch.
    Each credential is hashed and included as a leaf in the tree.
    The root can be anchored to blockchain.
    Any credential's membership is provable with O(log n) proof size.
    """
    
    def __init__(self, leaves: List[bytes] = None):
        """
        Initialize a Merkle tree.
        
        Args:
            leaves: List of leaf hashes. If None, creates empty tree.
        """
        self.leaves = leaves if leaves else []
        self.tree: List[List[bytes]] = []
        
        if self.leaves:
            self._build_tree()
    
    def _build_tree(self):
        """Build the complete Merkle tree from leaves"""
        if not self.leaves:
            self.tree = []
            return
        
        # Start with leaves as first level
        current_level = self.leaves.copy()
        self.tree = [current_level]
        
        # Build up to root
        while len(current_level) > 1:
            next_level = []
            
            # Hash pairs of nodes
            for i in range(0, len(current_level), 2):
                left = current_level[i]
                
                # If odd number of nodes, duplicate the last one
                right = current_level[i + 1] if i + 1 < len(current_level) else left
                
                # Hash the pair
                parent = hashlib.sha256(left + right).digest()
                next_level.append(parent)
            
            self.tree.append(next_level)
            current_level = next_level
    
    @property
    def root(self) -> Optional[bytes]:
        """Get the root hash of the tree"""
        if not self.tree:
            return None
        return self.tree[-1][0] if self.tree[-1] else None
    
    @property
    def root_hex(self) -> Optional[str]:
        """Get the root hash as hex string"""
        r = self.root
        return r.hex() if r else None
    
    def get_proof(self, leaf_index: int) -> Optional[MerkleProof]:
        """
        Get Merkle proof for a leaf at the given index.
        
        Args:
            leaf_index: Index of the leaf
            
        Returns:
            MerkleProof with path from leaf to root
        """
        if leaf_index >= len(self.leaves) or leaf_index < 0:
            return None
        
        if not self.tree:
            return None
        
        proof_path = []
        current_index = leaf_index
        
        # Traverse from leaf level to root, collecting sibling hashes
        for level_idx in range(len(self.tree) - 1):
            level = self.tree[level_idx]
            
            # Find sibling
            is_left = current_index % 2 == 0
            sibling_index = current_index + 1 if is_left else current_index - 1
            
            if sibling_index < len(level):
                proof_path.append(level[sibling_index])
            
            # Move up to next level
            current_index = current_index // 2
        
        return MerkleProof(
            leaf_index=leaf_index,
            proof_path=proof_path,
            root=self.root,
        )
    
    def verify_proof(self, leaf: bytes, proof: MerkleProof) -> bool:
        """
        Verify a Merkle proof.
        
        Args:
            leaf: The original leaf value
            proof: The Merkle proof
            
        Returns:
            True if proof is valid
        """
        if not proof or not proof.root:
            return False
        
        # Recompute path
        current = leaf
        current_index = proof.leaf_index
        
        for sibling in proof.proof_path:
            is_left = current_index % 2 == 0
            
            if is_left:
                current = hashlib.sha256(current + sibling).digest()
            else:
                current = hashlib.sha256(sibling + current).digest()
            
            current_index = current_index // 2
        
        return current == proof.root
    
    def add_leaf(self, leaf: bytes) -> int:
        """
        Add a leaf and rebuild tree.
        
        Args:
            leaf: The leaf hash to add
            
        Returns:
            Index of the new leaf
        """
        index = len(self.leaves)
        self.leaves.append(leaf)
        self._build_tree()
        return index
    
    def get_leaves_hex(self) -> List[str]:
        """Get all leaves as hex strings"""
        return [leaf.hex() for leaf in self.leaves]


def hash_credential_data(data: str) -> bytes:
    """Hash credential data for Merkle tree"""
    return hashlib.sha256(data.encode()).digest()


def batch_credentials(credential_ids: List[str]) -> MerkleTree:
    """
    Create a Merkle tree from credential IDs.
    
    Args:
        credential_ids: List of credential UUIDs
        
    Returns:
        Merkle tree with credentials as leaves
    """
    leaves = [hash_credential_data(cred_id) for cred_id in credential_ids]
    return MerkleTree(leaves)
