# ros2_control (모터 제어 프레임워크)

UbeROS ROS 이미지에 `ros2_control` 스택을 포함하고, mock 하드웨어로 제어 파이프라인을 검증했다.

## 설치된 패키지 (services/ros/Dockerfile)

| 패키지 | 역할 |
|---|---|
| `ros2-control` | controller_manager, hardware_interface |
| `ros2-controllers` | diff_drive_controller, joint_trajectory 등 |
| `joint-state-broadcaster` | 바퀴 상태 → `/joint_states` |
| `gz-ros2-control` | Gazebo(Harmonic) 로봇을 ros2_control로 제어 |
| `ros2-control-test-assets` | `mock_components/GenericSystem` 등 테스트 자산 |

ROS Jazzy apt 저장소에서 설치 가능함을 확인했다.

## mock 하드웨어 데모 (검증됨)

데모 파일: `~/uberos-workspace/ros2_control_demo/` (`mock_diffbot.urdf.xacro`, `controllers.yaml`, `demo.launch.py`, `run_demo.sh`)

ROS 컨테이너에서 실행:

```bash
docker cp ~/uberos-workspace/ros2_control_demo uberos-ros-1:/tmp/ros2_control_demo
docker exec uberos-ros-1 bash /tmp/ros2_control_demo/run_demo.sh
```

### 검증 결과

- `joint_state_broadcaster` **active**
- `diff_drive_controller` **active**
- 하드웨어 `MockSystem` (mock_components/GenericSystem) **active**
- `/diff_drive_controller/cmd_vel` (`geometry_msgs/TwistStamped`) 발행 → **odom 이동**
  - 예: x=0.387m, y=0.301m, 바퀴 position 15.16 / 32.12 rad

### 삽질 방지 포인트 (실제로 확인된 함정)

1. **robot_description**: 파라미터만으로는 controller_manager가 초기화를 기다릴 수 있다 →
   `robot_state_publisher`로 `/robot_description` 토픽을 함께 발행한다.
2. **spawner 순서**: controller_manager가 준비되기 전에 spawner가 뜨면 서비스가 없어 실패한다 →
   `TimerAction` 지연 + `--controller-manager-timeout`.
3. **cmd_vel 타입**: 이 버전의 diff_drive_controller는 `TwistStamped`를 구독한다 (`ros2 topic info -v`로 확인).
4. **mock 하드웨어 적분**: `<param name="calculate_dynamics">true</param>`가 없으면 velocity 명령이 position으로 적분되지 않는다.
5. **xacro 경로**: launch에서 `FindExecutable(name="xacro")`로 실행해야 한다.

## Gazebo 시뮬레이션 통합 (검증됨)

`gz_ros2_control`이 설치되어 있으므로, Gazebo 안의 TB3 바퀴를 ros2_control 컨트롤러로 제어할 수 있다.

데모 파일: `~/uberos-workspace/gzcontrol_demo/`
(`world.sdf`, `waffle_ros2control.sdf.xacro`, `waffle_ros2control.urdf`, `controllers.yaml`, `rsp.launch.py`, `prepare_robot.py`, `run_demo.sh`)

```bash
docker cp ~/uberos-workspace/gzcontrol_demo uberos-ros-1:/tmp/gzcontrol_demo
docker exec uberos-ros-1 bash /tmp/gzcontrol_demo/run_demo.sh
```

### 검증 결과

- `joint_state_broadcaster` **active**, `diff_drive_controller` **active**
- 하드웨어 `GazeboSimSystem` **active**
- `/diff_drive_controller/cmd_vel` (`TwistStamped`) 발행 →
  바퀴 위치 18.42 rad, **odom x=0.70m** (시뮬레이터 로봇이 실제로 주행)

### 함정 (실제로 확인됨)

1. `gz_ros2_control-system` 플러그인은 **월드가 아니라 로봇 모델 안**에 넣어야 한다
   (월드에 붙이면 `[default] is not a model` 오류).
2. controller_manager는 `/robot_description`(URDF) 토픽을 기다린다 →
   `robot_state_publisher`로 URDF를 발행해야 초기화된다. URDF에도 `<ros2_control>` 정의가 있어야 한다.
3. xacro로 생성한 SDF를 `ros_gz_sim create`로 스폰한다.

## 실물 모터 제어

실물 하드웨어는 모터 드라이버별 **하드웨어 인터페이스 플러그인**이 필요하다
(시리얼/CAN/micro-ROS 등). 개발할 때는 `mock_components`로 전체 파이프라인을 먼저 검증하는 것이 안전하다.
