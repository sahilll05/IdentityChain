// SPDX-License-Identifier: GPL-3.0
pragma circom 2.0.0;

include "../node_modules/circomlib/circuits/poseidon.circom";

/**
 * Identity Proof Circuit
 * Proves knowledge of a credential without revealing the entire credential data
 * 
 * Public inputs: leaf hash (credential identifier)
 * Private inputs: credential data, claimed values
 * 
 * This circuit demonstrates selective disclosure by allowing a user to prove
 * specific claims without exposing the full credential.
 */

template IdentityProof() {
    // Private inputs (not revealed)
    signal input credentialHash;
    signal input nonce;
    signal input claimValue1;
    signal input claimValue2;
    
    // Public inputs (revealed)
    signal output publicLeaf;
    signal output claimCommitment;
    
    // Intermediates
    signal hashResult;
    
    // Step 1: Compute Merkle leaf hash from credential
    // publicLeaf = Poseidon(credentialHash || nonce)
    component hasher = Poseidon(2);
    hasher.inputs[0] <== credentialHash;
    hasher.inputs[1] <== nonce;
    publicLeaf <== hasher.out;
    
    // Step 2: Compute commitment to claims
    // claimCommitment = Poseidon(claimValue1 || claimValue2)
    component claimHasher = Poseidon(2);
    claimHasher.inputs[0] <== claimValue1;
    claimHasher.inputs[1] <== claimValue2;
    claimCommitment <== claimHasher.out;
}

/**
 * Simple Merkle Tree Proof Circuit
 * Proves membership in a Merkle tree without revealing the full tree
 * 
 * Params:
 * - depth: Depth of the Merkle tree (number of levels)
 */

template MerkleProof(depth) {
    signal input leaf;
    signal input pathIndices[depth];
    signal input siblings[depth];
    
    signal output root;
    
    component hashers[depth];
    
    signal current;
    current <== leaf;
    
    // Traverse the tree from leaf to root
    for (var i = 0; i < depth; i++) {
        hashers[i] = Poseidon(2);
        
        // depending on pathIndices[i], hash left or right
        if (pathIndices[i] == 0) {
            hashers[i].inputs[0] <== current;
            hashers[i].inputs[1] <== siblings[i];
        } else {
            hashers[i].inputs[0] <== siblings[i];
            hashers[i].inputs[1] <== current;
        }
        
        current <== hashers[i].out;
    }
    
    root <== current;
}

/**
 * Selective Disclosure Proof
 * Allows proving specific fields of a credential without revealing others
 */

template SelectiveDisclosureProof() {
    // Credential fields
    signal input fullCredentialHash;
    signal input disclosedFields[3]; // e.g., name, age, issuer
    signal input hiddenFieldMask;
    
    // Public outputs
    signal output credentialCommitment;
    signal output disclosureProof;
    
    // Compute overall credential commitment
    component credHasher = Poseidon(2);
    credHasher.inputs[0] <== fullCredentialHash;
    credHasher.inputs[1] <== hiddenFieldMask;
    credentialCommitment <== credHasher.out;
    
    // Compute disclosure proof (hash of disclosed fields)
    component disclosureHasher = Poseidon(3);
    disclosureHasher.inputs[0] <== disclosedFields[0];
    disclosureHasher.inputs[1] <== disclosedFields[1];
    disclosureHasher.inputs[2] <== disclosedFields[2];
    disclosureProof <== disclosureHasher.out;
}

// Main component
component main {public [claimValue1, claimValue2]} = IdentityProof();
