# Telegram → Notion Todo Router

Telegram 메시지를 자연어로 입력하면 GLM이 분석해서 Notion 데이터베이스에 할 일을 추가/조회/완료 처리하는 n8n 워크플로우.

## 사용법

텔레그램 봇에 메시지를 보내면 됩니다.

```
회의 준비                    → [미분류] 할 일 추가
5월20일~22일 대전 출장         → [미분류] + 날짜 범위(20~22일) 추가
급해! 보고서 제출              → [미분류] + 우선순위 높음
회사 프로젝트 마감             → [회사] 할 일 추가
보여줘                        → 전체 할 일 조회
회사 뭐있어                   → 회사 카테고리만 조회
회의 완료                     → '회의' 검색 후 Done 처리
```

## 지원 기능

| 기능 | 트리거 예시 | 설명 |
|------|------------|------|
| **추가 (add)** | 일반 텍스트 | Notion에 새 할 일 생성 |
| **조회 (list)** | 보여줘, 뭐있어, 리스트 | 미완료 할 일 목록 출력 |
| **완료 (done)** | 완료, 했어, 끝났어 | Notion 상태를 Done으로 변경 |

### 자동 추출

- **카테고리**: 회사 / 집 / 개인 / 학교 / 미분류
- **날짜**: 단일 날짜, 기간(~부터~까지), 상대 날짜(내일, 다음주 등)
- **우선순위**: 높음(급해, 빨리, 중요) / 보통 / 낮음(나중에, 여유)

## 아키텍처

```
10초마다 → 준비 → TG폴링 → 오프셋저장 → TG컨펌
                            ↓
                       필터+분리
                            ↓
                        GLM분류
                            ↓
                        결과파싱
                            ↓
                       액션라우팅
                      /    |    \
                   add   list   done
                   /       |       \
           Notion추가  Notion조회  Notion검색
               ↓         ↓         ↓
          TG추가확인  리스트포맷   완료추출
                      ↓         ↓
                  TG리스트   Notion상태변경
                              ↓
                         TG완료확인
```

### 노드 설명 (v2, 18개)

| 노드 | 타입 | 역할 |
|------|------|------|
| 10초마다 | ScheduleTrigger | 10초 간격 폴링 |
| 준비 | Code | offset 기반 getUpdates URL 생성 |
| TG폴링 | HttpRequest | Telegram getUpdates 호출 |
| 오프셋저장 | Code | update_id offset 저장 + 중복 제거 확인용 getUpdates 호출 |
| TG컨펌 | HttpRequest | offset 확인용 요청 (중복 메시지 방지) |
| 필터+분리 | Code | 내 메시지 필터링 + 줄바꿈 분리 |
| GLM분류 | HttpRequest | GLM-4.5-Air로 자연어 분석 |
| 결과파싱 | Code | GLM 응답 파싱 + fallback 날짜 파서 + Notion body 생성 |
| 액션라우팅 | Switch | add/list/done 분기 |
| Notion추가 | HttpRequest | Notion pages 생성 |
| TG추가확인 | HttpRequest | 추가 완료 텔레그램 메시지 |
| Notion조회 | HttpRequest | Notion database query |
| 리스트포맷 | Code | 조회 결과 포맷팅 |
| TG리스트 | HttpRequest | 목록 텔레그램 메시지 |
| Notion검색 | HttpRequest | 완료할 항목 검색 |
| 완료추출 | Code | 검색 결과에서 pageId 추출 |
| Notion상태변경 | HttpRequest | Notion page 상태 → Done |
| TG완료확인 | HttpRequest | 완료 처리 텔레그램 메시지 |

## 배포

```bash
cd /root/todo-router
python3 deploy.py                  # v2 배포 (기본)
python3 deploy.py telegram-notion-router.json  # 특정 파일 배포
sudo systemctl restart n8n         # n8n 재시작
```

`deploy.py`는 n8n SQLite의 `workflow_entity`와 `workflow_history` **모두** 업데이트합니다.
n8n은 활성 워크플로우 실행 시 `workflow_history` 테이블을 읽습니다.

## 파일 구성

```
todo-router/
├── telegram-notion-router-v2.json   # v2 워크플로우 (현재 사용 중)
├── telegram-notion-router.json      # v1 워크플로우
├── deploy.py                        # n8n SQLite 배포 스크립트
├── README.md
└── .gitignore
```

## 외부 의존

- **n8n** (systemd, port 5678)
- **Telegram Bot API** - Long Polling 방식
- **GLM-4.5-Air** (api.z.ai) - 자연어 분류
- **Notion API** - 데이터베이스 CRUD

## Notion 데이터베이스 스키마

| 속성 | 타입 | 설명 |
|------|------|------|
| 이름 | Title | 할 일 제목 |
| 카테고리 | Rich Text | 회사/집/개인/학교 |
| 날짜 | Date | 단일 날짜 또는 기간 |
| 우선순위 | Select | 높음/보통/낮음 |
| 상태 | Status | Done 여부 |

## v1 → v2 변경사항

- Telegram Webhook → Long Polling 전환 (10초 폴링)
- offset 기반 중복 메시지 방지
- GLM 프롬프트 고도화 (날짜 범위, 카테고리, 우선순위 추출)
- 한국어 날짜 fallback 파서 추가
- 할 일 완료(done) 기능 추가
- 줄바꿈으로 여러 할 일 동시 입력 지원
