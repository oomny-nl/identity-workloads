# Synthetic report check

[ Nederlands ](CLOUD.nl.md)

## What Google verified

On 15 December 2026 at 23:36 UTC, one [GitHub job](.github/workflows/google.yml) completed
both checks. Google accepted the GitHub identity, then allowed the job to read only C-17.
The owner had already downloaded both private objects and verified their contents.

| Combined run · `f5a9a25` · Google Cloud SDK 594.0.1 | Result |
| --- | --- |
| Workload Identity Federation | The job obtained temporary access without a stored account key. |
| `C-17.csv` | Exact byte match. |
| `C-18.csv` | HTTP 403. No local copy was created. |
| Cleanup | Removed the grant, both objects, bucket and temporary GitHub setting. |

The lab's billing account was unlinked and the project was checked again at 23:37 UTC.
The service account remains available for federation checks without storage access.

### Separate checks on the same day

| Test | Result |
| --- | --- |
| Storage · SDK 595.0.0 · `2920a74` | Both objects existed. Both returned 403 before the grant. |
| Active grant | C-17 matched the expected bytes. C-18 returned 403. |
| Expiry and early revocation | Both files returned 403 after each event. |
| Federation · SDK 594.0.1 · `4b381c1` | Google rejected the mismatched workflow path. |
| Approved path | Google denied the first exchange. The same policy allowed the next one. |

### One token, four checks

