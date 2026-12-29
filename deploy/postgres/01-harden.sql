-- Runs once on first volume init. Create extra roles while still superuser, then drop superuser.
DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'intibak_migrator') THEN
    CREATE ROLE intibak_migrator LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE;
  END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'intibak_readonly') THEN
    CREATE ROLE intibak_readonly LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE;
  END IF;
END
$$;

REVOKE ALL ON DATABASE intibak FROM PUBLIC;
GRANT CONNECT ON DATABASE intibak TO intibak_migrator, intibak_readonly;
ALTER ROLE intibak NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION;
