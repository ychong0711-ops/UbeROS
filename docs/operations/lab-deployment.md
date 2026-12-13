# Lab Deployment Checklist (Shared / University Hosts)

UbeROS defaults are tuned for a single-user workstation. Before exposing a stack
on a shared lab server or a university network, work through this checklist.
Items marked **required** are the ones that bite in practice; each was added
after a concrete incident on a development machine.

## 1. Authentication — required

- Authentication is **on by default** (`UBEROS_AUTH=basic` in the template
  and compose defaults). `install.sh` generates the credential file
  automatically when missing (interactive prompt, or a generated password
  printed once and saved mode-600 to `config/.initial-credentials`).
  The proxy **refuses to start** if basic auth is on but the credential
  file is missing. `UBEROS_AUTH=off` remains an explicit opt-out for
  disposable localhost-only sessions — never use it on a shared host.
- Basic auth is a *single shared password*, not per-user accounts. Treat the
  stack as one trust zone: put it behind the lab VPN / SSH tunnel / reverse
  proxy with SSO if users are mutually untrusted, and never expose port 8080
  directly to a campus-wide network.
- Only the proxy port is published to the host by design; backend ports
  (rosbridge 9090, code-server 8443, control 9000, …) stay on the compose
  networks. Do not add host port mappings for them.
- With auth on, `GET http://localhost:8080/` returns `401` — that is the
  expected "working" signal, not an outage.

## 2. Secrets and `.env` hygiene — required

- Keep the real `.env` out of git (already ignored, including `.env.*`
  backups). File mode `600` on `.env` is recommended on multi-user hosts.
- `.env.example` / `.env.template` contain no secrets and must stay tracked.
- Rotate the proxy credential when a lab member leaves; it is one shared
  secret by design.

## 3. Resource limits — required on shared hosts

- `compose.yaml` caps the heavy services via `deploy.resources.limits`
  (gazebo 2 CPU/4g, ros 4 CPU/6g, turtlesim 1.5 CPU/2g by default).
- Tune via `UBEROS_GAZEBO_CPUS`, `UBEROS_GAZEBO_MEM`, `UBEROS_ROS_CPUS`,
  `UBEROS_ROS_MEM`, `UBEROS_TURTLESIM_CPUS`, `UBEROS_TURTLESIM_MEM` in `.env`
  afterwards, recreate the affected services, and verify with
  `docker inspect <container> --format '{{.HostConfig.NanoCpus}} {{.HostConfig.Memory}}'`.
- Leave simulators **autostart-off** on shared hosts
  (`UBEROS_SIMULATORS_AUTOSTART=none`) and launch them from the browser menu
  on demand. An idle `gz sim` was observed holding ~0.75 core indefinitely;
  autostart-off plus the CPU cap together bound that cost.

## 4. Workspace and data backup — required

The bind-mounted ROS workspace (`UBEROS_WORKSPACE`, default
`~/uberos-workspace`) and the named volumes (`ros-workspace`, `ros-home`,
`control-data`, `experiment-results`) hold *all* research state: source,
bags, maps, and metrics. Losing the Docker volumes loses the data.

- Back up the workspace directory with your normal host backup/snapshot tool.
- Back up named volumes on a schedule, e.g.:

  ```bash
  docker run --rm -v uberos_ros-workspace:/data -v "$PWD":/backup \
    alpine tar czf /backup/ros-workspace-$(date +%F).tar.gz -C /data .
  ```

  (repeat for `uberos_ros-home`, `uberos_control-data`,
  `uberos_experiment-results`).
- Push git work **off the host** regularly. A clean-looking local branch can
  still be many commits ahead of every remote; check with
  `git status -sb` and treat "ahead of all remotes" as a backup TODO.
- Experiment results already have retention guards (age/size expiry in the
  experiment API); exports for publications should be copied out of the
  results volume and archived with the paper/repo, not left in Docker.

## 5. ROS domain separation

- Interactive desktop stack: `ROS_DOMAIN_ID=42` (default).
- SLAM Lab experiments: isolated on domain **77** with multicast discovery,
  so a timed experiment never perturbs the interactive session. Keep this
  split; never run experiments on the desktop domain.
- One stack = one trust/domain zone. For multiple simultaneous users, run
  one stack per user (separate compose project + workspace + domain), not
  one shared stack with shared credentials and a shared workspace.

## 6. Updates and versioning

- Pin the distro pair in `.env` (`ROS_DISTRO` + `GZ_RELEASE`); validated
  combinations and the upgrade procedure are in
  [ADR-012](decisions/ADR-012-version-pinning.md).
- Update path: `git pull` → rebuild only affected services
  (`docker compose up -d --build <svc>`) → run `tests/smoke.sh` (or
  `node tests/smoke.mjs`) → spot-check the browser panels.
- Never `docker compose down -v` on a lab host casually: it deletes the
  named volumes, including workspace build artifacts and experiment results.

## 7. Pre-flight summary

```bash
grep -E '^UBEROS_AUTH=basic' .env            # auth on
grep -E '^UBEROS_SIMULATORS_AUTOSTART=none' .env  # sims on demand
docker compose config -q                     # compose renders
docker compose ps                            # core services healthy
curl -s -o /dev/null -w '%{http_code}\n' http://localhost:${UBEROS_PORT:-8080}/  # 401 = auth working
git status -sb                               # nothing unpushed-and-unbacked-up
```
