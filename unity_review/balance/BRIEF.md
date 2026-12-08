# 강화 계수·전투 밸런스 브리프 (2026-10-05, PM)

## 팀
- **수학자 (KAIST 출신)**: 닫힌 형식 모델. 데미지·방어 경감, TTK(처치 시간), 생존 시간(EHP), XP 곡선 적분으로 레벨 도달 시간, 강화 마르코프 체인(기대 시도·강화석·파괴 확률) 해석해.
- **통계학자**: 몬테카를로 시뮬레이션(Python 표준 라이브러리+numpy 가능). 플레이어 진행(레벨·장비 드랍·강화) 분포, 분산·분위수(p10/p50/p90), 사망 확률, 강화 결과 분포. 수학자 해석해와 교차 검증.

## 형 목표 (확정)
- Lv1→Lv100: **약 1주**, 하루 **4시간** 방치 = 총 약 28시간 (중앙값 기준).
- 적정 존(레벨에 맞는 존·장비)에선 자동 사냥 중 **거의 안 죽음**. 보스전만 긴장감.
- 강화: 만렙 시점 현실 목표 **+10~15**, **+20 이상 드묾, +25 극소수**.
- 보스 규칙: unity_review/spec_boss_spawn.md (t21 HP 460k·공격 ~600 잠정, 10분 제한, 2~3분 처치 목표).

## 현재 데이터 (읽기 전용 — 코드 수정 금지, 제안만)
- unity_client/Assets/Scripts/Data/GameData.Generated.cs: 무기(Swords/Staves dmgLo~Hi), 투구·갑옷(def, cls), 몬스터(hp/atk/def/exp/gold/weight/minLv), 스킬(mult/cd/lv), EnhPct·EnhSucc, XpToLevel.
- unity_client/Assets/Scripts/Data/CombatMath.cs: Mitigate = raw·100/(100+def), 플레이어 고정 공격 6+2·lv, HP 60+16·lv, 강화 실패(+1~4 무패널티, 5강+ -1, 8강+ 실패 시 50% 파괴), 강화석 비용.
- unity_client/Assets/Scripts/Gameplay/PlayerController.cs: 공격 1.5회/s(기본공격은 무기 롤만, 스킬은 (고정+무기)·mult), 지팡이 관통, 포션(3개, HP 40% 이하, 50% 회복, 쿨 5s), 드랍(RollDrop: 등급별 확률, 무기50/투구25/갑옷25, dropLevel = minLv 내림 5단위).
- MonsterController.cs: 몬스터 공격 1.2s 간격. MonsterSpawner.cs: MaxAlive 14, 1.2s 간격, 존 풀 Resources/Config/zone_spawn.json(A t1-6, B t7-12, C t13-18).
- 알려진 문제: Lv100 최강 방어구로도 t18(atk 1969)에게 약 20초 만에 사망. 포션 재고·리필 경로 없음(상점 스텁).

## 산출 규칙
- 폴더: unity_review/balance/ (수학자 = math/, 통계학자 = stats/). 스크립트·표·보고서 모두 여기. 단계마다 즉시 저장.
- 제안은 **바꿀 값의 표**(현재값 → 제안값, 근거)로. 공식 구조 변경은 최소로(값 조정 우선).
- 코드·설정 파일 수정 금지. PixelLab 금지. 커밋 금지.
- 스크럼: 라운드1 각자 분석·제안 → PM 스크럼1(scrum1.md) → 라운드2 상대 결과 교차 검토·수정 → PM 스크럼2(scrum2.md) → 최종안 final.md.
