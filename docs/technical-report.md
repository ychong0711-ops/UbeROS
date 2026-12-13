# Extending UbeROS: A Browser-Based ROS 2 Development and SLAM Experimentation Platform

**Technical Report — Fork Contributions and a Learned-Policy Benchmark**
Yong Chong (ychong0711-ops), December 2026

## Abstract

UbeROS is a browser-accessible ROS 2 development and simulation environment distributed as a Docker Compose stack (original work by J. M. Servera et al., MIT License). This report documents (i) extensions developed on a fork — a SLAM experimentation laboratory with offline bag re-evaluation, an EKF sensor-fusion experiment, a `ros2_control` integration, and a Unity bridge — (ii) two infrastructure fixes submitted upstream as pull requests, and (iii) a controlled benchmark comparing a rule-based exploration driver against a learned PPO policy as the *driver* of a SLAM experiment. The benchmark contains a negative result that turned out to be scientifically useful: two learned-policy runs appeared to achieve near-perfect SLAM accuracy (ATE ≈ 10⁻⁵ m) because the robot never moved — a crashed policy node left a static trajectory that aligns trivially onto the static reference. We root-caused the crash (a Stable-Baselines3 pickle compiled against NumPy 2 loaded under NumPy 1.x), added a trajectory-validity guard to the evaluator, and re-ran a paired comparison: the rule-based driver reaches 0.034 m ATE RMSE, while the learned policy — trained in a simplified simulator — reaches 0.295 m, an 8.7× degradation driven by rotational error. We discuss the failure as a sim-to-sim transfer problem and outline a retraining protocol.

## 1. Introduction

Reproducible experimentation is the bottleneck of student robotics research: every participant must install ROS 2, a simulator, and middleware correctly before any science happens. UbeROS attacks this by delivering the whole stack — ROS 2 workspace, Gazebo physics simulation, browser code editor, terminals, and a canvas window manager — reachable from a standard browser with nothing but Docker on the host [1].

This report describes my fork's extensions on top of upstream UbeROS. The fork pursues two goals: (1) turn the environment into a *measurement instrument* for SLAM accuracy (repeatable runs, ground-truth scoring, offline re-evaluation of recorded bags), and (2) validate representative ROS 2 subsystems (state estimation, control, engine bridges) inside the containerised stack.

**Upstream credit.** The base system, its service architecture, and the majority of its code are by the upstream author (jmservera/UbeROS). Section 3 lists only the fork's additions; nothing in this report claims authorship of upstream work.

## 2. System Architecture

UbeROS is a nine-service Docker Compose project. A single Nginx proxy is the only host-published port (8080, optional Basic auth); all backends are reachable only through it.

| Service | Role |
|---|---|
| `proxy` | Nginx ingress, sole published port |
| `frontend` | Svelte + Golden Layout window manager (browser desktop) |
| `ros` | ROS 2 middleware, rosbridge (9090), ttyd terminals (7681), colcon builds |
| `gazebo` | Headless `gz sim -s` + gz-launch WebSocket scene-state stream (9002) |
| `gzweb-client` | Self-hosted gzweb (Three.js) renderer, client-side 3D |
| `turtlesim` | Turtlesim over Xvfb/VNC for GUI-simulator panels |
| `editor` | code-server on the shared ROS workspace volume |
| `control` | Control plane: service reset, simulator launch/stop, autostart reconcile (9000) |
| `discovery-server` | Fast DDS discovery server (11811), removing the multicast dependency |

```mermaid
flowchart LR
    B[Browser] --> P[Nginx proxy :8080]
    P --> F[Frontend<br/>window manager]
    P --> E[code-server editor]
    P --> R[rosbridge + ttyd]
    P --> GZ[gzweb client]
    P --> C[control plane]
    R <-->|Fast DDS via<br/>discovery server| DS[discovery-server]
    GZ <-->|scene-state WS| GZs[gz sim -s]
    GZs <-->|ros_gz bridge| R
    C -->|Docker API| D[(Docker daemon)]
    R --> WS[(/ros_ws<br/>bind-mounted workspace)]
```

Two architectural choices matter for experimentation. First, simulator rendering is *server-headless*: `gz sim -s` streams protobuf scene state to the browser, which renders client-side. This eliminates the VNC framebuffer-scraping path and its GPU→CPU readback bottleneck across the WSL2 `/dev/dxg` boundary. Second, DDS discovery uses a Fast DDS discovery server instead of multicast, which is unreliable inside container networks and across the WSL2 NAT boundary.

The SLAM laboratory (Section 3.1) deliberately *isolates* itself from this stack: experiments run on `ROS_DOMAIN_ID=77` with default multicast discovery, so a 45-second experiment never perturbs the interactive desktop (domain 42).

