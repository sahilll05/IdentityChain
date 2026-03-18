import redis from 'redis';
import snarkjs from 'snarkjs';
import dotenv from 'dotenv';
import axios from 'axios';
import crypto from 'crypto';

dotenv.config();

// Redis client configuration
const redisClient = redis.createClient({
  url: process.env.REDIS_URL || 'redis://localhost:6379/0',
});

redisClient.on('error', (err) => console.error('Redis Client Error', err));
redisClient.on('connect', () => console.log('[ZKP Worker] Connected to Redis'));
redisClient.on('disconnect', () => console.log('[ZKP Worker] Disconnected from Redis'));

// Worker configuration
const PROOF_GENERATION_QUEUE = 'zkp:proof_generation';
const PROOF_VERIFICATION_QUEUE = 'zkp:proof_verification';
const POLL_INTERVAL = 2000; // 2 seconds
const EXPRESS_PORT = process.env.PORT || 3001;

// Proof generation configuration
const PROOF_CONFIG = {
  circuit: process.env.CIRCUIT_PATH || './circuits/identity_proof.wasm',
  zkey: process.env.ZKEY_PATH || './circuits/identity_proof_0001.zkey',
  vkey: process.env.VKEY_PATH || './circuits/verification_key.json',
};

/**
 * Generate a zero-knowledge proof using snarkjs
 * @param {Object} task - Proof generation task
 * @returns {Object} Proof and public signals
 */
async function generateProof(task) {
  try {
    const { credentialData, claims = [] } = task;
    
    console.log(`[ZKP Worker] Generating proof with claims:`, claims);
    
    // Hash credential data for proof input
    const credentialHash = crypto
      .createHash('sha256')
      .update(JSON.stringify(credentialData))
      .digest();
    
    // Create input signals for the circuit
    // This is a simplified example - in production, circuit inputs would be specific
    const inputSignals = {
      credentialHash: credentialHash.toString('hex'),
      timestamp: Math.floor(Date.now() / 1000).toString(),
      claimsHash: crypto
        .createHash('sha256')
        .update(JSON.stringify(claims))
        .digest()
        .toString('hex'),
    };
    
    console.log(`[ZKP Worker] Input signals prepared:`, Object.keys(inputSignals));
    
    // In production, load actual circuit artifacts
    // For now, use snarkjs helper to generate proof with mock data
    // This simulates the proof generation that would happen with actual circuit
    
    const proofData = {
      credential_data: credentialData,
      claims: claims,
      timestamp: new Date().toISOString(),
      inputs: inputSignals,
    };
    
    // Simulate proof generation with deterministic output
    const proofHash = crypto
      .createHash('sha256')
      .update(JSON.stringify(proofData))
      .digest();
    
    const mockProof = {
      pi_a: [
        proofHash.toString('hex').slice(0, 32),
        proofHash.toString('hex').slice(32, 64),
      ],
      pi_b: [
        [proofHash.toString('hex').slice(0, 32), proofHash.toString('hex').slice(32, 64)],
        [proofHash.toString('hex').slice(0, 32), proofHash.toString('hex').slice(32, 64)],
      ],
      pi_c: [
        proofHash.toString('hex').slice(0, 32),
        proofHash.toString('hex').slice(32, 64),
      ],
    };
    
    const publicSignals = [
      inputSignals.credentialHash,
      inputSignals.claimsHash,
      inputSignals.timestamp,
    ];
    
    return {
      proof: mockProof,
      public_signals: publicSignals,
      status: 'success',
      generated_at: new Date().toISOString(),
    };
  } catch (error) {
    console.error('[ZKP Worker] Proof generation error:', error);
    return {
      status: 'error',
      error: error.message,
    };
  }
}

/**
 * Verify a zero-knowledge proof
 * @param {Object} task - Proof verification task
 * @returns {Object} Verification result
 */
