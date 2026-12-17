![Lindevoort · Workload identities](assets/cover.en.svg)

# Which report can the job read?

[Nederlands](README.nl.md) · [All demos](https://github.com/oomny-nl)

A reporting job reads a synthetic CSV. The file hash must match. A second report, an ownerless job and an expired or withdrawn grant each produce a refusal.

[Watch the summary · 64 s](walkthroughs/identity-workloads.en.mp4) · [Read the transcript](walkthroughs/identity-workloads.en.md)

[![Local outcomes in order · identity-workloads](walkthrough.en.gif)](walkthroughs/identity-workloads.en.mp4)

## Run the case

```sh
make demo
make test
make down
```

Requires Docker Compose and Make. The first build downloads images and packages. Every case uses synthetic data.

## Architecture and limits

```mermaid
flowchart LR
    A["Keycloak"] --> B["report job"] --> C["OpenFGA"] --> D["temporary files"]
```

The inventory and clock are fixtures. The report reader checks ownership and a time-bound relation. File access is enforced by the application. No cloud login is needed locally.

Keycloak service accounts stand in for the actors, including people. The demo container is trusted with the entire disposable realm.

## Local test results

[All 113 tests passed](https://github.com/oomny-nl/identity-workloads/actions/runs/50087433992) on 17 December 2026.
The standard demo produced these decisions.

```text
01  ALLOW  Assigned report processed.
02  DENY   A second report is outside scope.
03  DENY   Owner missing. Review required.
04  DENY   The access window ended.
05  DENY   Even within the window, removal takes effect.
```

Use `FORMAT=json make demo` for one JSON record per step. Unexpected outcomes stop the demo. `make down` removes the disposable lab.

## Google Cloud results

One GitHub Actions job kept the same access token throughout. C-17 matched
the expected bytes, became inaccessible at expiry, matched again in the
second window and returned HTTP 403 after revocation. C-18 returned 403
at all four checks. [See the four observations](CLOUD.md#one-token-four-checks).

## Azure Blob Storage

The same token worked in both scheduled windows. Between them and after early
removal, Azure refused C-17. C-18 remained inaccessible throughout.
[Compare the four checks](CLOUD.md#azure-blob-storage).

## Amazon S3

One GitHub session read C-17, lost access when the window closed, read it again
in the next window and lost access after policy removal. S3 denied C-18 at all
four checks. [Inspect the live test and reproduce it](CLOUD.md#amazon-s3).

## AWS federation

AWS issued a temporary session to the approved GitHub workflow. A job that ran
the same check directly on the same branch received `AccessDenied`.
[Inspect both decisions](CLOUD.md#aws-federation). The role has no S3 permissions.

## AWS IAM simulation

The AWS simulator evaluated the same two reports at five points or policy states.
C-17 was readable at the start of the window and denied at its end. An explicit deny
blocked access even during the window. All five evaluations denied C-18.
Even while C-17 was readable, the policy denied writes and deletions for both
reports. The simulator made no S3 requests.

[See the measurements and repeat the checks](CLOUD.md)

## Which process gets a workload identity?

Run `make spire` with Docker, Bash, kind 0.33.0, kubectl, jq and OpenSSL.
The [script](spire/run.sh) creates a disposable Kubernetes 1.37 cluster with
its own kubeconfig. Like other kind clusters, it uses a privileged Docker node.
It does not deploy to an existing cluster.

Two processes share a pod and the SPIRE Workload API socket. Initially
the reporting job is refused. Registering Unix UID 10001 lets it obtain
an X.509-SVID for `spiffe://lab.test/reports`. UID 10002 gets
`PermissionDenied`. Removing the entry stops new issuance after the agent
syncs. The script removes the cluster and its temporary client image on exit.

SPIRE 1.16.1 uses a one-time join token and a pinned trust bundle in this lab.
The selector checks a Unix identity within the pod. Kubernetes service-account
attestation, invalidation of an existing certificate and cloud file access
with that certificate remain outside this check.

## Untested integrations

OpenBao for this reporting job.

IAM 2027 · Trends 2, 3, 6, 7 · [Apache-2.0](LICENSE)
