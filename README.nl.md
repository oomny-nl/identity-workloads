![Lindevoort · Workloadidentiteiten](assets/cover.nl.svg)

# Welk rapport mag de taak lezen?

[English](README.md) · [Alle demo’s](https://github.com/oomny-nl/.github/blob/main/profile/README.nl.md)

Een achtergrondtaak leest een fictief CSV-bestand. De hash moet kloppen. Een ander rapport, een taak zonder eigenaar en een verlopen of ingetrokken recht leiden elk tot een weigering.

[Bekijk de samenvatting · 64 s](walkthroughs/identity-workloads.nl.mp4) · [Lees de stappen](walkthroughs/identity-workloads.nl.md)

[![De stappen van de lokale proef · identity-workloads](walkthrough.nl.gif)](walkthroughs/identity-workloads.nl.mp4)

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

Op 17 december 2026 [slaagden alle 113 tests](https://github.com/oomny-nl/identity-workloads/actions/runs/50087433992).
De standaarddemo gaf de volgende uitkomsten.

```text
01  JA     Toegewezen rapport verwerkt.
02  NEE    Een tweede rapport valt buiten de opdracht.
03  NEE    Eigenaar ontbreekt. Herbeoordeling nodig.
04  NEE    De toegangstermijn is voorbij.
05  NEE    Ook binnen de termijn werkt intrekking.
```

Met `FORMAT=json make demo` krijg je één JSON-regel per stap. Een onverwachte uitkomst stopt de demo. `make down` verwijdert de lokale demo-omgeving.

## Resultaten in Google Cloud

Eén GitHub-taak gebruikte steeds hetzelfde token. De inhoud van C-17 klopte exact.
Na afloop van het leesrecht gaf Google HTTP 403. In de tweede periode klopte
de inhoud opnieuw. Na intrekking volgde weer 403. C-18 gaf vier keer 403.
[Bekijk de vier metingen](CLOUD.nl.md#één-token-vier-controles).

## Azure Blob Storage

Hetzelfde token werkte in beide geplande perioden. Tussendoor en na vervroegde
intrekking weigerde Azure de toegang tot C-17. C-18 bleef afgeschermd.
[Vergelijk de vier metingen](CLOUD.nl.md#azure-blob-storage).

## Amazon S3

Eén GitHub-sessie las C-17, verloor toegang toen de termijn verstreek, las het
bestand opnieuw in de tweede termijn en verloor toegang na intrekking. S3 weigerde
C-18 bij alle vier de controles. [Bekijk en herhaal de proef](CLOUD.nl.md#amazon-s3).

## AWS-federatie

AWS gaf de goedgekeurde GitHub-workflow een tijdelijke sessie. Een taak die dezelfde
controle rechtstreeks op dezelfde branch uitvoerde, kreeg `AccessDenied`.
[Bekijk beide beslissingen](CLOUD.nl.md#aws-federatie). De rol heeft geen S3-rechten.

## AWS IAM-simulatie

De AWS-simulator beoordeelde dezelfde twee rapporten in vijf situaties. C-17 was
leesbaar op het begintijdstip en geweigerd op het eindtijdstip. Een expliciete
weigering blokkeerde de toegang ook binnen die periode. C-18 werd alle vijf keer
geweigerd. Ook toen C-17 leesbaar was, mocht de taak geen van beide rapporten
overschrijven of verwijderen. De simulator deed geen S3-aanvragen.

[Bekijk de metingen en herhaal de controles](CLOUD.nl.md)

## Welk proces krijgt een workloadidentiteit?

Voer `make spire` uit met Docker, Bash, kind 0.33.0, kubectl, jq en OpenSSL.
Het [script](spire/run.sh) maakt een tijdelijk Kubernetes 1.37-cluster met
een eigen kubeconfig. De kind-node is een Docker-container met uitgebreide
rechten. Het script gebruikt geen bestaand cluster.

Twee processen delen een pod en de socket van de SPIRE Workload API. Eerst
krijgt de rapporttaak geen identiteit. Na registratie van Unix-UID 10001
krijgt de taak een X.509-SVID voor `spiffe://lab.test/reports`. De andere
taak met UID 10002 krijgt `PermissionDenied`. Na verwijdering van de
registratie en synchronisatie van de agent stopt de uitgifte. Het script
verwijdert na afloop het cluster en de tijdelijke clientimage.

SPIRE 1.16.1 gebruikt een eenmalig aanmeldtoken en de vooraf opgehaalde
vertrouwensketen. De controle gebruikt de Unix-identiteit binnen de pod.
Validatie van Kubernetes-serviceaccounts, intrekking van een bestaand
certificaat en cloudtoegang met dat certificaat vallen buiten deze proef.

## Nog niet gevalideerd

OpenBao voor deze rapporttaak.

IAM 2027 · Trends 2, 3, 6, 7 · [Apache-2.0](LICENSE)
