# Welk rapport mag de taak lezen?

[Terug naar de demo](../README.nl.md) · [Opname · 64 s](identity-workloads.nl.mp4)

Lindevoort   /   Lokale test · fictieve casus · vertraagde weergave

| Stap | Gebeurtenis | Uitkomst | Detail |
| --- | --- | --- | --- |
| 1 | Toegewezen rapport verwerkt. | JA | `rapporttaak / lezen / C-17.csv` |
| 2 | Een tweede rapport valt buiten de opdracht. | NEE | `rapporttaak / lezen / C-18.csv` |
| 3 | Eigenaar ontbreekt. Herbeoordeling nodig. | NEE | `oude exporttaak / eigenaar controleren` |
| 4 | De toegangstermijn is voorbij. | NEE | `rapporttaak / C-17.csv / termijn verstreken` |
| 5 | Ook binnen de termijn werkt intrekking. | NEE | `rapporttaak / C-17.csv / recht ingetrokken` |
