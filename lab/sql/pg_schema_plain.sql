-- PostgreSQL schema, plain-text column (used for configs "none" and "luks").
-- All data are synthetic. The application talks to the database ONLY through app_read / app_write,
-- so the pgbench script is byte-for-byte identical in every configuration; only these two bodies differ.
CREATE TABLE customer (
  id      integer PRIMARY KEY,
  name    text    NOT NULL,
  email   text    NOT NULL,
  pii     text    NOT NULL,      -- synthetic "sensitive" value
  balance integer NOT NULL,
  notes   text    NOT NULL
);

CREATE FUNCTION app_read(p_id integer) RETURNS text
LANGUAGE sql STABLE AS $$
  SELECT pii FROM customer WHERE id = p_id
$$;

CREATE FUNCTION app_write(p_id integer, p_delta integer) RETURNS void
LANGUAGE sql VOLATILE AS $$
  UPDATE customer
     SET pii     = 'SYN-' || substr(md5(random()::text), 1, 20),
         balance = balance + p_delta
   WHERE id = p_id
$$;