On 17 December 2026, [run 50035754078](https://github.com/oomny-nl/identity-workloads/actions/runs/50035754078)
at `ee49ef0` used [one token](google_windows.py) for all four pairs of reads.
Every 200 required an exact byte match. Each media denial also required
HTTP 403 and `forbidden` from the metadata endpoint.

| UTC | C-17 | C-18 |
| --- | ---: | ---: |
| 10:51:54 | 200 | 403 |
| 10:55:21 | 403 | 403 |
| 10:56:20 | 200 | 403 |
| 10:58:55 | 403 | 403 |

To repeat this within the approved lab, set `access_deadline` to a Unix
timestamp T about 220 seconds ahead and disable both other switches. Limit
the grant to C-17 before T and from T+60 up to T+900 seconds. The owner
must remove the grant at T+120. The workflow only reads. Verify both
objects as owner before and after the checks to rule out deletion.
Remove the temporary secret, objects and bucket, then verify billing is
unlinked. We completed these checks at 10:59:23 UTC.

## AWS IAM policy simulation

On 15 December 2026 UTC, AWS CLI 2.44.0 sent five synthetic cases to the
[AWS IAM policy simulator][iam]. The policy permits `s3:GetObject` for one object
from 10:00 up to, but excluding, 10:10. The clock values below are test inputs.

| Simulated time (UTC) | C-17 | C-18 |
| --- | --- | --- |
| 09:59:59 | implicitDeny | implicitDeny |
| 10:00:00 | allowed | implicitDeny |
| 10:05:00 | allowed | implicitDeny |
| 10:05:00 with an explicit deny | explicitDeny | implicitDeny |
| 10:10:00 | implicitDeny | implicitDeny |

On 16 December 2026 UTC we repeated all ten read decisions. Each matched the table.
At 10:05:00 on the simulated clock, C-17 was readable. Could the same workload
overwrite or delete either report under that policy?

| Action at 10:05:00 | C-17 | C-18 |
| --- | --- | --- |
| `s3:PutObject` | implicitDeny | implicitDeny |
| `s3:DeleteObject` | implicitDeny | implicitDeny |

Use an authenticated AWS CLI profile with `iam:SimulateCustomPolicy`. Substitute your
lab profile and its supported region in this command.

```sh
python3 aws_simulation.py --profile my-lab --region eu-north-1
```

The [script](aws_simulation.py) checks both entries in `ResourceSpecificResults`.
An aggregate denial alone can hide a successful decision for C-17.
The simulation creates no bucket, attaches no policy and measures no revocation delay.

## Amazon S3

On 17 December 2026 [run 50058669772](https://github.com/oomny-nl/identity-workloads/actions/runs/50058669772)
at `6a66a2e` used AWS CLI 2.42.5. CloudTrail recorded one 900-second GitHub
OIDC session at 13:00:35 UTC. Its temporary role could only read C-17.

| UTC | Policy state | C-17 | C-18 |
| --- | --- | --- | --- |
| 13:00:38 | First window | Exact match | AccessDenied |
| 13:02:00 | Expired at 13:01:48 | AccessDenied | AccessDenied |
| 13:03:10 | Reopened after 13:02:48 | Exact match | AccessDenied |
| 13:04:30 | Policy removed at 13:03:54 | AccessDenied | AccessDenied |

The final sample was 36 seconds after AWS acknowledged removal. The exact
transition is unknown. The second window would otherwise have lasted until
13:15:08. The owner verified both files again before cleanup. The first attempt
stopped before sampling because two settings were missing in the called workflow.

### Repeat the S3 test

1. Use a private Standard bucket in `eu-north-1` with all four public access blocks.
   Upload only `C-17.csv` and `C-18.csv` and compare both as the owner. Each contains
   `case,total`, then `C-17,17` or `C-18,18`, both lines ending in LF.
2. Use a separate role named `iam2027-s3-` followed by 14 random lowercase hex digits.
   Reuse only the provider and [trust conditions](#repeat-the-aws-check) with workflow
   `Check synthetic reports` and job reference
   `OWNER/REPO/.github/workflows/aws-files.yml@refs/heads/main`.
   Give this role only `s3:GetObject` for the exact C-17 object ARN.
3. Choose a UTC deadline T about two minutes ahead. Use two allow statements on
   `aws:CurrentTime`, one before T and one after T+60 s and before T+800 s.
   Set environment secrets `ROLE_ARN` and `LAB_STORE` (bucket name beginning with
   `iamlab` plus 3 to 18 lowercase letters or digits). Keep `FEDERATION_ROLE_ARN` separate.
4. Dispatch [cloud.yml](.github/workflows/cloud.yml) on private `main` with
   `platform=aws` and `access_deadline` set to T in Unix seconds. Remove the inline
   policy around T+125 s and record the time AWS acknowledges removal. Compare it
   with the final [sample](aws_windows.py). A skipped job proves nothing.
5. Even on failure, remove both temporary secrets, policy and role. Recheck both
   objects as the owner, then delete them and the bucket. S3 charges may apply.

## Azure Blob Storage

On 17 December 2026 [run 50048553343](https://github.com/oomny-nl/identity-workloads/actions/runs/50048553343)
at `312ad75` used GitHub OIDC, a user-assigned managed identity and one storage token.
Both reports were verified before removing the fixture writer. The reader role covered
only the reports container. Its condition excluded listing and matched the exact path.

| UTC | Decision point | C-17 | C-18 |
| --- | --- | --- | --- |
| 12:04:50 | First window | 200 | 403 |
| 12:06:50 | First window ended at 12:06:39 | 403 | 403 |
| 12:07:59 | Second window opened at 12:07:39 | 200 | 403 |
| 12:09:52 | Role deletion accepted at 12:08:48 | 403 | 403 |

Both successful responses matched the expected bytes. All refusals returned
`AuthorizationPermissionMismatch` using Blob API `2023-11-03`. We observed the
last refusal 64 seconds after removal was acknowledged, well before the second
window ended at 12:21:39. Sampling cannot pinpoint the exact change.
Both windows were scheduled in advance. The operator removed the role early.
The test environment, federation, identity and storage were removed.

## AWS federation

Can a second job on the same branch use the same role? In the
[16 December 2026 run](https://github.com/oomny-nl/identity-workloads/actions/runs/49875868044)
at commit `e19c5ec`, both jobs ran the [same check](aws_federation.py) in `eu-north-1`.

| UTC | GitHub job | AWS STS response |
| --- | --- | --- |
| 18:46:14 | Reusable workflow | `GetCallerIdentity` confirmed the expected role and session. |
| 18:46:29 | Direct job | `AssumeRoleWithWebIdentity` returned `AccessDenied`. |

### When did AWS reject the session?

The [second run](https://github.com/oomny-nl/identity-workloads/actions/runs/49888351412)
on 16 December 2026 used commit `2198a6e`. It requested 900 seconds and called
`GetCallerIdentity` twice around the deadline with the same temporary credentials.

| UTC | Observation |
| --- | --- |
| 19:59:49 | STS confirmed the expected role and session. |
| 20:00:48 | Expiration time supplied by STS when it issued the session. |
| 20:01:49 | STS rejected the session with `ExpiredToken`. |

The two checks were about two minutes apart. The direct job again
received `AccessDenied`. Neither run accessed S3. A timeout, a missing role reference
or an invalid token fails the check.

### Repeat the AWS check

1. In a private lab repository, restrict deployments to the `aws` environment to
   the `main` branch. Get the subject prefix with
   `gh api repos/OWNER/REPO/actions/oidc/customization/sub --jq .sub_claim_prefix`.
   This example uses the default subject with immutable IDs.
2. Register `https://token.actions.githubusercontent.com` as an IAM OIDC provider
   with audience `sts.amazonaws.com`. Use a dedicated role named
   `iam2027-github-federation`. Its only permissions policy explicitly denies
   every action on every resource. Attach no other policies.
3. Trust only that provider for `sts:AssumeRoleWithWebIdentity`. Match all the
   [conditions][aws] below with `StringEquals`. Prefix each key with
   `token.actions.githubusercontent.com:`. Replace placeholders with your own values.
4. Save the role ARN as `FEDERATION_ROLE_ARN` in the GitHub environment's secrets.
   The [caller](.github/workflows/aws.yml) passes that name explicitly to the
   [reusable workflow](.github/workflows/aws-identity.yml). No AWS access key is needed.
5. Run **Verify AWS federation** manually from `main` as the designated user.
   Verify both results in the job logs. A skipped job provides no evidence.
6. To check expiry, select `measure_expiry`. The job keeps the same credentials
   in memory and repeats `GetCallerIdentity` about one minute before and one minute
   after the expiry time returned by STS. Only `ExpiredToken` passes the last check.
   Allow about 16 minutes on a standard runner. This check makes no S3 requests.

| Key | Required value |
| --- | --- |
| `aud` | `sts.amazonaws.com` |
| `sub` | `PREFIX:environment:aws` |
| `repository` | `OWNER/REPO` |
| `repository_id`, `repository_owner_id`, `actor_id` | Respective numeric GitHub IDs |
| `ref` | `refs/heads/main` |
| `environment` | `aws` |
| `workflow` | `Verify AWS federation` |
| `job_workflow_ref` | `OWNER/REPO/.github/workflows/aws-identity.yml@refs/heads/main` |

[aws]: https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_iam-condition-keys.html

## Repeat the Google identity check

1. Use a private lab repository. Configure a dedicated
   [Google OIDC provider][wif]
   for `https://token.actions.githubusercontent.com`. Map `google.subject=assertion.sub`
   and `attribute.repository_id=assertion.repository_id`.
2. Match the numeric owner, repository and operator IDs, repository name and private visibility.
   Require `workflow_dispatch`, `refs/heads/main`, environment `google` and the exact
   `workflow_ref` of `OWNER/REPO/.github/workflows/google.yml@refs/heads/main`.
   Publishing the repository will stop this private lab from authenticating.
3. Give the pool's repository ID principal set `roles/iam.workloadIdentityUser` on one
   keyless service account. This check needs no storage grants.
4. In GitHub's `google` environment, store the full provider resource name in `PROVIDER`
   and the service account email in `SERVICE_ACCOUNT`. Use environment secrets to mask
   both identifiers in logs. Never upload a service account key.
5. Run [Check Google federation and reports](.github/workflows/google.yml) on `main`
   with `federation_only` selected. Check the exchange and cleanup steps. A skipped
   step provides no evidence of file access.
6. To measure expiry, leave `federation_only` on and select `measure_expiry`.
   The workflow requests a 600-second token and calls IAM `testIamPermissions`
   twice, 660 seconds apart, without refreshing it. Look for HTTP 200 followed
   by HTTP 401 `UNAUTHENTICATED`. Only the separate `ACCESS_TOKEN_EXPIRED` line
   confirms that Google explicitly attributed the refusal to expiry.
   This optional check takes about 11 runner minutes and makes no storage requests.

### Does a file grant end while the token is still valid?

For this optional check, clear both checkboxes in `google.yml`. Set `access_deadline`
to a Unix timestamp T about three minutes ahead. Set the environment secret
`LAB_STORE` to the private test bucket. Verify both files as owner first.
Grant the federated account object read access only to C-17 before T and from
T+60 until T+900 seconds. Remove this binding at T+120. Keep both files in
place until the job finishes. Record the removal time and verify both objects
again as owner before cleanup. The job cannot change permissions.

The runner reuses one token. C-17 must return the expected bytes initially
and at T+70. It must return HTTP 403 at T+10 and T+225. C-18 must give HTTP
403 every time. Compare the last refusal with the owner's removal record.
A token failure or missing file fails the job. Remove the bucket and temporary
secret afterwards. Leave the field empty to run the original checks.

### When did Google reject the token?

On 16 December 2026 the [federated job][expiry] requested one 600-second token
with Google Cloud SDK 594.0.1. The [probe](google_expiry.py) kept it in memory.

| UTC | Google IAM response |
| --- | --- |
| 19:25:30 | HTTP 200 on the initial request |
| 19:36:30 | HTTP 401 with `ACCESS_TOKEN_EXPIRED` on the same request |

These are two observations, 660 seconds apart. The precise cutoff was not measured.
Billing stayed disconnected. The job skipped storage, so this run does not show
when a withdrawn file permission takes effect.

[expiry]: https://github.com/oomny-nl/identity-workloads/actions/runs/49884109734

## Run the combined file check

For the timed S3 test, use the [dedicated instructions](#amazon-s3). The one-off
AWS check below uses a direct job with a different trust boundary.

Prepare two synthetic objects named `C-17.csv` and `C-18.csv`. The first must contain
`case,total\nC-17,17\n` with LF newlines. Verify both objects independently before the run.
Grant the workflow identity read access to C-17 only. Use a store named iamlab plus 3 to
18 lowercase letters or digits. Use the reports container on Azure. Use the bucket root on
AWS or Google. Keep the two fixtures private.

| GitHub environment | OIDC setup | GitHub configuration |
| --- | --- | --- |
| azure | [Federated identity](https://learn.microsoft.com/entra/workload-id/workload-identity-federation) | CLIENT_ID, TENANT_ID, SUBSCRIPTION_ID, LAB_STORE |
| aws | [IAM role](https://docs.github.com/en/actions/how-tos/secure-your-work/security-harden-deployments/oidc-in-aws) | ROLE_ARN, REGION, LAB_STORE |
| google | Workload Identity Federation | Secrets PROVIDER, SERVICE_ACCOUNT, LAB_STORE |

Bind federation to this repository and the selected environment. Restrict deployments to main.
Check cost limits and permissions first. For Google, set `LAB_STORE` to the bucket name
and clear `federation_only`. For AWS or Azure, run **Check synthetic reports** with
the selected environment in a private copy. Use environment secrets for identifiers and
`LAB_STORE`, and a variable for `REGION`. GitHub issues the OIDC assertion to a single job.
Keep the link to the successful run and its summary. The summary records the platform, CLI
version, UTC time, commit, run, attempt and both file decisions. It omits account and storage
names. A missing file, unexpected response or wrong content fails the check. Keep raw logs private.
Verify expiry and revocation separately before making claims about them. Remove the fixture
permissions and files when the lab ends.

### Check Azure expiry and removal

Set `access_deadline` to a Unix timestamp T about four minutes ahead. Scope Storage Blob
Data Reader to the reports container. Use an Azure role condition that excludes listing,
matches the exact blob path `C-17.csv` and allows reads only before T or between T+60
and T+900 seconds. Delete the role assignment at T+125 and record the actual UTC time.
The runner reuses one token. It checks both files before expiry, at T+10 and T+80,
then from T+160 until the first explicit denial before T+720. A denial after removal
counts only when corroborated by the deletion record. These are samples, not exact
propagation times. Remove the federation and all test resources even if the run fails.

[wif]: https://docs.cloud.google.com/iam/docs/workload-identity-federation-with-deployment-pipelines
[iam]: https://docs.aws.amazon.com/cli/latest/reference/iam/simulate-custom-policy.html
