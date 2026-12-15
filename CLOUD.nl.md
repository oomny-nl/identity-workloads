# Controle met fictieve rapporten

[English](CLOUD.md)

**Geïmplementeerd, nog niet uitgevoerd bij een leverancier.** De lokale tests bootsen de cloud-CLI na.
De handmatige workflow leest bestaande bestanden in een afzonderlijk lab. Hij maakt geen infrastructuur.
De controle gaat over bestandstoegang. Vervaldatum en intrekking vragen een aparte cloudmeting.

Maak twee besloten testbestanden `C-17.csv` en `C-18.csv`. Het eerste bevat
`case,total\nC-17,17\n` met LF-regeleinden. Controleer vooraf beide bestanden.
Geef de workflow uitsluitend leesrecht op C-17. Kies als opslagnaam iamlab gevolgd door 3 tot 18 kleine
letters of cijfers. Gebruik in Azure de container reports, in AWS en Google de hoofdmap van de bucket.

| GitHub-omgeving | OIDC | Omgevingsvariabelen |
| --- | --- | --- |
| azure | Federatieve identiteit | CLIENT_ID, TENANT_ID, SUBSCRIPTION_ID, LAB_STORE |
| aws | IAM-rol | ROLE_ARN, REGION, LAB_STORE |
| google | Workload Identity Federation | PROVIDER, SERVICE_ACCOUNT, LAB_STORE |

Beperk de koppeling tot deze repository en de gekozen omgeving. Laat alleen main toe.
Controleer eerst kosten en rechten. Start via **Actions → Check synthetic reports → Run workflow**.
Bewaar de link naar de geslaagde uitvoering en de samenvatting. Die vermeldt het platform,
de CLI-versie, de UTC-tijd, de commit, het uitvoeringsnummer, de poging en beide beslissingen.
Accountnamen en opslaglocaties blijven buiten de samenvatting. Een ontbrekend bestand, een
onverwacht antwoord of onjuiste inhoud laat de controle falen. Houd ruwe logboeken privé.
Meet het verlopen en intrekken van rechten apart. Verwijder testrechten en bestanden na afloop.