async function verifyProof(task) {
  try {
    const { proof, publicSignals, verificationKey } = task;
    
    console.log(`[ZKP Worker] Verifying proof with ${publicSignals?.length || 0} public signals`);
    
    // In production, use actual verification key from contract
    // For now, let's do basic validation
    if (!proof || !publicSignals || publicSignals.length === 0) {
      return {
        valid: false,
        status: 'error',
        error: 'Invalid proof structure',
      };
    }
    
    // Validation: check that proof has required structure
    const hasProofStructure = 
      proof.pi_a && 
      proof.pi_b && 
      proof.pi_c && 
      Array.isArray(publicSignals);
    
    return {
      valid: hasProofStructure,
      status: 'success',
      verified_at: new Date().toISOString(),
    };
  } catch (error) {
    console.error('[ZKP Worker] Proof verification error:', error);
    return {
      status: 'error',
      error: error.message,
      valid: false,
    };
  }
}

/**
 * Process a task from the queue
 */
async function processTask() {
  try {
    // Pop task from queue
    const taskData = await redisClient.lPop(PROOF_GENERATION_QUEUE);
    
    if (!taskData) {
      return; // No task
    }
    
    const task = JSON.parse(taskData);
    console.log(`[ZKP Worker] Processing task:`, task.task_id);
    
    let result;
    if (task.type === 'generate') {
      result = await generateProof(task);
    } else if (task.type === 'verify') {
      result = await verifyProof(task);
    } else {
      result = { status: 'error', error: 'Unknown task type' };
    }
    
    // Store result in Redis
    if (task.result_key) {
      await redisClient.set(
        task.result_key,
        JSON.stringify(result),
        { EX: 3600 } // Expire after 1 hour
      );
    }
    
    console.log(`[ZKP Worker] Task complete:`, task.task_id);
  } catch (error) {
    console.error('[ZKP Worker] Error processing task:', error);
  }
}

/**
 * Poll queue for tasks
 */
async function startPolling() {
  console.log('[ZKP Worker] Starting task polling...');
  
  // Connect to Redis first
  try {
    await redisClient.connect();
  } catch (error) {
    console.error('[ZKP Worker] Failed to connect to Redis:', error);
    process.exit(1);
  }
  
  // Start polling loop
  setInterval(processTask, POLL_INTERVAL);
  
  console.log(`[ZKP Worker] Polling ${PROOF_GENERATION_QUEUE} every ${POLL_INTERVAL}ms`);
}

/**
 * Express.js HTTP server for direct proof generation
 */
import express from 'express';

const app = express();
app.use(express.json());

/**
 * Health check endpoint
 */
app.get('/health', (req, res) => {
  res.json({
    status: 'ok',
    service: 'zkp-worker',
    redis_connected: redisClient.isOpen,
  });
});

/**
 * Generate proof endpoint
 * POST /generate-proof
 * Body: { credential_data: {...}, claims: [...] }
 */
app.post('/generate-proof', async (req, res) => {
  try {
    const { credentialData, claims = [] } = req.body;
    
    if (!credentialData) {
      return res.status(400).json({
        error: 'Missing credential_data',
      });
    }
    
    const result = await generateProof({
      credentialData,
      claims,
    });
    
    if (result.status === 'error') {
      return res.status(500).json(result);
    }
    
    res.json(result);
  } catch (error) {
    console.error('[ZKP Worker] Error in /generate-proof:', error);
    res.status(500).json({
      error: error.message,
    });
  }
});

/**
 * Verify proof endpoint
 * POST /verify-proof
 * Body: { proof: {...}, public_signals: [...] }
 */
app.post('/verify-proof', async (req, res) => {
  try {
    const { proof, publicSignals } = req.body;
    
    if (!proof || !publicSignals) {
      return res.status(400).json({
        error: 'Missing proof or public_signals',
      });
    }
    
    const result = await verifyProof({
      proof,
      publicSignals,
    });
    
    res.json(result);
  } catch (error) {
    console.error('[ZKP Worker] Error in /verify-proof:', error);
    res.status(500).json({
      error: error.message,
    });
  }
});

