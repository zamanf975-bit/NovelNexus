// N6.10 — Synthetic Argon2id WASM test harness (local Deno, NOT Supabase Edge Runtime)
// Tests the exact same Argon2 WASM dependency used by edge-auth-verify.
// This is a synthetic test harness — it does NOT test the actual Edge Runtime.
// Docker is required for `supabase functions serve` but is not available.

import Argon2id from "jsr:@rabbit-company/argon2id@2.2.0";

// ---- Same PHC validation as edge-auth-verify/index.ts ----
const EXPECTED_ARGON2_PARAMS = { m: 65536, t: 3, p: 4 };
const MAX_PHC_LENGTH = 512;
const MIN_SALT_BYTES = 8;
const MAX_SALT_BYTES = 64;
const MIN_HASH_BYTES = 16;
const MAX_HASH_BYTES = 128;

function validatePhcHash(phcHash: string): void {
  if (typeof phcHash !== "string" || phcHash.length === 0) {
    throw new Error("Hash must be a non-empty string");
  }
  if (phcHash.length > MAX_PHC_LENGTH) {
    throw new Error("Hash exceeds maximum allowed length");
  }

  const parts = phcHash.split("$");
  if (parts.length !== 6) throw new Error("Invalid PHC hash structure");

  if (parts[0] !== "") throw new Error("PHC hash must start with '$'");
  if (parts[1] !== "argon2id") throw new Error("Unsupported algorithm");
  if (parts[2] !== "v=19") throw new Error("Unsupported argon2 version");

  const paramsPart = parts[3];
  const params: Record<string, number> = {};
  for (const kv of paramsPart.split(",")) {
    const [k, v] = kv.split("=", 2);
    if (k && v !== undefined) {
      const parsed = parseInt(v, 10);
      if (Number.isNaN(parsed)) throw new Error("Invalid parameter value");
      params[k] = parsed;
    }
  }

  const requiredKeys = ["m", "t", "p"];
  for (const key of requiredKeys) {
    if (!(key in params)) throw new Error(`Missing parameter: ${key}`);
    if (params[key] !== EXPECTED_ARGON2_PARAMS[key as keyof typeof EXPECTED_ARGON2_PARAMS]) {
      throw new Error(`Unsupported parameter: ${key}=${params[key]}`);
    }
  }
  for (const key of Object.keys(params)) {
    if (!requiredKeys.includes(key)) {
      throw new Error(`Unexpected parameter: ${key}`);
    }
  }

  const saltB64 = parts[4];
  const hashB64 = parts[5];
  if (!saltB64 || !hashB64) throw new Error("Empty salt or hash");

  const b64Regex = /^[A-Za-z0-9+\/]*$/;
  if (!b64Regex.test(saltB64)) throw new Error("Invalid salt Base64");
  if (!b64Regex.test(hashB64)) throw new Error("Invalid hash Base64");

  const saltBytes = atob(saltB64).length;
  const hashBytes = atob(hashB64).length;
  if (saltBytes < MIN_SALT_BYTES || saltBytes > MAX_SALT_BYTES) {
    throw new Error("Salt length out of range");
  }
  if (hashBytes < MIN_HASH_BYTES || hashBytes > MAX_HASH_BYTES) {
    throw new Error("Hash length out of range");
  }
}

async function verifyArgon2idPassword(
  password: string,
  phcHash: string
): Promise<boolean> {
  validatePhcHash(phcHash);
  return Argon2id.verify(phcHash, password);
}

// ---- Synthetic pwdlib argon2id hashes (generated with pwdlib[argon2] 0.4.2) ----
const HASHES: Record<string, string> = {
  correct_password:
    "$argon2id$v=19$m=65536,t=3,p=4$GncDu1pDAB8u+jnEDZ27xw$EPICTEzO4HG5CRGpkOwYsKs/1kcEViJU34R7/DGlZxY",
  different_password:
    "$argon2id$v=19$m=65536,t=3,p=4$gRjYH4MsN/A9lzukJSI59Q$9APx8Y9tN4xLb+vKMewrutjbTbe4Z5Cgq6hZD+GpJdQ",
  case_mismatch:
    "$argon2id$v=19$m=65536,t=3,p=4$CVkNjJI4quQ9SVsLOmMWnw$AZpGzPyrAnqZjH6f6C+PG1g8FOMDBthM403JzZ9OnT8",
  empty_password:
    "$argon2id$v=19$m=65536,t=3,p=4$feiATQhpRLgQljQpdOpAig$HuZi1MChM+JYdcXE4m+NNJ8iu3458rrnlF+nYmRrkwg",
  special_chars:
    "$argon2id$v=19$m=65536,t=3,p=4$Lho+yHXupnLUW6K36Hcgsg$OReamnXlBtZ3GujStY7zk4wP/xuSsiBmqaEJZvDSWA0",
  long_password:
    "$argon2id$v=19$m=65536,t=3,p=4$4AFe9fo9on3fC5greo8Nuw$Ddj500SH3iwECO1jZcoiEOsH+RhqIKmbh4tFk9ZNl+Y",
};

