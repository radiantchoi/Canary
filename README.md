# Canary
집 안의 CO2, 온도, 습도를 받아 저장하고, 환기가 필요한 때를 알려 주는 서버

## 개요
- ESP32 + SCD41 센서가 Wi-Fi로 보내는 측정값을 받아 SQLite에 저장한다.
- CO2 농도로 방마다 환기가 필요한지 판정한다.
- 대시보드로 측정값과 판정을 보여 준다.
- Raspberry Pi 1에서, 집 안 네트워크 안에서만 돈다.

지금은 프로젝트의 뼈대만 있고, 위 기능은 아직 구현되지 않았다.

## 시작하기
### 요구 사항
- [uv](https://docs.astral.sh/uv/). Python 3.13은 uv가 받아 온다.

### 설치 및 실행
```bash
uv sync
uv run uvicorn app.main:app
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
