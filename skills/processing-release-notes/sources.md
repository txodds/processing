# Evidence for Processing Team releases

Start with the Jira release and issue list for the PT project. Compare deployed or published revisions using GitHub or the local repository with the appropriate upstream refs. Verify the Jira keys in Fix Version, PR titles, PR descriptions and commit messages. A search by `updated` is useful for discovery, with delivery refs defining release membership. For an existing version, search by the verified Jira version ID or exact name.

## TXPricing

- GitHub [releases](https://github.com/txodds/txpricing/releases) identify build tags. The [CI/CD workflow](https://github.com/txodds/txpricing/blob/main/.github/workflows/cicd.yml) handles Dev and UAT. Check the rollout and later rollback steps before reporting a UAT version.
- For production, use [Deploy Release](https://github.com/txodds/txpricing/actions/workflows/manual-deploy.yml). Verify the `version` input and confirm that `environment` is `prod`. The workflow updates `argocd/prod/txpricing-prod-deployment.yaml` and waits for the expected version and health. Manifest history records promotion intent and helps locate runs. A current runtime version confirms what's running now and needs a dated record for historical claims.
- Use wording such as `TXPricing Release: Version 1.0.326. 17/11/26` when it matches the release series. Keep the `v` prefix when referring to Git tags.

## Elite Vision

- [lacerta-pricing-ui](https://github.com/txodds/lacerta-pricing-ui) has independent build tags, release branches and environment image promotion history under `argocd/<environment>/pricing-depl.yaml`. Its [build workflow](https://github.com/txodds/lacerta-pricing-ui/blob/main/.github/workflows/build-and-push.yaml) publishes an image. Check rollout evidence for the image promoted to the target environment.
- [ui-connector](https://github.com/txodds/ui-connector) has its own tags and deployment manifests under `argocd/<environment>/ui-connector-<environment>-deployment.yaml`. The [production workflow](https://github.com/txodds/ui-connector/actions/workflows/deploy-prod.yml) updates the desired image. Look for a successful ArgoCD sync or a verified runtime record to confirm it rolled out.
- Changes to generated market ConfigMaps can ship separately from a UI image, including per-environment changes driven by the [catalogue workflow](https://github.com/txodds/alps-market-catalogue/blob/main/.github/workflows/push-ui-market-config.yml). Follow the resulting UI PR and the relevant environment's config and rollout. Describe customer-facing visibility in Elite Vision and catalogue tooling in Internal Tools. Cross-reference shared issues as needed.
- For a UI-led release, follow the existing Jira line, for example `TX Elite Vision (UI) Release: Version v1.10.10. 09/11/26`. Include the connector version and date in the description when that component changed.

## Internal Tools

- [alps-market-catalogue](https://github.com/txodds/alps-market-catalogue) publishes an OCI artifact via [Publish catalogue](https://github.com/txodds/alps-market-catalogue/actions/workflows/publish-catalogue.yml). Confirm the immutable revision or digest from the successful publish step. A publish can succeed without a dashboard deploy, and a new revision can have identical market content. Group meaningful catalogue and handler changes together and identify any separately released tooling change.
- [alps-market-dashboard](https://github.com/txodds/alps-market-dashboard) can rebuild the same app revision with a newer catalogue. Use the [Deploy workflow](https://github.com/txodds/alps-market-dashboard/actions/workflows/deploy.yml), `k8s/deployment.yaml` history and the ArgoCD rollout or runtime records to verify the app commit and catalogue revision independently. The image's catalogue suffix can identify content rather than the catalogue commit. Use the workflow's OCI revision metadata for the exact catalogue SHA.
- Give each component's previous and target release ref. When only one changed, label the other unchanged if verified. When dashboard adoption of a published catalogue is unverified, report publication with rollout pending or unverified.

## Read-only GitHub queries

Use authenticated `gh` when a GitHub connector cannot return the evidence. Set `repo` to the org/repo slug and `base` and `target` to immutable SHAs or verified tags. Set `manifest` and `branch` to the applicable environment manifest and its deployment branch. Quote the endpoints to keep the shell from expanding them.

```sh
gh api --paginate "repos/$repo/compare/$base...${target}?per_page=100" \
  --jq '.commits[] | [.sha, (.commit.message | split("\n")[0])] | @tsv'
gh api --paginate "repos/$repo/commits?sha=$branch&path=${manifest}&per_page=100" \
  --jq '.[] | [.sha, .commit.committer.date, (.commit.message | split("\n")[0])] | @tsv'
```

A comparison reported as diverged calls for checking branch history and patch-equivalent backports. For large ranges, bound the manifest history by the relevant evidence dates, use a local `git log` over exact refs when needed and confirm associated PRs rather than counting merges by date alone. Link to the exact compared refs and the specific run, manifest commit or rollout record.
