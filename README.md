![Lindevoort · Workload identities](assets/cover.en.svg)

# Which report can the job read?

[Nederlands](README.nl.md) · [All demos](https://github.com/oomny-nl/identity-2027)

A reporting job reads a synthetic CSV. The file hash must match. A second report, an ownerless job and an expired or withdrawn grant each produce a refusal.

[Watch the summary · 64 s](https://github.com/oomny-nl/identity-2027/blob/main/walkthroughs/identity-workloads.en.mp4) · [Read the transcript](https://github.com/oomny-nl/identity-2027/blob/main/walkthroughs/identity-workloads.en.json)

![Local outcomes in order · identity-workloads](walkthrough.en.gif)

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

The local run passed 29 tests. The demo produced these decisions.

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

## Untested integrations

Azure Blob Storage, AWS S3, Kubernetes, SPIFFE/SPIRE, OpenBao.

IAM 2027 · Trends 2, 3, 6, 7 · [Apache-2.0](LICENSE)
