#!/usr/bin/env bash
set -euo pipefail

namespace=${KAFKA_NAMESPACE:-galaxy-map}
bootstrap=${KAFKA_BOOTSTRAP_SERVERS:-kafka:9092}

kube=(k3s kubectl --kubeconfig "${KUBECONFIG:-$HOME/.kube/config}")
if ! command -v k3s >/dev/null 2>&1; then
  kube=(kubectl)
fi

# Right after a rollout the old broker pod may still be listed while it
# terminates; pick the newest pod that is not being deleted.
kafka_pod=$(
  "${kube[@]}" get pods -n "$namespace" \
    -l app=galaxy-map-kafka \
    --sort-by=.metadata.creationTimestamp \
    -o go-template='{{range .items}}{{if not .metadata.deletionTimestamp}}{{.metadata.name}}{{"\n"}}{{end}}{{end}}' |
    tail -n 1
)
[[ -n "$kafka_pod" ]] || {
  echo "Kafka pod not found in namespace $namespace" >&2
  exit 1
}

"${kube[@]}" wait -n "$namespace" \
  --for=condition=Ready "pod/$kafka_pod" --timeout=5m

# A freshly rolled-out broker can be Ready before its Service name resolves
# in cluster DNS, so wait until the bootstrap address actually answers.
attempts=${KAFKA_BOOTSTRAP_ATTEMPTS:-40}
delay=${KAFKA_BOOTSTRAP_RETRY_DELAY:-5}
for ((attempt = 1; ; attempt++)); do
  if "${kube[@]}" exec -n "$namespace" "$kafka_pod" -- \
    /opt/kafka/bin/kafka-topics.sh \
    --bootstrap-server "$bootstrap" \
    --list >/dev/null 2>&1; then
    break
  fi
  if ((attempt >= attempts)); then
    echo "Kafka bootstrap $bootstrap not reachable from $kafka_pod after $attempts attempts" >&2
    exit 1
  fi
  echo "Waiting for Kafka bootstrap $bootstrap (attempt $attempt/$attempts)..." >&2
  sleep "$delay"
done

topics=(
  _galaxy_connect_offsets
  _galaxy_connect_configs
  _galaxy_connect_status
)
for topic in "${topics[@]}"; do
  "${kube[@]}" exec -n "$namespace" "$kafka_pod" -- \
    /opt/kafka/bin/kafka-topics.sh \
    --bootstrap-server "$bootstrap" \
    --create --if-not-exists \
    --topic "$topic" \
    --partitions 1 \
    --replication-factor 1 \
    --config cleanup.policy=compact

  # Existing topics may have been auto-created with cleanup.policy=delete.
  "${kube[@]}" exec -n "$namespace" "$kafka_pod" -- \
    /opt/kafka/bin/kafka-configs.sh \
    --bootstrap-server "$bootstrap" \
    --alter \
    --entity-type topics \
    --entity-name "$topic" \
    --add-config cleanup.policy=compact
done

"${kube[@]}" rollout restart \
  deployment/galaxy-map-kafka-connect -n "$namespace"
"${kube[@]}" rollout status \
  deployment/galaxy-map-kafka-connect -n "$namespace" --timeout=5m

