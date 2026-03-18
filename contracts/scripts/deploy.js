const hre = require("hardhat");

async function main() {
  console.log("Starting contract deployment...");

  const [deployer] = await hre.ethers.getSigners();
  console.log("Deploying contracts with account:", deployer.address);

  // Deploy IssuerRegistry
  console.log("\nDeploying IssuerRegistry...");
  const IssuerRegistry = await hre.ethers.getContractFactory("IssuerRegistry");
  const issuerRegistry = await IssuerRegistry.deploy();
  await issuerRegistry.deployed();
  console.log("IssuerRegistry deployed to:", issuerRegistry.address);

  // Deploy MerkleAnchor
  console.log("\nDeploying MerkleAnchor...");
  const MerkleAnchor = await hre.ethers.getContractFactory("MerkleAnchor");
  const merkleAnchor = await MerkleAnchor.deploy(issuerRegistry.address);
  await merkleAnchor.deployed();
  console.log("MerkleAnchor deployed to:", merkleAnchor.address);

  // Deploy RevocationRegistry
  console.log("\nDeploying RevocationRegistry...");
  const RevocationRegistry = await hre.ethers.getContractFactory("RevocationRegistry");
  const revocationRegistry = await RevocationRegistry.deploy();
  await revocationRegistry.deployed();
  console.log("RevocationRegistry deployed to:", revocationRegistry.address);

  // Save deployment addresses
  const deploymentAddresses = {
    issuerRegistry: issuerRegistry.address,
    merkleAnchor: merkleAnchor.address,
    revocationRegistry: revocationRegistry.address,
    deployedAt: new Date().toISOString(),
    deployer: deployer.address,
    network: hre.network.name,
  };

  console.log("\n========== DEPLOYMENT SUMMARY ==========");
  console.log(JSON.stringify(deploymentAddresses, null, 2));
  console.log("========================================\n");
}

main()
  .then(() => process.exit(0))
  .catch((error) => {
    console.error(error);
    process.exit(1);
  });
