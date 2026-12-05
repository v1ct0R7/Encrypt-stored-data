-- MariaDB schema (configs "none", "luks", "native"). Same logical table as in PostgreSQL (plain-text columns).
-- In config "native" encryption is applied by the engine (innodb_encrypt_tables=FORCE), not by the schema.
CREATE TABLE customer (
  id      INT          NOT NULL PRIMARY KEY,
  name    VARCHAR(40)  NOT NULL,
  email   VARCHAR(60)  NOT NULL,
  pii     VARCHAR(64)  NOT NULL,   -- synthetic "sensitive" value
  balance INT          NOT NULL,
  notes   VARCHAR(255) NOT NULL
) ENGINE=InnoDB;
