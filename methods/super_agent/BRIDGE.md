# DSH benchmark bridge

GAIA and MASBench send questions to `POST /orchestrator/api/benchmark/tasks`.
The official DSH source at the revision below does not expose that endpoint.
This repository distributes the local evaluation changes as
[`patches/benchmark-bridge.patch`](patches/benchmark-bridge.patch), while the
official implementation and dependencies remain installed separately.
MAC-Bench's separate official Superagent adapter does not use this patch.

## Install on the fixed upstream version

From this evaluation repository, with Python 3 and Git available:

```sh
git clone https://github.com/deepseek-ai/dsh-superagent-prototype.git /path/to/dsh-superagent
git -C /path/to/dsh-superagent checkout 8c32a9dc5d72c033816c6a8110b37f40cf94fba4
python3 methods/super_agent/apply_bridge.py /path/to/dsh-superagent --check
python3 methods/super_agent/apply_bridge.py /path/to/dsh-superagent
```

The installer checks the revision, patch checksum and applicability. It refuses
conflicting tracked edits and recognizes an already applied patch. It does not
install packages, change credentials, start a service or launch paid model calls.
Use a separate checkout if your current runtime contains other edits.
The patch and its base revision are recorded in [`bridge-lock.json`](bridge-lock.json).

Install Node.js and pnpm according to the upstream requirements, then:

```sh
cd /path/to/dsh-superagent
pnpm install --frozen-lockfile
pnpm typecheck
pnpm exec vitest run tests/http.spec.ts tests/environment.spec.ts tests/bundle-patch.spec.ts tests/tools.spec.ts
pnpm build
```

## Configure a new evaluation service

Install the DSH CLI using the external repository's `docs/006-deployment.md`.
The pinned upstream guide specifies `@deepseek-ai/dsh@0.2.1-rc.3`.
Use a fresh DSH home for a new experiment; keep that same home when resuming it.
For example, after replacing the absolute paths:

```sh
export DSH_HOME=/absolute/path/to/new-experiment/dsh-home
dsh superagent --from-default-profile web --dump-config > /dev/null
dsh plugin --profile superagent add link:/path/to/dsh-superagent
```

Run the profile-creation command only for a NEW profile: upstream documents that
repeating it replaces the profile configuration. For the new profile, use
[`config/profile.cordis.patch.example.yml`](config/profile.cordis.patch.example.yml)
as `$DSH_HOME/profiles/superagent/cordis.patch.yml`, replacing `stateDir` with a
fresh absolute directory. Merge the entries if configuring an existing profile.
This enables the benchmark plugin and disables GitHub and Feishu plugins.
No GitHub account or target repository is required for GAIA/MASBench execution.

Configure your provider and model through DSH in this dedicated home. Supply API
keys through your local credential store; no credentials are included here.
Start the service with `dsh --profile superagent --no-open`. In its panel:

1. Enable the benchmark Source if it is disabled in persisted settings.
2. In Policy, add `runner` to the benchmark Source's allowed callers.
3. Configure the router/Eval and worker/Execution models, and set Execution's
   `maxWorkers` to the intended worker capacity. Adapter concurrency controls
   submitted questions; it cannot increase this service-side capacity.
4. For benchmark-only work, leave the repository prepare command empty and use
   a dedicated execution directory. Ensure processing is not paused.

Read-only checks (they do not submit questions or consume model tokens):

```sh
curl --fail -H 'x-orchestrator-request: 1' http://127.0.0.1:3082/orchestrator/api/state
curl --fail -H 'x-orchestrator-request: 1' http://127.0.0.1:3082/orchestrator/api/settings
```

Check setup readiness, pause state, enabled sources and the allowed `runner` in
the responses. Then use the [GAIA](../../benchmarks/gaia/README.md) or
[MASBench](../../benchmarks/masbench/README.md) adapter with explicit data paths,
service URL, time limit and output location.

## Scope and reproducibility

The bridge converts only `run_id`, `task_id` and `prompt` into a benchmark
Trigger and submits it through normal intake, routing, worker execution and
reporting. The existing thread/ticket inspection and stop endpoints are reused.
It also permits startup with GitHub disabled and packages the benchmark plugin
as a build entry. Tests cover caller authorization, duplicate/conflicting IDs,
rejection of extra request fields, bundle wiring and GitHub-free worker setup.
The patch preserves the upstream MIT license in the external checkout.

This packages the existing local runtime changes, plus regression tests; it is
not a claim that every historical experiment used exactly this revision.
It does not add token accounting, web search credentials, network retry logic,
or filesystem isolation. A fresh DSH home prevents reuse of old session state
but does not stop tools from reading other files. Isolate reference answers,
old results and other sessions from the worker environment separately; review
the existing macOS isolation helper before using it with external data paths.

Validation for this release: clean patch application and reversal, TypeScript
typecheck, the four test files above, and a production build on the pinned
upstream source using the locally installed dependencies. No new GAIA/MASBench
model run was performed as part of packaging this patch.
