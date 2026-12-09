# STEP 9 확장 예제 (수정판)

해설서의 STEP 9 예제는 개념은 맞지만 코드에 오류가 있어 실행 가능한 형태로 고쳤다.

| 파일 | 하는 일 | 실행 |
|---|---|---|
| `estop_node.py` | `/estop` 서비스 호출 시 `/cmd_vel` 을 0으로 | `python3 estop_node.py` → `ros2 service call /estop std_srvs/srv/Trigger` |
| `lidar_front.py` | `/scan` 전방 ±15° 최소 거리 → `/front_distance` | `python3 lidar_front.py` → `ros2 topic echo /front_distance` |
| `odom_noise.py` | `/odom` 위치 변화(이동 거리) 로그 | `python3 odom_noise.py` |

## 해설서 원본 코드에서 고친 점
- `main()`이 클래스 내부에 들여쓰기되어 있던 오류 → 모듈 함수로 분리
- `from nav_msg.msg import Odometry` → `nav_msgs.msg`
- `Float32(data=min(valid))` → 닫는 괄호 추가
- 전방 최소 거리: 라이다 `angle_min=0` 이므로 중앙 index 대신 **0 rad 기준 ±섹터**로 계산
- `if __name__ == '__main__': main()` 추가

## 실행 위치
ROS 컨테이너 터미널에서 실행한다. `/odom`·`/scan` 예제는 시뮬레이터(또는 실험)가 실행 중일 때 의미가 있다.
