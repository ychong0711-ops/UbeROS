# EKF 센서 퓨전 실험 (robot_localization)

TB3 시뮬레이션에서 `/odom`(바퀴 오도메트리)과 `/imu`를 EKF로 융합하고, GT 대비 ATE/RPE를
원본과 비교한 실험. `ros-jazzy-robot-localization`은 ROS 이미지에 포함되어 있다.

## 구성

데모 파일: `~/uberos-workspace/ekf_demo/`
(`ekf_params.yaml`, `tum_odom_logger.py`, `run_ekf.sh`)

실행 (ROS 컨테이너):

```bash
docker cp ~/uberos-workspace/ekf_demo uberos-ros-1:/tmp/ekf_demo
docker exec uberos-ros-1 bash /tmp/ekf_demo/run_ekf.sh
```

`run_ekf.sh`는 실험 도메인(77)에서 TB3 + slam_toolbox + wander를 실행하고,
`gt_logger`(GT), EKF 노드, `/odom`·`/odometry/filtered` 로거를 함께 돌린 뒤
두 궤적을 GT와 eval_slam으로 비교한다.

## 핵심 설정 (ekf_params.yaml)

- `publish_tf: false` — DiffDrive가 이미 `odom→base_footprint` TF를 발행하므로 충돌 방지
- `use_sim_time: true` — **필수** (아래 함정 참고)
- `odom0: /odom` (x, y, yaw, vx, vyaw), `imu0: /imu` (vyaw)
- `two_d_mode: true`

## 결과 (40초, GT 참조)

| 항목 | 원본 `/odom` | EKF `/odometry/filtered` |
|---|---|---|
| matched_poses | 569 | 614 |
| ate_rmse_m | 0.037591 | 0.037535 |
| rpe_trans_rmse_m | 0.029786 | 0.029651 |
| rpe_rot_rmse_deg | 2.138 | 2.179 |

**해석:** 시뮬레이션에서는 개선이 사실상 없습니다(ATE 0.1% 수준). Gazebo의 바퀴 오도메트리는
이상적으로 정확해 EKF가 보정할 오차가 거의 없기 때문입니다. 실제 로봇에서는 바퀴 슬립·노면
오차가 크므로 EKF 융합의 효과가 커집니다. 즉 이 결과는 “EKF가 무의미하다”가 아니라
“시뮬레이션 데이터로는 효과를 측정할 수 없다”는 뜻입니다.

## 함정 (실제로 확인됨)

1. **`use_sim_time` 미설정**: EKF 출력 타임스탬프가 벽시계(epoch)로 기록되어 GT와 시간 연관이 실패한다.
2. **`publish_tf: true`**: DiffDrive와 `odom→base_footprint` 이중 발행으로 TF 충돌.
3. **GT 텍스트 스트림의 NUL 바이트**: `gz topic -e` 출력에서 NUL이 섞여 TUM 파일이 오염될 수 있다 →
   `grep -aE '^[0-9]+\.[0-9]+( [^ ]+){7}$'` 로 유효 라인만 정리한 뒤 평가.
4. 노드에서 `self.handle` 같은 rclpy 내부 속성명을 쓰면 안 된다 (`handle cannot be modified`).
