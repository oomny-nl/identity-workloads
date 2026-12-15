![Lindevoort · Workloadidentiteiten](assets/cover.nl.svg)

# Welk rapport mag de taak lezen?

[English](README.md) · [Alle demo’s](https://github.com/oomny-nl/identity-2027/blob/main/README.nl.md)

Een achtergrondtaak leest een fictief CSV-bestand. De hash moet kloppen. Een ander rapport, een taak zonder eigenaar en een verlopen of ingetrokken recht leiden elk tot een weigering.

[Bekijk de samenvatting · 64 s](https://github.com/oomny-nl/identity-2027/blob/main/walkthroughs/identity-workloads.nl.mp4) · [Lees de stappen](https://github.com/oomny-nl/identity-2027/blob/main/walkthroughs/identity-workloads.nl.json)

![De stappen van de lokale proef · identity-workloads](walkthrough.nl.gif)

## Zelf uitvoeren

```sh
make demo LANGUAGE=nl
make test
make down
```

Vereist Docker Compose en Make. De eerste build downloadt images en pakketten. Alle scenario’s gebruiken fictieve gegevens.

## Architectuur en grenzen

```mermaid
flowchart LR
    A["Keycloak"] --> B["rapporttaak"] --> C["OpenFGA"] --> D["tijdelijke bestanden"]
```

De inventaris en de klok zijn testgegevens. De lezer controleert de eigenaar en een tijdgebonden relatie. De applicatie handhaaft de bestandstoegang. Lokaal is geen cloudlogin nodig.

Keycloak gebruikt lokale serviceaccounts als testidentiteiten, ook voor menselijke rollen. De democontainer vertrouwt de volledige testrealm.

## Lokale testresultaten

De lokale run leverde 21 geslaagde tests en de volgende uitkomsten op.

```text
01  JA     Toegewezen rapport verwerkt.
02  NEE    Een tweede rapport valt buiten de opdracht.
03  NEE    Eigenaar ontbreekt. Herbeoordeling nodig.
04  NEE    De toegangstermijn is voorbij.
05  NEE    Ook binnen de termijn werkt intrekking.
```

Met `FORMAT=json make demo` krijg je één JSON-regel per stap. Een onverwachte uitkomst stopt de demo. `make down` verwijdert de lokale demo-omgeving.

## Resultaten in Google Cloud

Google accepteerde de GitHub-identiteit bij het goedgekeurde workflowpad en weigerde de
aanvraag bij een afwijkend pad. In een aparte opslagproef kon de lezer alleen C-17 openen.
Na afloop van de termijn of eerdere intrekking weigerde Google beide bestanden.

[Bekijk de metingen en herhaal de controles](CLOUD.nl.md)

## Nog niet gevalideerd

Azure Blob Storage, AWS S3, Kubernetes, SPIFFE/SPIRE, OpenBao.

IAM 2027 · Trends 2, 3, 6, 7 · [Apache-2.0](LICENSE)