## 3. Fork Contributions

### 3.1 SLAM Lab: from demo to measurement instrument

- **Experiment driver abstraction.** `slam_experiment.sh` runs a TurtleBot3-class robot in Gazebo (Harmonic, headless) with `slam_toolbox`, records an MCAP rosbag (`/scan /tf /odom /map /cmd_vel /clock`), logs three trajectories (SLAM estimate `est.tum`, odometry `ref.tum`, Gazebo ground truth `gt.tum` parsed from the SceneBroadcaster pose topic), and scores ATE/RPE against ground truth.
- **Selectable driver.** `EXPERIMENT_DRIVER=rl` substitutes the learned PPO policy (`rl_policy/drive_policy`, a NumPy MLP exported from Stable-Baselines3 training) for the rule-based `wander` driver; the default is unchanged.
- **Offline bag re-evaluation.** `bag_eval` replays a recorded bag through `slam_toolbox` after the fact and re-scores it, separating *logging* failures from *SLAM* failures. A native SLAM Lab panel (run history, metrics, map preview) and Foxglove visualisation sit on top of an experiment API with disk-size/age retention guards.

### 3.2 EKF sensor fusion experiment

`robot_localization` was integrated and a fusion experiment verified end-to-end: wheel odometry + IMU through an Extended Kalman Filter, scored against the same Gazebo ground-truth harness as Section 4. This validates the state-estimation path that any real-robot deployment (Section 3.4) depends on.

### 3.3 ros2_control integration

A `ros2_control` stack was added with a verified mock-hardware demo, and — more importantly — the Gazebo TurtleBot3 was driven by the real `diff_drive_controller` through `gz_ros2_control`. That is, control authority in simulation now flows through the same controller-manager interface used on physical hardware.

### 3.4 Physical-robot and Unity bridges

A shared-discovery-server connection path allows a physical robot to join the same DDS graph as the containers, and Unity's `ROS-TCP-Endpoint` (vendored in the workspace) was integrated and documented, covering both directions of the sim/physical/engine triangle.

### 3.5 Infrastructure fixes (upstreamed)