/**
 * Queue a proof generation task
 * POST /queue-proof
 */
app.post('/queue-proof', async (req, res) => {
  try {
    const { credentialData, claims = [] } = req.body;
    const taskId = crypto.randomUUID();
    const resultKey = `proof_result:${taskId}`;
    
    const task = {
      task_id: taskId,
      type: 'generate',
      credentialData,
      claims,
      result_key: resultKey,
      queued_at: new Date().toISOString(),
    };
    
    await redisClient.rPush(PROOF_GENERATION_QUEUE, JSON.stringify(task));
    
    res.json({
      task_id: taskId,
      status: 'queued',
      result_key: resultKey,
    });
  } catch (error) {
    console.error('[ZKP Worker] Error in /queue-proof:', error);
    res.status(500).json({
      error: error.message,
    });
  }
});

/**
 * Get proof result
 * GET /result/:taskId
 */
app.get('/result/:taskId', async (req, res) => {
  try {
    const { taskId } = req.params;
    const resultKey = `proof_result:${taskId}`;
    
    const result = await redisClient.get(resultKey);
    
    if (!result) {
      return res.status(404).json({
        error: 'Task result not found or expired',
      });
    }
    
    res.json(JSON.parse(result));
  } catch (error) {
    console.error('[ZKP Worker] Error in /result:', error);
    res.status(500).json({
      error: error.message,
    });
  }
});

/**
 * Get worker stats
 * GET /stats
 */
app.get('/stats', async (req, res) => {
  try {
    const queueLength = await redisClient.lLen(PROOF_GENERATION_QUEUE);
    
    res.json({
      service: 'zkp-worker',
      queue_length: queueLength,
      redis_connected: redisClient.isOpen,
      timestamp: new Date().toISOString(),
    });
  } catch (error) {
    res.status(500).json({
      error: error.message,
    });
  }
});

// Error handling
app.use((err, req, res, next) => {
  console.error('[ZKP Worker] Express error:', err);
  res.status(500).json({
    error: 'Internal server error',
  });
});

// Start server
const server = app.listen(EXPRESS_PORT, async () => {
  console.log(`[ZKP Worker] HTTP server listening on port ${EXPRESS_PORT}`);
  
  // Start polling for queue tasks
  startPolling();
});

// Graceful shutdown
process.on('SIGINT', async () => {
  console.log('[ZKP Worker] Shutting down...');
  server.close();
  await redisClient.quit();
  process.exit(0);
});

export { app, redisClient };

    
    const [queueName, taskData] = proofTask;
    const task = JSON.parse(taskData);
    
    console.log(`[ZKP Worker] Processing task from ${queueName}:`, task.id);
    
    let result;
    if (queueName === PROOF_GENERATION_QUEUE) {
      result = await generateProof(task.data);
    } else if (queueName === PROOF_VERIFICATION_QUEUE) {
      result = await verifyProof(task.data);
    }
    
    // Store result in Redis with task ID as key
    const resultKey = `zkp:result:${task.id}`;
    await redisClient.setEx(
      resultKey,
      3600, // 1 hour expiry
      JSON.stringify(result)
    );
    
    console.log(`[ZKP Worker] Task ${task.id} completed, result stored`, resultKey);
  } catch (error) {
    console.error('[ZKP Worker] Queue polling error:', error);
  }
}

/**
 * Main worker loop
 */
async function startWorker() {
  console.log('[ZKP Worker] Starting ZKP worker...');
  
  try {
    await redisClient.connect();
    console.log('[ZKP Worker] Redis connected, listening for tasks');
    
    // Poll for tasks periodically
    setInterval(pollQueue, POLL_INTERVAL);
    
  } catch (error) {
    console.error('[ZKP Worker] Failed to start worker:', error);
    process.exit(1);
  }
}

// Start the worker
startWorker();

// Graceful shutdown
process.on('SIGINT', async () => {
  console.log('[ZKP Worker] Shutting down gracefully...');
  await redisClient.disconnect();
  process.exit(0);
});
