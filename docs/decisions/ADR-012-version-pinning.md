# ADR-012: Version pinning policy for base images and distro pairs

- Status: Accepted
- Date: 2026-12-13
- Context: fork lab-deployment hardening (see `docs/operations/lab-deployment.md`)

## Context

Research results must be reproducible months later. Two drift sources were
observed:

1. **Base-image tags float.** `node:20-alpine`, `nginx:1.27-alpine`,
   `ros:${ROS_DISTRO}-ros-base`, and `gazebo:${GZ_RELEASE}-full` resolve to
   whatever the registry serves at build time; a rebuild months later can
   silently pull new patch versions (or, for `20-alpine`, a new minor).
   Only `codercom/code-server` is pinned to an exact version today.
2. **Distro pairs are coupled.** ROS 2 and Gazebo releases are tested as
   pairs (Kilted↔Ionic, Jazzy↔Harmonic, …). Running a cross pair
   (e.g. Jazzy + Ionic, as in one long-lived development deployment) works
   for the bridge paths we exercise, but is *not* a combination the CI
   matrix validates, and Fast DDS profile selection (ADR-007) already
   depends on the ROS distro. Unrecorded cross pairs are a reproducibility
   and support hazard.

## Decision

1. **Distro pair is the unit of pinning.** `ROS_DISTRO` and `GZ_RELEASE` in
   `.env` must form a combination listed as validated below. Cross pairs
   are permitted for development but must be recorded in the deployment's
   notes and are not covered by CI.
2. **Validated pairs** (this ADR; extend it when CI covers a new pair):

   | ROS_DISTRO | GZ_RELEASE | Status |
   |---|---|---|
   | `kilted` | `ionic` | validated (upstream default) |
   | `jazzy` | `harmonic` | validated (documented fallback) |
   | `jazzy` | `ionic` | development-only (bridge paths exercised locally; not in CI matrix) |

3. **Base images: pin by tag now, digest on release.** Service images keep
   floating minor tags for development velocity, but release builds must
   record the resolved digests (`docker images --digests` output archived
   with the release notes) so a release can be rebuilt bit-for-bit by
   digest if needed. Exact-version pinning (like code-server's) is
   preferred whenever a service is known to break across patch releases.
4. **Lock the experiment stack.** `ram`-relevant native dependencies
   (slam_toolbox, robot_localization) come from the distro apt repos; the
   distro pin in (1) is their version lock. Do not mix distro apt sources
   inside one image build.
5. **Upgrades are experiments.** Changing the pair requires: rebuild →
   `tests/smoke.sh` → acceptance spot-checks → one SLAM Lab run scored
   against ground truth (the validity-guarded evaluator) before the new
   pair is marked validated here.

## Consequences

- Positive: a deployment's `.env` pair + archived digests fully describe
  its software environment for a paper's methods section.
- Negative: floating-tag rebuilds can still drift between releases; the
  digest archive mitigates but does not eliminate this. Full digest
  pinning in Dockerfiles remains future work, tracked here so it is a
  decision rather than an accident.
- The development machine's Jazzy+Ionic combination is explicitly
  recorded as development-only until CI validates it or it is moved to a
  validated pair.

## References

- ADR-007 (Fast DDS discovery per distro) — the immediate motivation for
  treating the distro as a pinned unit.
- `docs/operations/lab-deployment.md` §6 (update procedure).
