# Which report can the job read?

[Back to the lab](../README.md) · [Recording · 64 s](identity-workloads.en.mp4)

Lindevoort   /   Local run · synthetic case · paced replay

| Step | Event | Result | Detail |
| --- | --- | --- | --- |
| 1 | Assigned report processed. | ALLOW | `report-job / read / C-17.csv / file_assignment` |
| 2 | A second report is outside scope. | DENY | `report-job / read / C-18.csv / file_assignment` |
| 3 | Owner missing. Review required. | DENY | `old-export / read / C-18.csv / owner_review` |
| 4 | The access window ended. | DENY | `report-job / read / C-17.csv / file_assignment` |
| 5 | Even within the window, removal takes effect. | DENY | `report-job / read / C-17.csv / file_assignment` |