let passed = 0;
let failed = 0;

function assert(condition: boolean, label: string): void {
  if (condition) {
    passed++;
    console.log(`  PASS: ${label}`);
  } else {
    failed++;
    console.log(`  FAIL: ${label}`);
  }
}

function assertThrows(fn: () => void, label: string): void {
  try {
    fn();
    failed++;
    console.log(`  FAIL: ${label} (no error thrown)`);
  } catch {
    passed++;
    console.log(`  PASS: ${label} (threw as expected)`);
  }
}

async function main() {
  console.log("=== N6.10 Argon2id WASM Edge Runtime Compatibility Test Harness ===\n");
  console.log("RUNTIME: Deno 2.0.0 (local) — NOT Supabase Edge Runtime");
  console.log("WASM: jsr:@rabbit-company/argon2id@2.2.0\n");

  // ---- WASM initialization test ----
  console.log("--- WASM Initialization ---");
  try {
    const initResult = await Argon2id.verify(HASHES.correct_password, "correctpassword123");
    passed++;
    console.log("  PASS: WASM initialization succeeds, verify() callable");
  } catch (err) {
    failed++;
    console.log(`  FAIL: WASM initialization failed: ${err}`);
  }

  // ---- Correct password ----
  console.log("\n--- Test 1: Correct password ---");
  const ok1 = await verifyArgon2idPassword("correctpassword123", HASHES.correct_password);
  assert(ok1 === true, "correct password verifies true");

  // ---- Incorrect password ----
  console.log("\n--- Test 2: Incorrect password ---");
  const ok2 = await verifyArgon2idPassword("wrongpassword", HASHES.correct_password);
  assert(ok2 === false, "incorrect password returns false");

  // ---- Malformed PHC ----
  console.log("\n--- Test 3: Malformed PHC hash ---");
  assertThrows(() => validatePhcHash("not-a-phc-hash"), "malformed PHC rejected");
  assertThrows(() => validatePhcHash(""), "empty string rejected");
  assertThrows(() => validatePhcHash("$argon2id$v=19"), "truncated PHC rejected");

  // ---- Unsupported algorithm ----
  console.log("\n--- Test 4: Unsupported algorithm ---");
  const wrongAlgo = HASHES.correct_password.replace("$argon2id$", "$argon2d$");
  assertThrows(() => validatePhcHash(wrongAlgo), "argon2d rejected");

  // ---- Unsupported version ----
  console.log("\n--- Test 5: Unsupported version ---");
  const wrongVer = HASHES.correct_password.replace("$v=19$", "$v=13$");
  assertThrows(() => validatePhcHash(wrongVer), "v=13 rejected");

  // ---- Wrong m parameter ----
  console.log("\n--- Test 6: Wrong m parameter ---");
  const wrongM = HASHES.correct_password.replace("m=65536", "m=1024");
  assertThrows(() => validatePhcHash(wrongM), "m=1024 rejected");

  // ---- Wrong t parameter ----
  console.log("\n--- Test 7: Wrong t parameter ---");
  const wrongT = HASHES.correct_password.replace("t=3", "t=1");
  assertThrows(() => validatePhcHash(wrongT), "t=1 rejected");

  // ---- Wrong p parameter ----
  console.log("\n--- Test 8: Wrong p parameter ---");
  const wrongP = HASHES.correct_password.replace("p=4", "p=1");
  assertThrows(() => validatePhcHash(wrongP), "p=1 rejected");

  // ---- Extra parameter ----
  console.log("\n--- Test 9: Extra parameter ---");
  const extraParam = HASHES.correct_password.replace("p=4", "p=4,extra=1");
  assertThrows(() => validatePhcHash(extraParam), "extra parameter rejected");

  // ---- Invalid Base64 ----
  console.log("\n--- Test 10: Invalid Base64 ---");
  const badSalt = HASHES.correct_password.replace("$GncDu1pDAB8u+jnEDZ27xw$", "$!!!invalid!!!$");
  assertThrows(() => validatePhcHash(badSalt), "invalid salt Base64 rejected");
  const badHash = HASHES.correct_password.replace("$EPICTEzO4HG5CRGpkOwYsKs/1kcEViJU34R7/DGlZxY", "$!!!invalid!!!");
  assertThrows(() => validatePhcHash(badHash), "invalid hash Base64 rejected");

  // ---- Oversized PHC ----
  console.log("\n--- Test 11: Oversized PHC input ---");
  const oversized = "$argon2id$v=19$m=65536,t=3,p=4$" + "A".repeat(500) + "$" + "B".repeat(500);
  assertThrows(() => validatePhcHash(oversized), "oversized PHC rejected (>512 chars)");

  // ---- Case mismatch ----
  console.log("\n--- Test 12: Case mismatch ---");
  const ok12 = await verifyArgon2idPassword("CorrectPassword123", HASHES.correct_password);
  assert(ok12 === false, "case mismatch returns false");

  // ---- Empty password ----
  console.log("\n--- Test 13: Empty password ---");
  const ok13 = await verifyArgon2idPassword("", HASHES.empty_password);
  assert(ok13 === true, "empty password verifies against empty-password hash");

  // ---- Special characters ----
  console.log("\n--- Test 14: Special characters (+ / in Base64) ---");
  const ok14 = await verifyArgon2idPassword('p@ssw0rd!+/#$%', HASHES.special_chars);
  assert(ok14 === true, "special character password verifies");
  assert(HASHES.special_chars.includes("+"), "pwdlib hash contains '+' in Base64");
  assert(HASHES.special_chars.includes("/"), "pwdlib hash contains '/' in Base64");

  // ---- Long password ----
  console.log("\n--- Test 15: Long password (100 chars) ---");
  const ok15 = await verifyArgon2idPassword("A".repeat(100), HASHES.long_password);
  assert(ok15 === true, "long password verifies");

  // ---- Wrong hash for password (cross-check) ----
  console.log("\n--- Test 16: Wrong hash for password ---");
  const ok16 = await verifyArgon2idPassword("correctpassword123", HASHES.different_password);
  assert(ok16 === false, "wrong hash rejects password");

  // ---- Timing measurement ----
  console.log("\n--- Timing Measurement ---");
  // Warm-up
  await verifyArgon2idPassword("correctpassword123", HASHES.correct_password);

  const iterations = 10;
  const times: number[] = [];
  for (let i = 0; i < iterations; i++) {
    const start = performance.now();
    await verifyArgon2idPassword("correctpassword123", HASHES.correct_password);
    const end = performance.now();
    times.push(end - start);
  }

  const avg = times.reduce((a, b) => a + b, 0) / times.length;
  const min = Math.min(...times);
  const max = Math.max(...times);

  console.log(`  Iterations: ${iterations}`);
  console.log(`  Average: ${avg.toFixed(2)} ms`);
  console.log(`  Min: ${min.toFixed(2)} ms`);
  console.log(`  Max: ${max.toFixed(2)} ms`);
  console.log("\n  NOTE: Local Deno timing — Supabase Edge Runtime may differ.");

  // ---- Memory note ----
  console.log("\n--- Memory ---");
  console.log("  Argon2id m=65536 KiB = 64 MB per verification");
  console.log("  Within Supabase Edge Functions 256 MB memory limit");
  console.log("  Peak memory not directly measurable in this harness");

  // ---- Summary ----
  console.log(`\n=== Summary: ${passed} passed, ${failed} failed ===`);
  console.log("\nSTATUS: Tested in local Deno 2.0.0, NOT Supabase Edge Runtime");
  console.log("Edge Runtime compatibility: NOT VERIFIED (Docker not available)");
  if (failed > 0) {
    Deno.exit(1);
  }
}

main().catch((err) => {
  console.error("Test error:", err);
  Deno.exit(1);
});
