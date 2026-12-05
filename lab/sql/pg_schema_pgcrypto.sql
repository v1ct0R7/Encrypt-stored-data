-- PostgreSQL schema, column-level encryption with pgcrypto (config "pgcrypto_pgp").
-- The sensitive column is stored as bytea ciphertext produced by pgp_sym_encrypt (OpenPGP symmetric, AES, MDC integrity).
-- The key is a database setting (app.enc_key, set by load_pg.sh). This is the common "key next to the data" pattern:
-- convenient for developers, and exactly why a privileged DBA can still read plaintext (see threat/expected.csv).
CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE TABLE customer (
  id      integer PRIMARY KEY,
  name    text    NOT NULL,
  email   text    NOT NULL,      -- deliberately NOT encrypted: column-level protection covers only chosen columns
  pii     bytea   NOT NULL,      -- encrypted column
  balance integer NOT NULL,
  notes   text    NOT NULL
);

CREATE FUNCTION app_read(p_id integer) RETURNS text
LANGUAGE sql STABLE AS $$
  SELECT pgp_sym_decrypt(pii, current_setting('app.enc_key')) FROM customer WHERE id = p_id
$$;

CREATE FUNCTION app_write(p_id integer, p_delta integer) RETURNS void
LANGUAGE sql VOLATILE AS $$
  UPDATE customer
     SET pii     = pgp_sym_encrypt('SYN-' || substr(md5(random()::text), 1, 20), current_setting('app.enc_key')),
         balance = balance + p_delta
   WHERE id = p_id
$$;
