# Unity 연동 (ROS-TCP-Endpoint)

Unity(Windows)에서 ROS 2(WSL2)로 메시지를 주고받기 위한 준비 절차. 이 PC에서 확인한 결과를
기준으로 한다 (ROS 2 Jazzy, WSL2 Ubuntu 24.04, Windows 11, GTX 1060 3GB).

## 1. ROS 측 준비 (이미 완료)

- 소스: `~/uberos-workspace/src/ROS-TCP-Endpoint` (GitHub `Unity-Technologies/ROS-TCP-Endpoint`, `main-ros2` 브랜치)
- 빌드: WSL 호스트에서 네이티브 빌드

```bash
source /opt/ros/jazzy/setup.bash
cd ~/uberos-workspace
colcon build --symlink-install --packages-select ros_tcp_endpoint
```

## 2. 엔드포인트 실행

```bash
source /opt/ros/jazzy/setup.bash
source ~/uberos-workspace/install/setup.bash
ros2 run ros_tcp_endpoint default_server_endpoint --ros-args -p ROS_IP:=0.0.0.0
```

- 확인된 상태: `LISTEN 0.0.0.0:10000`
- Windows에서 `Test-NetConnection localhost -Port 10000` → **True** (WSL localhost 포워딩)

> **중요:** 엔드포인트는 반드시 **WSL 호스트**에서 실행한다. ROS 컨테이너 내부에서 실행하면
> 컨테이너 포트가 호스트에 게시되지 않아 Windows/Unity에서 접속할 수 없다.

## 3. Unity 측 준비 (Windows)

1. Unity Hub + Unity Editor 설치 (아직 미설치)
2. Unity 프로젝트에 패키지 추가:
   - `com.unity.robotics.ros-tcp-connector`
   - `Robotics > ROS Settings`에서 Host `127.0.0.1`, Port `10000` 설정 후 Connect
3. 씬에 ROS 커넥션 오브젝트를 두고 토픽 구독/발행 스크립트를 붙인다.

## 4. 도메인 선택

- **UbeROS 스택(42)** 데이터를 보려면: 기본 환경 그대로 엔드포인트 실행
- **SLAM 실험(77)** 데이터를 보려면: 엔드포인트 실행 전에
  `unset ROS_DISCOVERY_SERVER FASTDDS_DEFAULT_PROFILES_FILE; export ROS_DOMAIN_ID=77`
  (실험 실행 중에만 토픽이 존재)

## 5. 이 PC의 한계

- **VR/AR**: GTX 1060 3GB는 주요 VR 헤드셋 최소 사양 미달 → 데스크톱 3D만 권장
- **Unreal Engine 5**: 가능하지만 RAM 16GB·3GB VRAM으로 저사양 설정이 필요
- Unity 데스크톱 3D 로봇 시각화는 충분히 가능
