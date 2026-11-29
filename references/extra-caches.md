# Optional shared download caches

Reviewed 2026-11-29. Read this only when native caches still leave repeated downloads across isolated containers or machines. These services are optional, open source, and require no cloud account. The recipes below were checked against upstream documentation; they were not installed or load-tested on the user's host.

## Choose by the actual bottleneck

| Situation | First choice | Optional shared service |
|---|---|---|
| One persistent development host | npm/pnpm/Bun and uv/pip native caches | Usually unnecessary |
| Repeated npm downloads from separate workers | Persist each manager's cache; retain lockfiles | Verdaccio, MIT |
| Repeated PyPI downloads from separate workers | Persist uv/pip caches; retain lockfiles | devpi-server, MIT |
| Repeated Debian/Ubuntu package downloads | Existing distribution mirror; persistent APT archives or BuildKit cache mounts | apt-cacher-ng, BSD-4-Clause |

A package proxy saves download work; it does not replace installed environments, compiler caches, or task caches. Measure end-to-end installation time and upstream traffic before adding a daemon. A single host's warm native cache may bypass the proxy entirely. Keep service data persistent and owned by the service user; do not have unrelated service instances write the same database directory.

The examples bind to loopback. Inside a container, `127.0.0.1` means that container, not its host. A service shared with other containers needs a deliberately configured private endpoint and access controls. Do not change the examples to a public listener as a routine optimization.

## Verdaccio: npm registry cache

Use only for a repository whose intended upstream is public npm, or after preserving its existing scoped/private registry mappings. Pinning the maintained 6.x release below requires Node 22 or newer; it is not a claim that 6.x is the newest major. Reuse a suitable existing installation first. Install tooling in a separate directory, never in the application repository:

```bash
ec_verdaccio="${XDG_DATA_HOME:-$HOME/.local/share}/embercache-shared/verdaccio"
mkdir -p "$ec_verdaccio"
# Only when this selected service is missing; inspect node --version first.
npm install --global --prefix "$ec_verdaccio/tool/6.11.3" verdaccio@6.11.3
"$ec_verdaccio/tool/6.11.3/bin/verdaccio" --version
```

Create `$ec_verdaccio/config.yaml` only if absent; merge deliberately if it already exists. `storage` is relative to that configuration file. Empty publication permissions make this a download cache:

```yaml
storage: ./storage
uplinks:
  npmjs:
    url: https://registry.npmjs.org/
packages:
  '@*/*':
    access: $all
    publish: []
    unpublish: []
    proxy: npmjs
  '**':
    access: $all
    publish: []
    unpublish: []
    proxy: npmjs
middlewares:
  audit:
    enabled: true
```

Start in a dedicated foreground terminal; stopping that process stops this service:

```bash
"$ec_verdaccio/tool/6.11.3/bin/verdaccio" \
  --config "$ec_verdaccio/config.yaml" --listen 127.0.0.1:4873
```

For an already intended npm installation, scope the endpoint to the command: `npm ci --prefer-offline --registry=http://127.0.0.1:4873`. **`npm ci` removes the current `node_modules`.** Preserve auditing, lifecycle policy, lockfile integrity and private registries. Existing lockfile tarball URLs may bypass a proxy; inspect actual traffic instead of rewriting the lockfile to force hits. Do not change the global registry or publish packages. Other managers can use a registry proxy, but retain their repository-specific configuration and commands.

