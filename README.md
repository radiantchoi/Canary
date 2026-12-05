# Canary
집 안의 CO2, 온도, 습도를 받아 저장하고, 환기가 필요한 때를 알려 주는 서버

## 개요
- ESP32 + SCD41 센서가 Wi-Fi로 보내는 측정값을 받아 SQLite에 저장한다.
- CO2 농도로 방마다 환기가 필요한지 판정한다.
- 대시보드로 측정값과 판정을 보여 준다.
- Raspberry Pi 1에서, 집 안 네트워크 안에서만 돈다.

지금은 서버가 측정값을 받아 저장하고, 기기별 현재 상태와 시간대별 평균을 API로 알려 준다. 대시보드는 아직 없다.

## 시작하기
### 요구 사항
- [uv](https://docs.astral.sh/uv/). Python 3.13은 uv가 받아 온다.

### 서버 실행
측정값을 보낼 때 쓰는 토큰을 `CANARY_TOKEN`으로 정해야 서버가 뜬다. `.env.example`을 `.env`로 복사해 값을 채워도 된다.
```bash
uv sync
CANARY_TOKEN=<토큰> uv run uvicorn app.main:app
```
측정값은 `canary.sqlite3`에 쌓인다(`CANARY_DATABASE_PATH`로 바꿀 수 있다). 집 안의 다른 기기에서 접속하려면 `--host 0.0.0.0`을 붙인다.

- `POST /api/readings`: 측정값 받기(`Authorization: Bearer <토큰>` 필요)
- `GET /api/devices`: 기기별 최신 측정값과 환기 판정
- `GET /api/devices/{device}/averages?from=...&to=...&bucket_s=...`: 한 기기의 시간대별 평균

### 시뮬레이션으로 채우기
센서 대신 `tools/simulate.py`가 `living-room`, `bedroom` 두 기기의 측정값을 보낸다. 서버와 같은 토큰을 쓴다.
```bash
CANARY_TOKEN=<토큰> uv run python tools/simulate.py backfill --days 7   # 지난 7일 채우기
CANARY_TOKEN=<토큰> uv run python tools/simulate.py live               # 60초마다 계속 보내기
```

테스트와 린트 명령은 `docs/stack/`에 있는 스택 문서의 Commands 섹션을 따른다.

## 문서
- `AGENTS.md`: 에이전트 작업 지침의 색인
- `docs/workflow.md`: 스택과 상관없는 공통 작업 규칙
- `docs/stack/`: 이 프로젝트의 스택 문서(기술 스택, 구조, 명령, 스택별 규칙)
- `docs/features/`: 기능 명세
- `docs/decisions.md`: 결정 사항
- `docs/evolution.md`: 일부러 미뤄 둔 개선

## 라이선스
아직 정하지 않았다.