- **Docker API default (upstream PR #64).** The control plane defaulted to Docker Engine API v1.43; current daemons reject API < 1.44 with HTTP 400, silently breaking simulator state reporting and autostart reconciliation. Fixed to v1.44 (env override retained).
- **Fast DDS profile per distro (upstream PR #65).** Fast DDS 2.x (Jazzy) parses the 3.x `<locator>` discovery form as an empty server list, so nodes never reach the discovery server. Images now select the matching XML profile at build time from `ROS_DISTRO`, and `ROS_DISCOVERY_SERVER` is no longer set (it overrides the profile and breaks 2.x discovery).
- **`.env.*` ignore rules (upstream PR #66)** so local settings backups cannot be committed accidentally, while `.env.example`/`.env.template` stay tracked.
- **Static-trajectory validity guard (fork commit `41c124f`).** Section 4.3.

## 4. Benchmark: Rule-Based vs Learned Exploration Driver

### 4.1 Protocol

Each run: 45 s of driving in the `tb3_sandbox` world (Gazebo ground truth via SceneBroadcaster), TurtleBot3 Waffle, `slam_toolbox` (Ceres solver, synchronous), ROS 2 Jazzy, isolated domain 77. Scoring (`eval_slam`): timestamp association (≤ 50 ms), SE(2) Umeyama alignment (no scale), ATE over matched poses, RPE at Δ = 1 s over the same matched set. The learner is a PPO policy trained in a lightweight custom diff-drive simulator (`rl_demo`, Stable-Baselines3), exported to a pure-NumPy MLP (`policy_weights.npz`, 24-ray lidar subsampling + previous action as observation).

### 4.2 Results

| Driver | Run | Duration [s] | ATE RMSE [m] | RPE trans [m] | RPE rot [°] | Est. path [m] | Verdict |
|---|---|---:|---:|---:|---:|---:|---|
| wander | stage3-run1 | 47.9 | 0.0218 | 0.0184 | 1.11 | — | valid |
| wander | stage3-run2 | 50.1 | 0.0256 | 0.0218 | 2.74 | — | valid |
| wander | wander-run | 35.1 | 0.0135 | 0.0160 | 1.29 | — | valid |
| wander | bench2-wander1 | 50.7 | **0.0340** | **0.0104** | **0.19** | 6.41 | valid |
| RL | rl-run | 28.4 | 1.6×10⁻⁵ | 2.1×10⁻⁵ | 1×10⁻⁵ | 0.00 | **invalid*** |
| RL | rl-run2 | 35.4 | 1.4×10⁻⁵ | 1.8×10⁻⁵ | 9×10⁻⁶ | 0.00 | **invalid*** |
| RL | rl-run3 | 35.6 | 0.1979 | 0.1484 | 35.04 | — | poor |
| RL | bench2-rl1 | 50.3 | 0.2953 | 0.1853 | 44.41 | 15.45 | poor |

\* Static-trajectory artifact; see Section 4.3. Path lengths were not emitted by the evaluator before commit `41c124f`; "—" = not recorded.

The paired fresh runs (bench2, same world and duration) summarise the transfer gap: ATE RMSE 0.034 m (wander) vs 0.295 m (RL), an 8.7× degradation, dominated by rotation (RPE 0.19° vs 44.4°). The RL estimate travels 15.45 m while the reference travels 5.67 m — the policy drives roughly 2.7× farther, with spin-heavy trajectories that repeatedly break scan matching. Wander, by contrast, is consistent across four independent runs (ATE 0.014–0.034 m over 35–51 s).

### 4.3 The near-zero-ATE artifact (and its fix)

Two RL runs initially reported ATE ≈ 10⁻⁵ m — apparently flawless SLAM. Inspection showed `est.tum` and `ref.tum` are identically zero: the robot never moved. `driver.log` revealed the cause: the then-installed policy node used Stable-Baselines3's `PPO.load`, whose cloudpickle payload was serialised under NumPy 2 (`numpy._core.numeric`) and crashed under the container's NumPy 1.x. A static estimate aligned onto a static reference yields ~0 error by construction. The current `drive_policy` uses the exported NumPy MLP and loads cleanly (bench2-rl1), but the episode exposed an evaluator blind spot: **accuracy metrics without a motion-validity check are meaningless**.

Guard added (`41c124f`): the evaluator now emits `est_path_length_m` / `ref_path_length_m` and marks runs with estimate path < 0.05 m as `valid=false` with an explicit warning in `metrics.md`. Verified on synthetic static/moving fixtures; existing `eval_slam` test scripts still pass.

### 4.4 Analysis

The learned policy's failure is a *transfer* failure, not a SLAM failure: it was trained against a kinematic point-robot model with idealised raycasting, then deployed on a Gazebo TurtleBot3 with realistic acceleration limits, wheel slip, and a 360° lidar on a differential-drive base. Its action distribution (frequent high angular velocity) is one the training environment never penalised and `slam_toolbox` cannot track. Two further observations: (1) rotation error, not translation, is the discriminating metric — a benchmark reporting ATE alone would have ranked rl-run3 deceptively "moderate"; (2) run-to-run SLAM variance for wander (±40% ATE at n=4) already exceeds many published "improvements", arguing for multi-seed reporting as a lab policy.

## 5. Limitations and Future Work

Single fresh run per condition in the paired comparison; simulation only (physical-robot path is integrated but not yet benchmarked); the policy was not retrained in the target simulator. Next steps, in order: (1) retrain PPO inside Gazebo (or domain-randomise the lightweight simulator: acceleration limits, action repeat, observation noise) and repeat bench2; (2) multi-seed (≥5) paired protocol with confidence intervals, scored by the validity-guarded evaluator; (3) teach the policy a *rotation budget* — penalise angular velocity in the reward — motivated directly by the RPE-rotation diagnostic; (4) benchmark the EKF path (Section 3.2) under the same protocol, odometry-only vs fused.

## 6. Conclusion

The fork turns UbeROS from a development environment into an instrumented experimentation platform: isolated, repeatable, ground-truth-scored SLAM runs with offline re-evaluation. The benchmark's negative result — a learned driver that SLAM cannot follow, plus a metric artifact that briefly masqueraded as perfection — is precisely the kind of finding the instrument now exists to catch, and it did. Upstream contributions (PRs #64–#66) fix defects found along the way in the shared base system.

## References

[1] J. M. Servera et al., "ÜbeROS: Browser-accessible ROS development and simulation environment on Docker Compose," github.com/jmservera/UbeROS, 2026.
[2] S. Kohlbrecher et al., "slam_toolbox," ROS 2 navigation stack.
[3] T. D. Barfoot, "State Estimation for Robotics" (EKF formulation); `robot_localization` package.
[4] J. Schulman et al., "Proximal Policy Optimization Algorithms," 2017; Stable-Baselines3.
[5] J. Sturm et al., "A Benchmark for the Evaluation of RGB-D SLAM Systems" (ATE/RPE methodology), IROS 2012.
[6] Open Robotics, "Gazebo Sim (Harmonic/Ionic)" and `gz_ros2_control`.
