-- Local development roles only. Do not use these passwords outside this machine.
-- The bootstrap user created by POSTGRES_USER remains a superuser and must not be
-- the application connection. protrack_app does not own tables and cannot bypass RLS.
-- protrack_migrator owns the schema and has BYPASSRLS so migrations can load data.

CREATE ROLE protrack_migrator LOGIN PASSWORD 'protrack_migrator_dev' NOSUPERUSER BYPASSRLS;
CREATE ROLE protrack_app LOGIN PASSWORD 'protrack_app_dev' NOSUPERUSER NOBYPASSRLS NOCREATEDB NOCREATEROLE;

GRANT CONNECT ON DATABASE protrack TO protrack_migrator;
GRANT CONNECT ON DATABASE protrack TO protrack_app;
ALTER DATABASE protrack OWNER TO protrack_migrator;
