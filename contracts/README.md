# Contracts

Smart contracts for DigiValt deployed on Celo blockchain.

## Contracts

### IssuerRegistry.sol
- Manages trusted issuers
- Tracks public keys
- Controls issuer status

### MerkleAnchor.sol
- Anchors credential batch Merkle roots
- Records transaction hashes
- Enables batch verification

### RevocationRegistry.sol
- Tracks revoked credentials
- Stores revocation timestamps
- Enables revocation checking

## Deployment

### Local Testing

```bash
npx hardhat test
```

### Alfajores Testnet

```bash
export PRIVATE_KEY=your_private_key
npx hardhat run scripts/deploy.js --network alfajores
```

### Celo Mainnet

```bash
export PRIVATE_KEY=your_mainnet_private_key
npx hardhat run scripts/deploy.js --network celo
```

## Configuration

- Network: Celo (testnet: Alfajores #44787, mainnet: #42220)
- Solidity: ^0.8.17
- Gas: Optimized for L2

## Security Considerations

- All contracts have owner-based access control
- Keys are stored in KMS, not embedded
- Audit recommended before mainnet deployment
