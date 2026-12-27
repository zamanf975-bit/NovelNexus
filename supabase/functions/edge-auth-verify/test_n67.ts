// N6.7 Synthetic Argon2id WASM compatibility tests
// Local Deno measurements only — do NOT claim Supabase Edge Runtime compatibility.

import Argon2id from "jsr:@rabbit-company/argon2id@2.2.0";

// ---- PHC validation (mirrors edge-auth-verify/index.ts) ----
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

// ---- Synthetic pwdlib argon2id hashes (generated locally with pwdlib[argon2]) ----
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
  console.log("=== N6.7 Argon2id WASM compatibility tests ===\n");

  // 1. Correct password
  console.log("1. Correct password:");
  const ok1 = await Argon2id.verify(HASHES.correct_password, "correctpassword123");
  assert(ok1 === true, "correct password verifies");

  // 2. Incorrect password
  console.log("\n2. Incorrect password:");
  const ok2 = await Argon2id.verify(HASHES.correct_password, "wrongpassword");
  assert(ok2 === false, "incorrect password rejected");

  // 3. Case mismatch
  console.log("\n3. Case mismatch:");
  const ok3 = await Argon2id.verify(HASHES.correct_password, "CorrectPassword123");
  assert(ok3 === false, "case mismatch rejected");

  // 4. Empty password
  console.log("\n4. Empty password:");
  const ok4 = await Argon2id.verify(HASHES.empty_password, "");
  assert(ok4 === true, "empty password verifies against empty-password hash");

  // 5. Special characters in password (+ / etc.)
  console.log("\n5. Special characters:");
  const ok5 = await Argon2id.verify(HASHES.special_chars, 'p@ssw0rd!+/#$%');
  assert(ok5 === true, "special character password verifies");

  // 6. Long password
  console.log("\n6. Long password:");
  const ok6 = await Argon2id.verify(HASHES.long_password, "A".repeat(100));
  assert(ok6 === true, "long password verifies");

  // 7. Wrong hash for a password (cross-check)
  console.log("\n7. Wrong hash for password:");
  const ok7 = await Argon2id.verify(HASHES.different_password, "correctpassword123");
  assert(ok7 === false, "wrong hash rejects password");

  // ---- PHC validation tests ----
  console.log("\n--- PHC Validation Tests ---\n");

  // 8. Malformed PHC (wrong number of parts)
  console.log("8. Malformed PHC:");
  assertThrows(() => validatePhcHash("not-a-phc-hash"), "not-a-phc-hash rejected");
  assertThrows(() => validatePhcHash("$argon2id$v=19"), "truncated PHC rejected");
  assertThrows(() => validatePhcHash(""), "empty string rejected");

  // 9. Wrong algorithm
  console.log("\n9. Wrong algorithm:");
  const wrongAlgo = HASHES.correct_password.replace("$argon2id$", "$argon2d$");
  assertThrows(() => validatePhcHash(wrongAlgo), "argon2d rejected");

  // 10. Wrong version
  console.log("\n10. Wrong version:");
  const wrongVer = HASHES.correct_password.replace("$v=19$", "$v=13$");
  assertThrows(() => validatePhcHash(wrongVer), "v=13 rejected");

  // 11. Wrong m parameter
  console.log("\n11. Wrong m parameter:");
  const wrongM = HASHES.correct_password.replace("m=65536", "m=1024");
  assertThrows(() => validatePhcHash(wrongM), "m=1024 rejected");

  // 12. Wrong t parameter
  console.log("\n12. Wrong t parameter:");
  const wrongT = HASHES.correct_password.replace("t=3", "t=1");
  assertThrows(() => validatePhcHash(wrongT), "t=1 rejected");

  // 13. Wrong p parameter
  console.log("\n13. Wrong p parameter:");
  const wrongP = HASHES.correct_password.replace("p=4", "p=1");
  assertThrows(() => validatePhcHash(wrongP), "p=1 rejected");

  // 14. Extra parameter
  console.log("\n14. Extra parameter:");
  const extraParam = HASHES.correct_password.replace("p=4", "p=4,extra=1");
  assertThrows(() => validatePhcHash(extraParam), "extra parameter rejected");

  // 15. Invalid Base64 in salt
  console.log("\n15. Invalid Base64 in salt:");
  const badSalt = HASHES.correct_password.replace("$GncDu1pDAB8u+jnEDZ27xw$", "$!!!invalid!!!$");
  assertThrows(() => validatePhcHash(badSalt), "invalid salt Base64 rejected");

  // 16. Invalid Base64 in hash
  console.log("\n16. Invalid Base64 in hash:");
  const badHash = HASHES.correct_password.replace("$EPICTEzO4HG5CRGpkOwYsKs/1kcEViJU34R7/DGlZxY", "$!!!invalid!!!");
  assertThrows(() => validatePhcHash(badHash), "invalid hash Base64 rejected");

  // 17. Oversized PHC input
  console.log("\n17. Oversized PHC input:");
  const oversized = "$argon2id$v=19$m=65536,t=3,p=4$" + "A".repeat(500) + "$" + "B".repeat(500);
  assertThrows(() => validatePhcHash(oversized), "oversized PHC rejected");

  // 18. Valid PHC passes validation
  console.log("\n18. Valid PHC passes validation:");
  try {
    validatePhcHash(HASHES.correct_password);
    passed++;
    console.log("  PASS: valid PHC accepted");
  } catch {
    failed++;
    console.log("  FAIL: valid PHC rejected");
  }

  // 19. Salt/Base64 with + and / (standard Base64 from pwdlib)
  console.log("\n19. Standard Base64 with + and /:");
  const correctHash = HASHES.correct_password;
  const specialHash = HASHES.special_chars;
  assert(correctHash.includes("+"), "pwdlib hash contains '+' in Base64 (salt)");
  assert(specialHash.includes("/"), "pwdlib hash contains '/' in Base64");

  // ---- Performance measurements (local Deno only) ----
  console.log("\n--- Local Performance Measurements (Deno 2.0.0) ---\n");

  // Warm-up
  await Argon2id.verify(HASHES.correct_password, "correctpassword123");

  // Cold-start / import overhead is already paid by this point.
  const iterations = 10;
  const times: number[] = [];

  for (let i = 0; i < iterations; i++) {
    const start = performance.now();
    await Argon2id.verify(HASHES.correct_password, "correctpassword123");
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
  console.log("\n  NOTE: These are local Deno 2.0.0 measurements.");
  console.log("  Supabase Edge Runtime performance may differ.");

  // ---- Summary ----
  console.log(`\n=== Summary: ${passed} passed, ${failed} failed ===`);
  if (failed > 0) {
    Deno.exit(1);
  }
}

main().catch((err) => {
  console.error("Test error:", err);
  Deno.exit(1);
});
