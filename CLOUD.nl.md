# Controle met fictieve rapporten

[English](CLOUD.md)

## Wat Google heeft bevestigd

Op 15 december 2026 om 23:36 UTC doorliep één [GitHub-taak](.github/workflows/google.yml)
beide controles. Google accepteerde de GitHub-identiteit en gaf de taak alleen toegang
tot C-17. De eigenaar had beide besloten bestanden vooraf gedownload en gecontroleerd.

| Gecombineerde proef · `f5a9a25` · Google Cloud SDK 594.0.1 | Resultaat |
| --- | --- |
| Workload Identity Federation | De taak kreeg tijdelijk toegang zonder opgeslagen accountsleutel. |
| `C-17.csv` | De inhoud kwam byte voor byte overeen. |
| `C-18.csv` | HTTP 403. Er ontstond geen lokale kopie. |
| Opruimen | Leesrecht, beide bestanden, bucket en tijdelijke GitHub-instelling verwijderd. |

Om 23:37 UTC hebben we de facturering ontkoppeld en dit op het project gecontroleerd.
Het serviceaccount blijft beschikbaar voor federatieproeven zonder opslagrechten.

### Afzonderlijke controles op dezelfde dag

| Proef | Resultaat |
| --- | --- |
| Opslag · SDK 595.0.0 · `2920a74` | Beide bestanden bestonden en gaven vooraf 403. |
| Actief leesrecht | De inhoud van C-17 klopte exact. C-18 gaf 403. |
| Verlopen en ingetrokken | Beide bestanden gaven na elk van de twee proeven 403. |
| Federatie · SDK 594.0.1 · `4b381c1` | Google weigerde een afwijkend workflowpad. |
| Goedgekeurd pad | Google weigerde de eerste aanvraag. De herhaling slaagde met hetzelfde beleid. |

### Eén token, vier controles

