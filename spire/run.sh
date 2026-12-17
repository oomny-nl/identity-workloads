#!/usr/bin/env bash
# Only run against the disposable cluster created by this invocation.
set -euo pipefail
umask 077
for tool in docker kubectl kind jq openssl; do
    command -v "$tool" >/dev/null || { echo "Missing $tool" >&2; exit 1; }
done
name=iam-svid-$(openssl rand -hex 6)
image=local/iam-workload:$name
work=$(mktemp -d)
export KUBECONFIG="$work/config"
cleanup() {
    local failed=0
    kind delete cluster --name "$name" --kubeconfig "$KUBECONFIG" || failed=1
    if docker image inspect "$image" >/dev/null 2>&1; then
        docker image rm "$image" >/dev/null || failed=1
    fi
    if ((failed)); then
        echo "Check cleanup of $name and its isolated configuration in $work" >&2
        exit 1
    fi
    rm -f "$KUBECONFIG" "$work/bundle"
    rmdir "$work"
}
trap cleanup EXIT
node=kindest/node:v1.37.0@sha256:a1ed56cfb0e7b93589bdf97c8cd566405a265939e3620fc4f5de89adff580ae5
kind create cluster --name "$name" --kubeconfig "$KUBECONFIG" --image "$node" --wait 120s
test "$(kubectl config current-context)" = "kind-$name"
kube() { kubectl --context "kind-$name" "$@"; }
server() { kube exec server -- /opt/spire/bin/spire-server "$@"; }
kube apply -f spire/server.yaml
docker build -q -t "$image" spire
kind load docker-image --name "$name" "$image"
kube wait --for=condition=Ready pod/server --timeout=180s
parent=spiffe://lab.test/agent
identity=spiffe://lab.test/reports
server bundle show >"$work/bundle"
server token generate -spiffeID "$parent" -ttl 240 -output json |
    jq -jer '.value' |
    kube create secret generic bootstrap --from-file=token=/dev/stdin \
        --from-file=bundle="$work/bundle"
sed "s|local/iam-workload:lab|$image|g" spire/workloads.yaml | kube apply -f -
kube wait --for=condition=Ready pod/jobs --timeout=180s

check_issuance() {
    local job=$1 expected=$2 result actual deadline=$((SECONDS + 60))
    while ((SECONDS < deadline)); do
        if result=$(kube exec jobs -c "$job" -- spire-agent api fetch x509 \
            -socketPath /work/agent.sock 2>&1); then
            actual=$(awk '/^SPIFFE ID:/{print $3}' <<<"$result")
            test "$actual" = "$identity" || { echo "Unexpected SPIFFE ID" >&2; return 1; }
        elif grep -Fxq 'rpc error: code = PermissionDenied desc = no identity issued' \
            <<<"$result"; then
            actual=PermissionDenied
        elif [[ "$result" == *"agent.sock: connect: no such file or directory"* ]]; then
            actual=starting
        else
            echo "Unexpected Workload API response for $job. Check pod readiness." >&2
            return 1
        fi
        if [[ "$actual" == "$expected" ]]; then
            printf '%s · %s\n' "$job" "$actual"
            return 0
        fi
        # SPIRE periodically syncs entries. A transport error never counts as a denial.
        sleep 2
    done
    echo "Expected $expected for $job. Check SPIRE registration and sync." >&2
    return 1
}

check_issuance report PermissionDenied
entry=$(server entry create -parentID "$parent" -spiffeID "$identity" \
    -selector unix:uid:10001 -output json | jq -er '.results[0].entry.id')
check_issuance report "$identity"
check_issuance other PermissionDenied
server entry delete -entryID "$entry" >/dev/null
check_issuance report PermissionDenied
