// SPDX-License-Identifier: MIT
pragma solidity ^0.8.17;

/**
 * @title RevocationRegistry
 * @dev Manages credential revocations
 */
contract RevocationRegistry {
    address public owner;
    
    mapping(bytes32 => bool) public revokedCredentials;
    mapping(bytes32 => uint256) public revocationTime;
    
    event CredentialRevoked(bytes32 indexed credentialId, uint256 timestamp);
    event RevocationCleared(bytes32 indexed credentialId);
    
    modifier onlyOwner() {
        require(msg.sender == owner, "Only owner can call this");
        _;
    }
    
    constructor() {
        owner = msg.sender;
    }
    
    /**
     * @dev Revoke a credential
     * @param _credentialId ID of the credential to revoke
     */
    function revokeCredential(bytes32 _credentialId) external onlyOwner {
        require(_credentialId != bytes32(0), "Invalid credential ID");
        require(!revokedCredentials[_credentialId], "Already revoked");
        
        revokedCredentials[_credentialId] = true;
        revocationTime[_credentialId] = block.timestamp;
        
        emit CredentialRevoked(_credentialId, block.timestamp);
    }
    
    /**
     * @dev Check if credential is revoked
     * @param _credentialId ID of the credential to check
     */
    function isRevoked(bytes32 _credentialId) external view returns (bool) {
        return revokedCredentials[_credentialId];
    }
    
    /**
     * @dev Get revocation time for a credential
     * @param _credentialId ID of the credential
     */
    function getRevocationTime(bytes32 _credentialId) external view returns (uint256) {
        require(revokedCredentials[_credentialId], "Credential not revoked");
        return revocationTime[_credentialId];
    }
    
    /**
     * @dev Clear revocation status (for testing/admin)
     * @param _credentialId ID of the credential
     */
    function clearRevocation(bytes32 _credentialId) external onlyOwner {
        require(revokedCredentials[_credentialId], "Credential not revoked");
        
        revokedCredentials[_credentialId] = false;
        revocationTime[_credentialId] = 0;
        
        emit RevocationCleared(_credentialId);
    }
}
