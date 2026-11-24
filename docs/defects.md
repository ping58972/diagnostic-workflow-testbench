# Seeded defect reports

These cards describe deliberately introduced mutations tested by [check_mutants.py](../tools/check_mutants.py). Each experiment uses an isolated source copy.

## Door interlock bypass

**Requirement** REQ-DOOR.

**Reproduction** Initialize, load a valid cartridge, open the door, then start SIM-A.

**Expected** Reject the start and retain READY with no results.

**Seeded defect** Replace the start guard with an always-false condition.

**Detection** `test_door_interlock` fails because the expected WorkflowError is missing.

**Correct implementation** Evaluate the live door state before starting.

## Expiry equality error

**Requirement** REQ-EXPIRY.

**Reproduction** Load a cartridge expiring at 200 while the clock reads 100, move the clock to 200, then start SIM-A.

**Expected** Reject the expired cartridge at the exact equality boundary.

**Seeded defect** Change the start-time expired comparison from `<=` to `<`.

**Detection** The equality case in `test_expiry_boundary` fails.

**Correct implementation** Permit start only when expiry is strictly later than the current time.

## Storage off-by-one

**Requirement** REQ-CAPACITY.

**Reproduction** Fill a configured capacity with completed results, acknowledge the final result, and start another sample.

**Expected** Reject the additional sample and preserve stored results.

**Seeded defect** Change the full-storage condition from `>=` to `>`.

**Detection** The capacity-1, capacity-2, and capacity-5 cases fail.

**Correct implementation** Block start when saved result count equals capacity.

## Captured result

On 2026-11-24, all three mutants produced assertion failures in the targeted tests. The unmodified implementation passed the full suite. This experiment demonstrates these three regression checks. Broader mutation adequacy requires a larger mutation catalog.
