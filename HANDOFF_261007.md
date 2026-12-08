# Handoff — Unity 통합(E안) + 베타 준비(F안), Codex 인계용 (개인 프로젝트)

작성일: 2026-10-07 (대화 시작 2026-10-07)
다음 세션 포커스: **Codex 인계 — 베타 실행 체크리스트 작성 후 형 직접 플레이 테스트, 남은 이슈 정리**

## 프로젝트 컨텍스트
- 개인 프로젝트 트랙(Team Eclipse와 별개). 레포 `JRyu91/web_game_project`, 로컬 `~/Projects/kt-cloud-project-personal/web_game_project/`
- 직전 핸드오프: [[261005_personal_pixellab-ui-boss-weapon-fx-overhaul-handoff]] / 상위 [[000_Personal_Project 인덱스]]
- **미커밋 정책 유지.** 마지막 커밋 `237b700`(v2.7). 이후 모든 작업이 untracked/미커밋. Codex 인계 전 **로컬 브랜치 커밋 또는 폴더 압축 백업 권장**(되돌릴 기준점 없음)
- 구성: 클라 `unity_client/`(Unity 6000.3.24f1, 2D URP), 서버 `field/server.js`(Node WS, Postgres/Redis 선택), 인프라 GCP GKE(이번 세션 미변경)
- 팀 운영: PM(메인 세션) + 에이전트(에셋/코드/파이프라인/서버) 분담, 폴더 단위 쓰기 영역 분리, Unity 배치모드는 코드 담당 1명만 실행, 재작업 최대 3회, 결과는 PM이 이미지로 직접 판정

## Codex가 반드시 알아야 할 형 선호 (Claude 메모리 → 여기로 이관)
- 호칭 '준형이 형', 한국어 반말, 간결·직설, 아부/이모지 금지
- 결정 요청 시 **비교 이미지/GIF를 같은 메시지에** 먼저 제시
- **실존인물풍 몬스터 외형 변경·교체 제안 금지**(형 확정)
- **Unity 에디터를 형이 열지 않는다** — 검증은 배치모드 실캡처. 형은 **진짜 베타 상태에서만 직접 플레이**(중간 플레이테스트 제안 금지)
- 검증용 브라우저 띄우지 않기(맥북 발열)
- 커밋/푸시/배포(docker push, kubectl, terraform)는 형 지시 없이는 금지
- PixelLab 크레딧 10/9 리셋(직전 잔여 37). 비용은 완료 시점 차감

## 오늘 완료된 작업

### 1. 문제점 분류 (A~D안 잔여 19건)
- 심각도·유형별 표로 정리 후 순서 확정. 15번 `team_v6/lead_dev/qa_motion.py` 지팡이 KeyError 'swing' 수정(`c.get('swing',(0,0))`)

### 2. E안 — Unity 통합 (`unity_review/stage3/team_v6/e_round/`)
- 지시서 `e_round/BRIEF_e.md`(1·2단계), 에셋 정본 `e_round/asset/MANIFEST.md`(§1 시스 앵커, §3·§4 Resources 키), 코드 변경 `e_round/code/CHANGES.md`
- **무기 휴대(Sheath) 확정**: Shoulder 폐기. 단검 2종 = 허리 210°(폼멜 m(70,80)/f(70,74)), 나머지 검·지팡이 40종 = 등 200°(폼멜 m(68,42)/f(68,40)). 형 지시로 지팡이도 검과 같은 방향(보주 아래). 무기별 `d_sheath.png`/`fx_sheath_{j}.png`(굽기 `unity_client/Tools/bake_sheath.py`), 데이터 `Resources/Config/weapon_sheath.json` `{이름:[L,θ,mode]}`, 공식 grip = 폼멜 + L·(sinθ, −cosθ)
- 공격 준비자세(0~2프레임)는 숨김 대신 시스 표시(PM 결정 — 형 이의 시 원복)
- D안 무기 16종 몸체/효과 Resources 반영, `GearAttachment` WeaponFx 자식 렌더러(뒤 무기 order 4·5 / 앞 7·8, 몸 6)
- **공격 클립 재렌더 불필요 판명**: Unity는 공격 중에도 무기를 `hand_table.json`로 런타임 부착. 대신 `Resources/Config/hand_table.json` 교정 — 검 attack(남녀 3~10 연속, 머리가림 0, 주먹거리 ≤1px), 지팡이 attack2(전 구간 몸 뒤, 앞뒤 전환 0)
- 보스 오라 BodyX 부착, 몬스터 6종 idle=walk0 정면 수정, 포털·스피너(Multiple 임포트 문제 → 텍스처 1장=1프레임), 보스 HP 바 상단 중앙, 상점 NPC 채널별 랜덤
- UI 에셋 정비: 스트립 분할, 9-slice border, NPC·오라 Bottom Center 피벗(`e_round/asset/slice_e2.py`), 강화 FX 3종(`Sprites/FX/fx_enh_{success,fail,destroy}`)
- 좌우 반전: 최종 캡처에서 정상(원인 미특정 — 이전 실행의 셰이더 시험 잔재로 추정)