Sources: [installation/runtime requirements](https://www.verdaccio.org/docs/installation/), [6.11.3 release](https://github.com/verdaccio/verdaccio/releases/tag/v6.11.3), [CLI](https://www.verdaccio.org/docs/cli/), [configuration](https://www.verdaccio.org/docs/configuration/), [package permissions](https://www.verdaccio.org/docs/packages/), [MIT license](https://github.com/verdaccio/verdaccio/blob/master/LICENSE).

## devpi: PyPI download cache

Use `devpi-server` alone for a simple caching mirror; the client and web packages are unnecessary. Version 6.21.0 requires Python 3.9 or newer. Reuse an existing suitable service first. For a new installation, create a private environment and a new data directory:

```bash
ec_devpi="${XDG_DATA_HOME:-$HOME/.local/share}/embercache-shared/devpi"
mkdir -p "$ec_devpi"
# Only when this selected service is missing; never replace an existing venv.
python3 -m venv "$ec_devpi/venv"
"$ec_devpi/venv/bin/python" -m pip install 'devpi-server==6.21.0'
"$ec_devpi/venv/bin/devpi-server" --version
# Initialize once, only for a new server directory.
"$ec_devpi/venv/bin/devpi-init" --serverdir "$ec_devpi/data"
"$ec_devpi/venv/bin/devpi-server" --serverdir "$ec_devpi/data" \
  --host 127.0.0.1 --port 3141
```

Run the server in a dedicated foreground terminal. On subsequent starts, run only the final command. Do not initialize, migrate or overwrite another service's state as a cache setup step. For a repository already using public PyPI, an intended pip install can use:

```bash
python -m pip install \
  --index-url http://127.0.0.1:3141/root/pypi/+simple/ \
  -r requirements.txt
```

Use the repository's actual requirements and existing hashes/options. This is a command-scoped replacement index, not an extra untrusted index. Preserve established private index routing and uv lockfile source identities; do not relock just to adopt a proxy. Keep TLS verification for upstream requests. A shared/network-facing devpi deployment needs deliberate authentication and transport configuration before exposure; this local recipe provides neither.

Sources: [official mirror quickstart](https://github.com/devpi/devpi/blob/main/doc/quickstart-pypimirror.rst), [server implementation](https://github.com/devpi/devpi/blob/main/server/devpi_server/main.py), [6.21.0 metadata, Python requirement and MIT license](https://pypi.org/project/devpi-server/6.21.0/), [project](https://github.com/devpi/devpi).

## APT: keep the native path first

Use the distribution's existing mirror and signed package metadata. Persistent `/var/cache/apt/archives` can save repeated package downloads when the image's APT configuration retains them; some container images deliberately delete archives. For image builds, prefer the BuildKit APT cache-mount example in [task-caches.md](task-caches.md), including `sharing=locked`. Do not run routine `apt-get clean`, rewrite source lists or disable signature checks to manufacture cache hits.

An existing approved apt-cacher-ng can help several hosts or disposable containers repeatedly fetching the same packages over HTTP. The Debian/Ubuntu server package is `apt-cacher-ng`; `apt-get install --no-install-recommends apt-cacher-ng` is an optional dedicated-server provisioning action, not part of the baseline. Distribution installation may create and start a system service: arrange its network exposure deliberately and follow its own server configuration guide. These client commands use an existing service without editing a server or the machine's global APT configuration:

```bash
: "${EMBERCACHE_APT_PROXY:?Set the approved HTTP package cache URL}"
apt-get -o "Acquire::http::Proxy=$EMBERCACHE_APT_PROXY" update
# Replace PACKAGE with tooling actually needed for the current repository.
apt-get -o "Acquire::http::Proxy=$EMBERCACHE_APT_PROXY" install PACKAGE
```

HTTPS `CONNECT` tunneling through apt-cacher-ng does not cache encrypted package contents. Keep existing HTTPS mirrors and transport policy; do not downgrade to HTTP or add TLS interception to increase hits. If repositories use HTTPS, native archives/BuildKit caches are usually the better fit for this skill.

Sources: [maintainer project](https://www.unix-ag.uni-kl.de/~bloch/acng/), [server/client setup](https://www.unix-ag.uni-kl.de/~bloch/acng/html/config-servquick.html), [HTTPS behavior](https://www.unix-ag.uni-kl.de/~bloch/acng/html/howtos.html), [current Debian copyright: four-clause BSD](https://metadata.ftp-master.debian.org/changelogs/main/a/apt-cacher-ng/unstable_copyright).

## Diagnostic pnpm probes must not download toolchains

pnpm 11 replaced `managePackageManagerVersions` with `pmOnFail` and changed the general environment prefix from `npm_config_` to `pnpm_config_`. A diagnostic subprocess may set both generations' controls: `npm_config_manage_package_manager_versions=false`, `pnpm_config_pm_on_fail=error`, and `pnpm_config_runtime_on_fail=error`. The last setting addresses runtime downloads separately on versions that support it. Scope these variables to diagnostics; do not persist them as a replacement for the repository's package-manager policy.

For a Corepack shim also set `COREPACK_ENABLE_NETWORK=0` and `COREPACK_ENABLE_DOWNLOAD_PROMPT=0`. A missing or mismatched pinned manager should produce a reported probe failure, not a silent installation or a fallback to another manager. These settings prevent the documented automatic manager/runtime setup paths; they are not a sandbox for arbitrary repository hooks or a universal network blocker.

Sources: [pnpm 11 release changes](https://pnpm.io/blog/releases/11.0), [current CLI settings](https://github.com/pnpm/pnpm.io/blob/main/docs/settings/cli.md), [pnpm 10 configuration](https://pnpm.io/10.x/settings#managepackagemanagerversions), [Corepack environment controls](https://github.com/nodejs/corepack#environment-variables).
