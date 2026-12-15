# Synthetic report check

[ Nederlands ](CLOUD.nl.md)

**Implemented, no provider run yet.** The local tests replace only the cloud CLI boundary.
The manual workflow reads existing objects in an isolated sandbox. It creates no resources.
A successful provider check covers the file boundary, not expiry or deprovisioning.

Prepare two synthetic objects named `C-17.csv` and `C-18.csv`. The first must contain
`case,total\nC-17,17\n` with LF newlines. Verify both objects independently before the run.
Grant the workflow identity read access to C-17 only. Use a store named iamlab plus 3 to
18 lowercase letters or digits. Use the reports container on Azure. Use the bucket root on
AWS or Google. Keep the two fixtures private.

| GitHub environment | OIDC setup | Environment variables |
| --- | --- | --- |
| azure | [Federated identity](https://learn.microsoft.com/entra/workload-id/workload-identity-federation) | CLIENT_ID, TENANT_ID, SUBSCRIPTION_ID, LAB_STORE |
| aws | [IAM role](https://docs.github.com/en/actions/how-tos/secure-your-work/security-harden-deployments/oidc-in-aws) | ROLE_ARN, REGION, LAB_STORE |
| google | [Workload Identity Federation](https://docs.cloud.google.com/iam/docs/workload-identity-federation-with-deployment-pipelines) | PROVIDER, SERVICE_ACCOUNT, LAB_STORE |

Bind federation to this repository and the selected environment. Restrict deployments to main.
After confirming cost limits and permissions, select **Actions → Check synthetic reports → Run workflow**.
Keep the link to the successful run and its summary. The summary records the platform, CLI
version, UTC time, commit, run, attempt and both file decisions. It omits account and storage
names. A missing file, unexpected response or wrong content fails the check. Keep raw logs private.
Verify expiry and revocation separately before making claims about them. Remove the fixture
permissions and files when the lab ends.
