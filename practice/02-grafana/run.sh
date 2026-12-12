#!/usr/bin/env bash
set -euo pipefail
: "${GRAFANA_HOME:?Set GRAFANA_HOME to an extracted Grafana distribution}"
: "${GF_SECURITY_ADMIN_PASSWORD:?Set a temporary local admin password}"
export SHELF_PANELS="$PWD/dashboards"
export GF_PATHS_PROVISIONING="$PWD/provisioning"
export GF_PATHS_DATA="$PWD/lab-state/data"
export GF_PATHS_LOGS="$PWD/lab-state/logs"
export GF_PATHS_PLUGINS="$PWD/lab-state/plugins"
export GF_SERVER_HTTP_ADDR=127.0.0.1
export GF_SERVER_HTTP_PORT=3317
export GF_ANALYTICS_REPORTING_ENABLED=false
export GF_ANALYTICS_CHECK_FOR_UPDATES=false
export GF_ANALYTICS_CHECK_FOR_PLUGIN_UPDATES=false
export GF_PLUGINS_PREINSTALL_DISABLED=true
export GF_AUTH_ANONYMOUS_ENABLED=false
exec "$GRAFANA_HOME/bin/grafana" server --homepath="$GRAFANA_HOME"