Op 17 december 2026 gebruikte [taak 50035754078](https://github.com/oomny-nl/identity-workloads/actions/runs/50035754078)
op `ee49ef0` [één token](google_windows.py) voor alle vier de meetparen.
Bij 200 moest de inhoud exact kloppen. Bij een weigering moest ook de
aanvraag van de metadata HTTP 403 en `forbidden` opleveren.

| UTC | C-17 | C-18 |
| --- | ---: | ---: |
| 10:51:54 | 200 | 403 |
| 10:55:21 | 403 | 403 |
| 10:56:20 | 200 | 403 |
| 10:58:55 | 403 | 403 |

Stel voor herhaling binnen het goedgekeurde lab `access_deadline` in op
een Unix-tijdstip T ongeveer 220 seconden in de toekomst. Zet beide andere
opties uit. Geef alleen toegang tot C-17 vóór T en vanaf T+60 tot T+900
seconden. Laat de eigenaar het recht op T+120 intrekken. De workflow leest
alleen. Controleer als eigenaar beide bestanden voor en na de proef om
verwijdering uit te sluiten. Verwijder het tijdelijke GitHub-geheim, de
bestanden en de bucket. Controleer daarna de ontkoppeling van de facturering.
We voltooiden deze controles om 10:59:23 UTC.

## AWS IAM-beleidssimulatie

Op 15 december 2026 UTC stuurde AWS CLI 2.44.0 vijf fictieve gevallen naar de
[beleidssimulator van AWS IAM][iam]. Het beleid staat `s3:GetObject` toe voor één
bestand vanaf 10:00 tot 10:10 exclusief. De tijdstippen hieronder zijn testinvoer.

| Gesimuleerd tijdstip (UTC) | C-17 | C-18 |
| --- | --- | --- |
| 09:59:59 | implicitDeny | implicitDeny |
| 10:00:00 | allowed | implicitDeny |
| 10:05:00 | allowed | implicitDeny |
| 10:05:00 met een expliciete weigering | explicitDeny | implicitDeny |
| 10:10:00 | implicitDeny | implicitDeny |

Op 16 december 2026 UTC herhaalden we de tien leescontroles. Alle uitkomsten kwamen
overeen met de tabel. Om 10:05:00 op de gesimuleerde klok kon de taak C-17 lezen.
Kon de taak met hetzelfde beleid ook een van de rapporten overschrijven of verwijderen?

| Handeling om 10:05:00 | C-17 | C-18 |
| --- | --- | --- |
| `s3:PutObject` | implicitDeny | implicitDeny |
| `s3:DeleteObject` | implicitDeny | implicitDeny |

Gebruik een aangemeld AWS CLI-profiel met `iam:SimulateCustomPolicy`. Vul in deze
opdracht je eigen labprofiel en de regio van je project in.

```sh
python3 aws_simulation.py --profile my-lab --region eu-north-1
```

Het [script](aws_simulation.py) controleert beide resultaten in `ResourceSpecificResults`.
De overkoepelende weigering kan verhullen dat C-17 wel is toegestaan.
De simulatie maakt geen bucket, koppelt geen beleid en meet geen intrekkingstijd.

## Amazon S3

Op 17 december 2026 gebruikte [uitvoering 50058669772](https://github.com/oomny-nl/identity-workloads/actions/runs/50058669772)
op `6a66a2e` AWS CLI 2.42.5. CloudTrail registreerde om 13:00:35 UTC één
GitHub-sessie via OIDC van 900 seconden. De tijdelijke rol mocht alleen C-17 lezen.

| UTC | Toegangsregel | C-17 | C-18 |
| --- | --- | --- | --- |
| 13:00:38 | Eerste termijn | Inhoud klopt | AccessDenied |
| 13:02:00 | Verlopen om 13:01:48 | AccessDenied | AccessDenied |
| 13:03:10 | Opnieuw geldig na 13:02:48 | Inhoud klopt | AccessDenied |
| 13:04:30 | Beleid verwijderd om 13:03:54 | AccessDenied | AccessDenied |

De laatste meting volgde 36 seconden nadat AWS de verwijdering bevestigde.
Het precieze omslagpunt is onbekend. De tweede termijn zou anders tot 13:15:08
lopen. De eigenaar controleerde beide bestanden opnieuw vóór het opruimen.
De eerste poging stopte vóór de meting doordat twee instellingen ontbraken
in de aangeroepen workflow.

### De S3-proef herhalen

1. Gebruik in `eu-north-1` één besloten bucket met S3 Standard en alle vier de
   blokkades voor publieke toegang. Plaats alleen `C-17.csv` en `C-18.csv` en
   controleer beide als eigenaar. De eerste regel is `case,total`, de tweede
   `C-17,17` of `C-18,18`. Sluit beide regels af met LF.
2. Maak een aparte rol met naam `iam2027-s3-` en 14 willekeurige hexadecimale
   tekens in kleine letters. Hergebruik alleen de provider en de
   [vertrouwensvoorwaarden](#de-aws-proef-herhalen) met
   workflow `Check synthetic reports` en taakverwijzing
   `OWNER/REPO/.github/workflows/aws-files.yml@refs/heads/main`.
   Sta uitsluitend `s3:GetObject` toe voor de exacte object-ARN van C-17.
3. Kies een eindtijd T ongeveer twee minuten vooruit. Geef via `aws:CurrentTime`
   toegang vóór T en opnieuw na T+60 s tot T+800 s. Bewaar `ROLE_ARN` en
   `LAB_STORE` als geheimen van de GitHub-omgeving. De bucketnaam begint met
   `iamlab` gevolgd door 3 tot 18 kleine letters of cijfers. Laat `FEDERATION_ROLE_ARN` staan.
4. Start [cloud.yml](.github/workflows/cloud.yml) op de private `main` met
   `platform=aws` en T als `access_deadline` in Unix-seconden. Verwijder het inlinebeleid
   rond T+125 s. Vergelijk het tijdstip van de AWS-bevestiging met de laatste
   [meting](aws_windows.py). Een overgeslagen taak levert geen bewijs.
5. Verwijder ook bij fouten beide tijdelijke geheimen, het beleid en de rol.
   Controleer als eigenaar beide bestanden opnieuw en verwijder ze met de bucket.
   Voor S3 kunnen kosten gelden.

## Azure Blob Storage

Op 17 december 2026 gebruikte [uitvoering 50048553343](https://github.com/oomny-nl/identity-workloads/actions/runs/50048553343)
op `312ad75` GitHub OIDC, een beheerde identiteit en één opslagtoken.
Beide bestanden zijn gecontroleerd voordat het tijdelijke schrijfrecht verdween.
De leesrol gold alleen voor de container reports. De voorwaarde sloot het opvragen
van de bestandslijst uit en vereiste het exacte bestandspad.

| UTC | Meetmoment | C-17 | C-18 |
| --- | --- | --- | --- |
| 12:04:50 | Eerste periode | 200 | 403 |
| 12:06:50 | Eerste periode eindigde om 12:06:39 | 403 | 403 |
| 12:07:59 | Tweede periode begon om 12:07:39 | 200 | 403 |
| 12:09:52 | Verwijdering van de rol bevestigd om 12:08:48 | 403 | 403 |

Beide succesvolle antwoorden kwamen byte voor byte overeen met het testbestand.
Alle weigeringen gaven `AuthorizationPermissionMismatch` via Blob-API `2023-11-03`.
De laatste weigering is 64 seconden na bevestiging gemeten, ruim voor het einde
van de tweede periode om 12:21:39. Het precieze omslagmoment is onbekend.
Beide perioden lagen vooraf vast. De beheerder trok de rol tijdens de tweede
periode in. De testomgeving, federatie, identiteit en opslag zijn verwijderd.

## AWS-federatie

Kan een tweede taak op dezelfde branch dezelfde rol gebruiken? Tijdens de
[proef op 16 december 2026](https://github.com/oomny-nl/identity-workloads/actions/runs/49875868044)
op commit `e19c5ec` voerden beide taken [dezelfde controle](aws_federation.py) uit
in `eu-north-1`.

| UTC | GitHub-taak | Antwoord van AWS STS |
| --- | --- | --- |
| 18:46:14 | Herbruikbare workflow | `GetCallerIdentity` bevestigde de verwachte rol en sessie. |
| 18:46:29 | Rechtstreekse taak | `AssumeRoleWithWebIdentity` gaf `AccessDenied`. |

### Wanneer weigerde AWS de sessie?

De [tweede proef](https://github.com/oomny-nl/identity-workloads/actions/runs/49888351412)
op 16 december 2026 gebruikte commit `2198a6e`. De taak vroeg 900 seconden aan
en riep rond de eindtijd tweemaal `GetCallerIdentity` aan met dezelfde tijdelijke
aanmeldgegevens.

| UTC | Waarneming |
| --- | --- |
| 19:59:49 | STS bevestigde de verwachte rol en sessie. |
| 20:00:48 | Eindtijd die STS bij uitgifte van de sessie opgaf. |
| 20:01:49 | STS weigerde de sessie met `ExpiredToken`. |

Het omslagpunt ligt tussen de twee metingen, ongeveer twee minuten uit elkaar.
De rechtstreekse taak kreeg opnieuw `AccessDenied`. Beide proeven lieten S3
ongemoeid. Bij een time-out, ontbrekende rolverwijzing of ongeldig token faalt de proef.

### De AWS-proef herhalen

1. Maak in een besloten labrepository de omgeving `aws` aan. Sta alleen de branch
   `main` toe. Vraag het eerste deel van het onderwerp op met
   `gh api repos/OWNER/REPO/actions/oidc/customization/sub --jq .sub_claim_prefix`.
   Dit voorbeeld gebruikt de standaardindeling met onveranderlijke ID’s.
2. Registreer `https://token.actions.githubusercontent.com` als OIDC-provider in IAM
   met doelgroep `sts.amazonaws.com`. Maak de aparte rol `iam2027-github-federation`.
   Koppel één rechtenbeleid dat alle handelingen op alle middelen expliciet weigert.
3. Vertrouw alleen deze provider voor `sts:AssumeRoleWithWebIdentity`. Gebruik
   `StringEquals` voor alle [voorwaarden][aws] uit de tabel. Zet
   `token.actions.githubusercontent.com:` vóór elke sleutel. Vul je eigen waarden in.
4. Bewaar de ARN van de rol als `FEDERATION_ROLE_ARN` bij de geheimen van de
   GitHub-omgeving. De [aanroepende workflow](.github/workflows/aws.yml) geeft die
   naam expliciet door aan de [herbruikbare workflow](.github/workflows/aws-identity.yml).
   Er is geen vaste AWS-toegangssleutel nodig.
5. Start als aangewezen gebruiker **Verify AWS federation** handmatig op `main`.
   Controleer beide resultaten in de logboeken. Een overgeslagen taak telt niet mee.
6. Vink voor de vervalproef `measure_expiry` aan. De taak bewaart dezelfde
   sessiegegevens in het werkgeheugen en herhaalt `GetCallerIdentity` ongeveer
   een minuut vóór en na het door STS opgegeven vervaltijdstip. Alleen
   `ExpiredToken` telt als bewijs. De proef duurt ongeveer 16 minuten op een
   standaardrunner en doet geen S3-aanvragen.

| Sleutel | Vereiste waarde |
| --- | --- |
| `aud` | `sts.amazonaws.com` |
| `sub` | `PREFIX:environment:aws` |
| `repository` | `OWNER/REPO` |
| `repository_id`, `repository_owner_id`, `actor_id` | De bijbehorende numerieke GitHub-ID’s |
| `ref` | `refs/heads/main` |
| `environment` | `aws` |
| `workflow` | `Verify AWS federation` |
| `job_workflow_ref` | `OWNER/REPO/.github/workflows/aws-identity.yml@refs/heads/main` |

[aws]: https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_iam-condition-keys.html

## De Google-identiteit controleren

1. Gebruik een besloten labrepository. Maak een eigen
   [Google OIDC-provider][wif]
   voor `https://token.actions.githubusercontent.com`. Koppel `google.subject=assertion.sub`
   en `attribute.repository_id=assertion.repository_id`.
2. Controleer de numerieke ID's van eigenaar, repository en uitvoerder, de repositorynaam
   en de besloten zichtbaarheid. Vereis `workflow_dispatch`, `refs/heads/main`, omgeving
   `google` en precies `OWNER/REPO/.github/workflows/google.yml@refs/heads/main` als
   `workflow_ref`. Bij publicatie stopt de toegang tot dit besloten lab.
3. Geef alleen de identiteiten met deze repository-ID in de pool de rol
   `roles/iam.workloadIdentityUser` op één serviceaccount zonder eigen sleutel.
   Voor deze controle zijn geen opslagrechten nodig.
4. Sla in de GitHub-omgeving `google` de volledige providernaam op in `PROVIDER` en het
   e-mailadres van het serviceaccount in `SERVICE_ACCOUNT`. Gebruik omgevingsgeheimen
   om beide waarden in de logboeken af te schermen. Upload nooit een accountsleutel.
5. Start [Check Google federation and reports](.github/workflows/google.yml) op `main`
   met `federation_only` aangevinkt. Controleer de uitwisseling en het opruimen.
   Een overgeslagen bestandscontrole bewijst geen leesrecht.
6. Laat voor de vervalproef `federation_only` aan en vink ook `measure_expiry` aan.
   De workflow vraagt een token voor 600 seconden aan en roept IAM `testIamPermissions`
   twee keer aan met 660 seconden ertussen. Het token wordt niet vernieuwd.
   Controleer of na HTTP 200 een HTTP 401 met `UNAUTHENTICATED` volgt.
   Alleen de afzonderlijke regel `ACCESS_TOKEN_EXPIRED` bevestigt dat Google
   het verlopen van het token als reden gaf. Deze proef gebruikt ongeveer
   11 minuten op de runner en doet geen opslagaanvragen.

### Vervalt het bestandsrecht terwijl het token geldig blijft?

Zet voor deze optionele proef beide vinkjes in `google.yml` uit. Vul bij
`access_deadline` een Unix-tijdstip T in, ongeveer drie minuten in de toekomst.
Zet de naam van de besloten testbucket in het omgevingsgeheim `LAB_STORE`.
Controleer als eigenaar beide bestanden. Geef het federatieve account alleen
leesrecht op C-17 tot T en van T+60 tot T+900 seconden. Verwijder deze
toewijzing op T+120 en noteer het tijdstip. Laat beide bestanden staan tot
de taak klaar is. Controleer ze dan nogmaals als eigenaar vóór het opruimen.
De taak zelf kan geen rechten wijzigen.

De runner gebruikt steeds hetzelfde token. C-17 moet bij aanvang en op T+70
de verwachte inhoud geven, op T+10 en T+225 een HTTP 403. C-18 moet alle
vier keer HTTP 403 geven. Vergelijk de laatste weigering met het tijdstip
van intrekking. Een tokenfout of ontbrekend bestand laat de proef mislukken.
Verwijder daarna de bucket en het tijdelijke geheim. Laat het veld leeg
voor de oorspronkelijke controles.

### Wanneer weigerde Google het token?

Op 16 december 2026 vroeg de [GitHub-taak met federatie][expiry] één token voor
600 seconden aan met Google Cloud SDK 594.0.1. De [controle](google_expiry.py)
hield het token in het werkgeheugen.

| UTC | Antwoord van Google IAM |
| --- | --- |
| 19:25:30 | HTTP 200 bij de eerste aanvraag |
| 19:36:30 | HTTP 401 met `ACCESS_TOKEN_EXPIRED` bij dezelfde aanvraag |

Er zaten 660 seconden tussen de metingen. Het precieze vervaltijdstip is niet gemeten.
De facturering bleef ontkoppeld. De taak sloeg de opslagstap over. Deze proef toont
dus niet hoe snel het intrekken van een bestandsrecht doorwerkt.

[expiry]: https://github.com/oomny-nl/identity-workloads/actions/runs/49884109734

## De gecombineerde bestandsproef uitvoeren

Gebruik voor S3 met een tijdslimiet de [aparte instructies](#amazon-s3).
De eenmalige AWS-controle hieronder gebruikt een directe taak met andere
vertrouwensvoorwaarden.

Maak twee besloten testbestanden `C-17.csv` en `C-18.csv`. Het eerste bevat
`case,total\nC-17,17\n` met LF-regeleinden. Controleer vooraf beide bestanden.
Geef de workflow uitsluitend leesrecht op C-17. Kies als opslagnaam iamlab gevolgd door 3 tot 18 kleine
letters of cijfers. Gebruik in Azure de container reports, in AWS en Google de hoofdmap van de bucket.

| GitHub-omgeving | OIDC | GitHub-instellingen |
| --- | --- | --- |
| azure | Federatieve identiteit | CLIENT_ID, TENANT_ID, SUBSCRIPTION_ID, LAB_STORE |
| aws | IAM-rol | ROLE_ARN, REGION, LAB_STORE |
| google | Workload Identity Federation | Geheimen PROVIDER, SERVICE_ACCOUNT, LAB_STORE |

Beperk de koppeling tot deze repository en de gekozen omgeving. Laat alleen main toe.
Controleer eerst kosten en rechten. Vul voor Google de bucketnaam in bij `LAB_STORE`
en vink `federation_only` uit. Gebruik voor AWS en Azure **Check synthetic reports**
in een besloten kopie. Bewaar identificaties en `LAB_STORE` als geheimen van de gekozen
GitHub-omgeving en gebruik een variabele voor `REGION`. GitHub geeft per taak een OIDC-token uit.
Bewaar de link naar de geslaagde uitvoering en de samenvatting. Die vermeldt het platform,
de CLI-versie, de UTC-tijd, de commit, het uitvoeringsnummer, de poging en beide beslissingen.
Accountnamen en opslaglocaties blijven buiten de samenvatting. Een ontbrekend bestand, een
onverwacht antwoord of onjuiste inhoud laat de controle falen. Houd ruwe logboeken privé.
Meet het verlopen en intrekken van rechten apart. Verwijder testrechten en bestanden na afloop.

### Afloop en intrekking in Azure controleren

Vul bij `access_deadline` een Unix-tijdstip T in, ongeveer vier minuten in de toekomst.
Beperk Storage Blob Data Reader tot de container reports. Sluit het opvragen van de
bestandslijst uit. Sta alleen het exacte pad `C-17.csv` toe vóór T of tussen T+60 en
T+900 seconden. Verwijder de roltoewijzing op T+125 en noteer de werkelijke UTC-tijd.
De runner gebruikt één token. Hij controleert beide bestanden vóór afloop, op T+10 en T+80
en vanaf T+160 tot de eerste expliciete weigering vóór T+720. Vergelijk die weigering
met het verwijderingslog. De meetmomenten geven geen exacte doorlooptijd.
Verwijder de federatie en de testmiddelen ook als de proef mislukt.

[wif]: https://docs.cloud.google.com/iam/docs/workload-identity-federation-with-deployment-pipelines
[iam]: https://docs.aws.amazon.com/cli/latest/reference/iam/simulate-custom-policy.html
