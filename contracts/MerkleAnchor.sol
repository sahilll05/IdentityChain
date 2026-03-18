// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "@openzeppelin/contracts/access/Ownable.sol";
import "@openzeppelin/contracts/security/ReentrancyGuard.sol";

/**
 * @title MerkleAnchor
 * @dev Anchors Merkle roots of credential batches to Celo blockchain
 * Allows batch verification of multiple credentials with a single on-chain proof
 * Supports Merkle proof verification for selective disclosure
 */
contract MerkleAnchor is Ownable, ReentrancyGuard {
    // Maximum batch size for gas optimization
    uint256 public constant MAX_BATCH_SIZE = 1000;

    // Merkle root → batch info
    struct Batch {
        bytes32 merkleRoot;
        address issuer;
        uint256 credentialCount;
        uint256 timestamp;
        string batchId;
        bool revoked;
    }

    // Storage
    mapping(bytes32 => Batch) public batches;
    bytes32[] public batchRoots;
    mapping(bytes32 => bool) public rootExists;
    
    // Trusted issuers registry address
    address public issuerRegistry;

    // Events
    event BatchAnchored(
        bytes32 indexed merkleRoot,
        address indexed issuer,
        uint256 credentialCount,
        string batchId,
        uint256 timestamp
    );

    event BatchRevoked(bytes32 indexed merkleRoot, uint256 timestamp);

    event IssuerRegistryUpdated(address indexed newRegistry);
    
    event RootVerified(bytes32 indexed root, bool valid);

    
    event RootVerified(bytes32 indexed root, bool valid);

    /**
     * @dev Constructor
     */
    constructor() {
        // Owner is set by Ownable
    }

    /**
     * @dev Anchor a batch of credentials to the blockchain
     * 
     * @param _merkleRoot The Merkle root hash of the batch
     * @param _credentialCount Number of credentials in the batch
     * @param _batchId Database reference ID for the batch
     * @return The anchored merkle root
     */
    function anchorBatch(
        bytes32 _merkleRoot,
        uint256 _credentialCount,
        string calldata _batchId
    ) external nonReentrant returns (bytes32) {
        require(_merkleRoot != bytes32(0), "Invalid root");
        require(_credentialCount > 0, "Invalid credential count");
        require(_credentialCount <= MAX_BATCH_SIZE, "Batch too large");
        require(!rootExists[_merkleRoot], "Root already anchored");
        require(bytes(_batchId).length > 0, "Invalid batch ID");

        // Create batch record
        Batch storage batch = batches[_merkleRoot];
        batch.merkleRoot = _merkleRoot;
        batch.issuer = msg.sender;
        batch.credentialCount = _credentialCount;
        batch.timestamp = block.timestamp;
        batch.batchId = _batchId;
        batch.revoked = false;

        rootExists[_merkleRoot] = true;
        batchRoots.push(_merkleRoot);

        emit BatchAnchored(_merkleRoot, msg.sender, _credentialCount, _batchId, block.timestamp);

        return _merkleRoot;
    }

    /**
     * @dev Verify a Merkle proof against an anchored root
     * Standard algorithm: hash(hash(left, right)) traversing to root
     * 
     * @param _merkleRoot The anchored Merkle root
     * @param _leaf The leaf hash to verify
     * @param _proof Array of proof hashes (siblings to leaf)
     * @return Valid proof result
     */
    function verifyProof(
        bytes32 _merkleRoot,
        bytes32 _leaf,
        bytes32[] calldata _proof
    ) external view returns (bool) {
        require(batches[_merkleRoot].timestamp > 0, "Root not anchored");
        require(!batches[_merkleRoot].revoked, "Batch revoked");

        return _verifyProof(_leaf, _proof, _merkleRoot);
    }

    /**
     * @dev Internal Merkle proof verification
     */
    function _verifyProof(
        bytes32 _leaf,
        bytes32[] calldata _proof,
        bytes32 _root
    ) internal pure returns (bool) {
        bytes32 current = _leaf;

        for (uint256 i = 0; i < _proof.length; i++) {
            if (current < _proof[i]) {
                current = keccak256(abi.encodePacked(current, _proof[i]));
            } else {
                current = keccak256(abi.encodePacked(_proof[i], current));
            }
        }

        return current == _root;
    }

    /**
     * @dev Revoke a batch (only issuer or owner)
     * 
     * @param _merkleRoot The Merkle root of the batch to revoke
     */
    function revokeBatch(bytes32 _merkleRoot) external {
        require(batches[_merkleRoot].timestamp > 0, "Root not anchored");
        require(
            msg.sender == owner() || msg.sender == batches[_merkleRoot].issuer,
            "Not authorized"
        );
        require(!batches[_merkleRoot].revoked, "Already revoked");

        batches[_merkleRoot].revoked = true;
        emit BatchRevoked(_merkleRoot, block.timestamp);
    }

    /**
     * @dev Get batch information
     * 
     * @param _merkleRoot The Merkle root of the batch
     * @return The batch data
     */
    function getBatch(bytes32 _merkleRoot)
        external
        view
        returns (Batch memory)
    {
        require(batches[_merkleRoot].timestamp > 0, "Root not anchored");
        return batches[_merkleRoot];
    }

    /**
     * @dev Get batch count
     */
    function getBatchCount() external view returns (uint256) {
        return batchRoots.length;
    }

    /**
     * @dev Get batch root at index
     */
    function getBatchRoot(uint256 _index) external view returns (bytes32) {
        require(_index < batchRoots.length, "Index out of bounds");
        return batchRoots[_index];
    }

    /**
     * @dev Get recent batches (last N)
     */
    function getRecentBatches(uint256 _limit)
        external
        view
        returns (bytes32[] memory)
    {
        uint256 limit = _limit > batchRoots.length
            ? batchRoots.length
            : _limit;
        bytes32[] memory recent = new bytes32[](limit);

        for (uint256 i = 0; i < limit; i++) {
            recent[i] = batchRoots[batchRoots.length - 1 - i];
        }

        return recent;
    }

    /**
     * @dev Verify if a root is anchored and valid
     */
    function verifyRoot(bytes32 _root) external returns (bool) {
        bool valid = rootExists[_root] && !batches[_root].revoked;
        emit RootVerified(_root, valid);
        return valid;
    }

    /**
     * @dev Update issuer registry address (owner only)
     */
    function setIssuerRegistry(address _newRegistry) external onlyOwner {
        require(_newRegistry != address(0), "Invalid registry address");
        issuerRegistry = _newRegistry;
        emit IssuerRegistryUpdated(_newRegistry);
    }

    /**
     * @dev Check if a root exists (not checking revocation)
     */
    function rootAnchored(bytes32 _root) external view returns (bool) {
        return rootExists[_root];
    }

    /**
     * @dev Check if a root is revoked
     */
    function isBatchRevoked(bytes32 _merkleRoot) external view returns (bool) {
        if (batches[_merkleRoot].timestamp == 0) {
            return false; // Root doesn't exist
        }
        return batches[_merkleRoot].revoked;
    }
}
