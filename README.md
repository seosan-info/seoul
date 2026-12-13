# 서울 통합생활정보 (seoul)

서울특별시 **자치구 통합 허브**입니다. 충남·세종, 경기, 전북, 전남·광주, 충북, 강원, 경북, 경남 허브와 같은 권역 허브 구조를 따릅니다.

- 주소(개통 시): <https://seosan-info.github.io/seoul/>
- 상태: **로컬 생성·1차 검증만 완료. 배포 보류** (박덕환 님 지시 — 구글 색인 반응 확인 전까지 GitHub 저장소 생성·push·Pages·루트 sitemap·GSC/Bing 제출을 하지 않습니다.)

## 지금 화면에 있는 것

| 구역 | 내용 |
|---|---|
| 상단 띠배너 | `🔥 오늘의 실시간 쿠팡 핫딜` → `https://seosan-info.github.io/hotdeal/` |
| 브레드크럼 | `🏠 생활정보 전체 › 서울특별시` |
| 히어로 | 서울 배너(`banner.jpg`) + 제목 + `📲 홈 화면 추가`(PWA 설치) + 한 줄 안내 |
| 검색 | 자치구 이름(한글·로마자)로 카드 즉시 걸러 내기, 결과 없음 안내, `×` 초기화 |
| `#geobtn` | `📍 가까운순` — 위치 권한을 받아 자치구청 좌표까지 거리순 정렬, 카드마다 `약 3.2km` 배지, 한 번 더 누르면 원래 순서 |
| 카드 그리드 | **25개 자치구 전체**. 열린 4곳(서초·강남·송파·강동)은 바로가기 카드, 나머지 21곳은 점선 `준비 중` 카드 |
| 할인·핫딜 | `🔥 오늘의 실시간핫딜` + 열린 자치구별 `🎁 ○○구 내주변할인`(`/guide/deal/`) |
| 권역 이동 | 충남·세종 · **서울(현재)** · 경기 · 전북 · 전남·광주 · 충북 · 강원 · 경북 · 경남 (9곳) |
| 푸터 | 자치구 수·열린 곳 수, `전체 목록 보기 →`(`/guide/`), 쿠팡 파트너스 문구, 출처 |

공통 동작: `sw.js` 서비스워커, `?me=1`/`?notrack=1` 조회수 제외, 허브 파라미터를 자치구 링크로 이어 주는 `passQuery()`, `manifest.json` + 아이콘 3종.
`coupangIntent`/`coupangAppHandoff`(`intent://`) 스니펫과 API 키·개인정보는 넣지 않았습니다.

## 파일

```
index.html              자치구 카드 그리드 (tools/build_hub.py 가 regions.json 으로 생성)
guide/index.html        검색 유입용 정적 목록 — 열린 구 수록 건수 표 + 준비 중 21곳
sitemap.xml             허브·가이드 2개 주소
robots.txt              Allow / + sitemap (루트 robots.txt 가 우선 적용됨, 같은 내용 사본)
manifest.json sw.js icon-*.png banner.jpg og.jpg .nojekyll
tools/regions.json      자치구 25곳 데이터(이름·slug·구청 좌표·색·open 여부)
tools/index.template.html  index.html 템플릿({{CARDS}} 등 토큰)
tools/build_hub.py      index.html·guide/index.html·sitemap.xml·robots.txt 생성기
tools/gen_guide.py      자치구 사이트 수록 건수 읽기용(각 지역 저장소와 같은 파일)
tools/verify.py         로컬 HTTP·384/412/1280 렌더·검색·가까운순 검증 스크립트
out/                    검증 결과(verify.json)와 화면 캡처
```

## 자치구 사이트를 새로 열 때

1. `tools/regions.json` 에서 그 구의 `"open": false` 를 `"open": true` 로 바꿉니다.
2. `python3 tools/build_hub.py` — 카드가 바로가기 링크로 바뀌고, 가이드 표·요약 숫자·푸터 문구가 함께 갱신됩니다.
3. 자치구 저장소 이름은 `seoul-<구>` 규칙을 그대로 씁니다(예: `seoul-mapo` → `/seoul-mapo/`).

## 검증

```bash
python3 tools/build_hub.py --check        # 생성 + 구조 검사
LD_LIBRARY_PATH=/workspace/work/libs2 python3 tools/verify.py   # 로컬 HTTP·렌더·동작
```

2026-12-13 1차 검증 결과는 `out/verify.json` 에 있습니다.
