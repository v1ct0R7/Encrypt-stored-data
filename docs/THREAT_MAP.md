# Threat-coverage map (RQ3)

What does each encryption option stop? Predictions (made **before** measuring) are in `lab/threat/expected.csv`; the experiment (`lab/scripts/canary_test.sh`) checks them with planted synthetic canary strings.
Legend: **✔ protects** (canary not found) · **✘ exposed** (canary found) · **◐ partial** (the encrypted column is protected, other columns are not).

## Measured by the experiment (4 scenarios × 5 configurations)

| Threat / attacker obtains… | Plain | Disk: LUKS | DBMS: MariaDB native | Column: pgcrypto (key in the DB) |
|---|---|---|---|---|
| **Stolen disk** — raw device, volume closed, no key | ✘ | ✔ | ✔ | ◐ (`pii` ✔, `email` ✘) |
| **Logical backup leak** — `pg_dump` / `mariadb-dump` | ✘ | ✘ (dump is plaintext) | ✘ (dump is plaintext) | ◐ (ciphertext in the dump) |
| **Physical backup leak** — `pg_basebackup` / `mariadb-backup` copy | ✘ | ✘ (copy is taken from the *mounted* volume, so it is plaintext) | ✔ (files stay encrypted) | ◐ |
| **Privileged DBA** — superuser `SELECT` | ✘ | ✘ | ✘ (the engine decrypts for every authorised session) | ◐ (`SELECT pii` shows ciphertext) |
| **Privileged DBA who can read the key** — `SELECT app_read(1)` with the key in `app.enc_key` | ✘ | ✘ | — | ✘ (the key lives next to the data) |

The last row is the important lesson: *column-level encryption only changes the DBA threat if the key is kept away from the database* (application, KMS, HSM). Our lab deliberately uses the weak "key in a database setting" pattern in order to show it.

## Reasoned, not measured (state clearly in the paper that these are arguments)

| Threat | Plain | LUKS | DBMS-level | Column-level | Comment |
|---|---|---|---|---|---|
| SQL injection / compromised application account | ✘ | ✘ | ✘ | ◐ | the application can decrypt, so can an attacker who controls it (CWE-89 is a different weakness; encryption at rest is not a control for it) |
| Memory dump / swap / core file of a running server | ✘ | ✘ | ✘ | ◐ | data and keys are in RAM in the clear |
| Root on the DB host while the volume is mounted | ✘ | ✘ | ✘ | ◐ | the key is in kernel/DBMS memory or key file |
| Discarded or returned hardware | ✘ | ✔ | ✔ | ✔ | the classic reason for disk encryption |
| Integrity (tampering with data files) | ✘ | ✘ (XTS is not authenticated) | ✘/◐ (depends on the mode) | ✔ for ciphertext with MDC (`pgp_sym_*`) | encryption ≠ integrity — check the exact mode before claiming it |
| Query on encrypted values (indexes, range, join) | ✔ | ✔ | ✔ | ✘ (ciphertext is randomised; needs decrypt-then-compare) | functional cost of column-level encryption |
| Key theft / weak key management | — | key file / passphrase | key file on same host in the lab | key in DB setting | NIST SP 800-53 SC-12; the main real-world weakness |

## Standards (check numbers against the exact version you cite)

| Standard | Item | Used for |
|---|---|---|
| CWE | 311 Missing Encryption of Sensitive Data; 312 Cleartext Storage of Sensitive Information; 313 Cleartext Storage in a File or on Disk | the weakness that all three options address, to different degrees |
| CWE | 321 (hard-coded key), 522 (insufficiently protected credentials) | key stored next to the data |
| OWASP | Database Security Cheat Sheet; Top 10 *Cryptographic Failures* | recommendations to encrypt and to protect keys/backups |
| NIST SP 800-53 Rev. 5 | SC-28 (protection of information at rest), SC-12 (key management), SC-13 (cryptographic protection) | control families |
| NIST SP 800-218 SSDF | PW.9 secure settings by default; PO.5 secure environments | configuration defaults and reproducible environments |
| CIS Benchmarks | PostgreSQL / MariaDB / Docker | data-directory permissions, backups, defaults — map by topic and cite the item number of the version you read |
| GDPR | Art. 25, Art. 32(1)(a) | "appropriate technical measures", incl. encryption |
