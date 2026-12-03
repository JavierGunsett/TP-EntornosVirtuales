#!/bin/bash
set -e

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" \
     -v api_user="$API_DB_USER" -v api_pass="$API_DB_PASSWORD" \
     -v graf_user="$GRAFANA_DB_USER" -v graf_pass="$GRAFANA_DB_PASSWORD" <<'EOSQL'
CREATE ROLE :"api_user" LOGIN PASSWORD :'api_pass';
CREATE ROLE :"graf_user" LOGIN PASSWORD :'graf_pass';

GRANT SELECT, INSERT ON mediciones TO :"api_user";
GRANT USAGE ON SEQUENCE mediciones_id_seq TO :"api_user";
GRANT SELECT ON mediciones TO :"graf_user";
EOSQL