### 3. F안 — 베타 준비 (`unity_review/stage3/team_v6/f_round/`, 지시서 `BRIEF_f.md`)
- **형 결정: 강화·드랍 서버 권위**
- 서버(`field/server.js` +약 90줄, 신규 `field/items.js`): 계약서 **`f_round/server/API.md`**. 요청 inv/kill/equip/enhance/buy/sell(단건·`uids` 배열)/potion/summon, 응답 단일 `{type:"inv",...,state}`. 강화 결과 success/keep/down/destroy. 처치 보고 토큰버킷(14, 3/s)·보스 60초 1회·레벨+8 상한. 소환 카운트 서버 저장. DB 스키마 변경 없음(saves.data jsonb). **DATABASE_URL 없으면 인메모리 세이브**(프로세스 종료 시 소실)
- 클라: 밸런스 r5 반영(`Resources/Config/balance.json`, `CombatMath.EnsureBalance()`, 일반 exp ×0.69 → 시뮬 만렙 27.8h), 리젠 프레임 의존 버그 수정, 보스 스폰 규칙(`MonsterSpawner`, 1000h 가속 시뮬 검증), RollDrop 제거→서버 kill 보고, 신규 `GameUI.cs`(인벤·장비·다중선택 일괄판매·강화·상점·소환·토스트), uGUI HUD(Lv·HP·EXP·골드·포션), **Galmuri11 폰트**(`Resources/Fonts/`, OFL.txt 동봉), 수신 버퍼 잘림 버그 수정
- 통합 검증: 로컬 서버 + Unity 배치모드 실 WebSocket — 처치 485회·드랍·장착·강화·구매·포션·재접속 복원 일치(`f_round/code/itest.log`), 실제 레이캐스트 클릭 10종 통과(`f_round/code/click_test.log`)

## 다음 세션에서 할 일
1. 인계 전 백업(로컬 커밋 또는 압축) — 형 승인 필요
2. 베타 실행 체크리스트 작성 → 형 직접 플레이: `node field/server.js`(포트 8080) + Unity Play(`Main.unity`, ServerUrl `ws://localhost:8080`)
3. 남은 문제
   - 판매가 임시값(10×(L+5)×(1+강화)) — 형 결정 필요
   - 채널 표시 "채널 channel-0" 중복 문구
   - 강화 성공·소환 성공 경로 클릭 검증 안 됨(재화 부족)
   - 채팅·포션 임계값 UI 아직 OnGUI
   - HUD 바 채움 영역 근사값(실측 안 됨)
   - 처치 위조는 상한까지만 방어(서버 스폰·몬스터 id 발급 필요), `/save` 무인증, 다채널 동시접속 미차단(Redis 잠금 필요)
   - 실 Postgres 경로·채널 이관 중 인벤 **아직 미확인**
   - 보스 경고 FX f6·f7 원본부터 잘림 → PixelLab 리셋 후 재생성
   - 버튼 최소 높이 26px(그 미만 금지)
   - 포털·NPC 위치 임시값
   - qa_motion.py 지팡이에 검 기준 검사 적용(오탐 추정)
4. GKE 배포는 베타 확인 후 형 지시로

## 검증 방법 (Codex 재현용)
- 서버: `node unity_review/stage3/team_v6/f_round/server/test_api.js` → ALL PASS(강화 확률 시드 고정)
- Unity 컴파일/캡처: `/Applications/Unity/Hub/Editor/6000.3.24f1/Unity.app/Contents/MacOS/Unity -batchmode -quit -projectPath unity_client -executeMethod Game.EditorTools.Stage3Capture.<메서드>` (Sheath, StaffAtk, UiFake 등 — `Assets/Scripts/Editor/Stage3Capture.cs`). 형이 에디터 열면 잠김
- 백업 파일은 반드시 `Assets/` 밖에(안에 두면 Unity가 임포트)

## 참고 문서 (재요청 불필요)
- `team_v6/e_round/`: BRIEF_e.md, asset/MANIFEST.md, code/CHANGES.md, pipe/MANIFEST.md, 각 progress.md, 최종 캡처 `code/e_attack_final_3x.png`, `code/e_staff_attack_3x.png`, `asset/e_sheath_verify_r4_3x.png`
- `team_v6/f_round/`: BRIEF_f.md, server/API.md, server/test_api.js, code/progress.md, code/balance_compare.md, code/boss_spawn_sim.log, code/f_final_3x.png
- 정본 설계: `unity_review/balance/final.md`, `unity_review/spec_boss_spawn.md`, `team_v6/d_round/dev/fx_layer_design.md`
- 이전: [[261005_personal_pixellab-ui-boss-weapon-fx-overhaul-handoff]], [[261003_personal_staff-bolt-sword-fix-balance-handoff]]

## Codex용 사본
- Codex는 옵시디언 MCP가 없을 수 있음 → 이 문서를 `web_game_project/HANDOFF_261007.md`로 복사해 둘 것(이번 세션에서 함께 생성)

## Suggested skills
- `unity`(Claude 재개 시). Codex는 해당 없음

## 주의
- 민감정보 없음(게임 관리 계정 비밀번호 이슈는 인덱스 §5 기존 기록 참조, 여기 미기재)
- 세션 비용 약 $65+
