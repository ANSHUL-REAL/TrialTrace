#!/bin/sh
set -eu
umask 077
export GRAPH_USAGE_REPORT_ENABLED=false
mkdir -p data
test -s data/token || openssl rand -hex 32 > data/token
export LD_LIBRARY_PATH="$PWD/bin" CLOUD_PROVIDER=local LOCAL_PATH="${TRIAL_STORE:-/dev/shm/trialtrace-$(id -u)}"
mkdir -p "$LOCAL_PATH"
export GRAPH_DATA_CACHE_DIR="$LOCAL_PATH/cache" GRAPH_DATA_PATH="$LOCAL_PATH/store" GRAPH_ADMIN_ADDR=127.0.0.1:9090
export GRAPH_NAMESPACE=default GRAPH_ID=default GRAPH_CELL_ID=cell-0 GRAPH_CELLS=cell-0 GRAPH_NODE_ID=node-0
export GRAPH_ADVERTISED_BOLT_ADDR=127.0.0.1:7687 GRAPH_BOLT_NODE_ADDRESSES=node-0=127.0.0.1:7687
export GRAPH_AUTH_TOKEN_FILE="$PWD/data/token" GRAPH_ALLOW_PLAINTEXT=true
export GRAPH_BOLT_ADDR=127.0.0.1:7687 GRAPH_HTTP_ADDR=127.0.0.1:8443 GRAPH_METRICS_ADDR=127.0.0.1:9090
exec bin/graph-node
