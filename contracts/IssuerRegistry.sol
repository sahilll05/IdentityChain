// SPDX-License-Identifier: MIT
pragma solidity ^0.8.17;

/**
 * @title IssuerRegistry
 * @dev Registry for managing trusted issuers on the DigiValt network
 */
contract IssuerRegistry {
    address public owner;
    
    enum TrustStatus {
        PENDING,
        ACTIVE,
        SUSPENDED,
        REVOKED
    }
    
    struct Issuer {
        address issuerAddress;
        string name;
        string did;
        bytes32 publicKeyHash;
        TrustStatus status;
        uint256 registeredAt;
        uint256 lastUpdated;
    }
    
    mapping(address => Issuer) public issuers;
    mapping(address => bool) public isIssuer;
    address[] public issuerList;
    
    event IssuerRegistered(address indexed issuerAddress, string name, string did);
    event IssuerStatusChanged(address indexed issuerAddress, TrustStatus newStatus);
    event PublicKeyRotated(address indexed issuerAddress, bytes32 newKeyHash);
    
    modifier onlyOwner() {
        require(msg.sender == owner, "Only owner can call this function");
        _;
    }
    
    modifier issuerExists(address _issuer) {
        require(isIssuer[_issuer], "Issuer does not exist");
        _;
    }
    
    constructor() {
        owner = msg.sender;
    }
    
    /**
     * @dev Register a new issuer
     * @param _issuerAddress Address of the issuer
     * @param _name Name of the issuer
     * @param _did Decentralized Identifier
     * @param _publicKeyHash Hash of public key
     */
    function registerIssuer(
        address _issuerAddress,
        string memory _name,
        string memory _did,
        bytes32 _publicKeyHash
    ) external onlyOwner {
        require(_issuerAddress != address(0), "Invalid issuer address");
        require(!isIssuer[_issuerAddress], "Issuer already registered");
        
        Issuer memory newIssuer = Issuer({
            issuerAddress: _issuerAddress,
            name: _name,
            did: _did,
            publicKeyHash: _publicKeyHash,
            status: TrustStatus.PENDING,
            registeredAt: block.timestamp,
            lastUpdated: block.timestamp
        });
        
        issuers[_issuerAddress] = newIssuer;
        isIssuer[_issuerAddress] = true;
        issuerList.push(_issuerAddress);
        
        emit IssuerRegistered(_issuerAddress, _name, _did);
    }
    
    /**
     * @dev Set trust status for an issuer
     * @param _issuer Address of the issuer
     * @param _status New trust status
     */
    function setTrustStatus(address _issuer, TrustStatus _status) external onlyOwner issuerExists(_issuer) {
        issuers[_issuer].status = _status;
        issuers[_issuer].lastUpdated = block.timestamp;
        emit IssuerStatusChanged(_issuer, _status);
    }
    
    /**
     * @dev Rotate public key for an issuer
     * @param _issuer Address of the issuer
     * @param _newKeyHash New public key hash
     */
    function rotatePublicKey(address _issuer, bytes32 _newKeyHash) external onlyOwner issuerExists(_issuer) {
        issuers[_issuer].publicKeyHash = _newKeyHash;
        issuers[_issuer].lastUpdated = block.timestamp;
        emit PublicKeyRotated(_issuer, _newKeyHash);
    }
    
    /**
     * @dev Get issuer details
     * @param _issuer Address of the issuer
     */
    function getIssuer(address _issuer) external view issuerExists(_issuer) returns (Issuer memory) {
        return issuers[_issuer];
    }
    
    /**
     * @dev Check if issuer is active
     * @param _issuer Address of the issuer
     */
    function isIssuerActive(address _issuer) external view returns (bool) {
        return isIssuer[_issuer] && issuers[_issuer].status == TrustStatus.ACTIVE;
    }
    
    /**
     * @dev Get total number of issuers
     */
    function getIssuerCount() external view returns (uint256) {
        return issuerList.length;
    }
    
    /**
     * @dev Get issuer at index
     * @param _index Index in issuer list
     */
    function getIssuerAt(uint256 _index) external view returns (address) {
        require(_index < issuerList.length, "Index out of bounds");
        return issuerList[_index];
    }
}
