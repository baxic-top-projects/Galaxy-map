#!/usr/bin/env bash
set -euo pipefail

namespace=${KAFKA_NAMESPACE:-galaxy-map}
# Commands are exec'd inside the broker pod, so bootstrap over loopback rather
# than depending on the cluster DNS name being resolvable at this moment.
# Use a script-specific override: a generic KAFKA_BOOTSTRAP_SERVERS inherited
# from the deploy host's environment (e.g. kafka:9092) must not leak in here.
bootstrap=${KAFKA_TOPICS_BOOTSTRAP:-localhost:9092}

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

# A freshly rolled-out broker can be Ready before its advertised Service name
# resolves reliably in cluster DNS, so retry every admin command.
attempts=${KAFKA_BOOTSTRAP_ATTEMPTS:-40}
delay=${KAFKA_BOOTSTRAP_RETRY_DELAY:-5}

kafka_exec() {
  local description=$1 output attempt
  shift
  for ((attempt = 1; ; attempt++)); do
    if output=$("${kube[@]}" exec -n "$namespace" "$kafka_pod" -- "$@" 2>&1); then
      [[ -z "$output" ]] || printf '%s\n' "$output"
      return 0
    fi
    if ((attempt >= attempts)); then
      printf '%s\n' "$output" >&2
      echo "Kafka $description failed on $kafka_pod via $bootstrap after $attempts attempts" >&2
      return 1
    fi
    echo "Retrying Kafka $description (attempt $attempt/$attempts)..." >&2
    sleep "$delay"
  done
}

kafka_exec "bootstrap check" \
  /opt/kafka/bin/kafka-topics.sh \
  --bootstrap-server "$bootstrap" \
  --list >/dev/null

topics=(
  _galaxy_connect_offsets
  _galaxy_connect_configs
  _galaxy_connect_status
)
for topic in "${topics[@]}"; do
  kafka_exec "create topic $topic" \
    /opt/kafka/bin/kafka-topics.sh \
    --bootstrap-server "$bootstrap" \
    --create --if-not-exists \
    --topic "$topic" \
    --partitions 1 \
    --replication-factor 1 \
    --config cleanup.policy=compact

  # Existing topics may have been auto-created with cleanup.policy=delete.
  kafka_exec "configure topic $topic" \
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

