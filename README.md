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

The local run passed 21 tests and produced these decisions.

```text
01  ALLOW  Assigned report processed.
02  DENY   A second report is outside scope.
03  DENY   Owner missing. Review required.
04  DENY   The access window ended.
05  DENY   Even within the window, removal takes effect.
```

Use `FORMAT=json make demo` for one JSON record per step. Unexpected outcomes stop the demo. `make down` removes the disposable lab.

## Google Cloud results

Google accepted a GitHub Actions identity from the approved workflow and rejected a different
workflow path. In a separate storage test, the reader could open only C-17. After expiry
or early revocation, Google denied both files.

[See the measurements and repeat the checks](CLOUD.md)

## Untested integrations

Azure Blob Storage, AWS S3, Kubernetes, SPIFFE/SPIRE, OpenBao.

IAM 2027 · Trends 2, 3, 6, 7 · [Apache-2.0](LICENSE)
