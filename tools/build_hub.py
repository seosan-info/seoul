#!/usr/bin/env python3
"""서울 통합생활정보 허브 생성기.

`tools/regions.json`(자치구 25곳)을 읽어
  · index.html          — 자치구 카드 그리드 + 검색 + 가까운순 + 할인·핫딜 링크
  · guide/index.html    — 검색 유입용 자치구별 정적 목록
  · sitemap.xml         — 허브·가이드 두 주소
을 다시 만든다. 지역 사이트(`/workspace/work/seoul-*`)가 로컬에 있으면
`tools/gen_guide.py`의 Site 로 수록 건수를 읽어 가이드 표에 채운다.

사용법 (이 폴더에서):
    python3 tools/build_hub.py            # index.html·guide·sitemap 생성
    python3 tools/build_hub.py --dry-run  # 파일을 쓰지 않고 계획만
    python3 tools/build_hub.py --check    # 생성 뒤 구조 검사 결과까지 출력

자치구 사이트를 개통하면 tools/regions.json 의 open 을 true 로 바꾸고 다시 돌린다.
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent          # /workspace/work/seoul
SITES_DIR = ROOT.parent     # /workspace/work
sys.path.insert(0, str(HERE))

BASE = "https://seosan-info.github.io/seoul/"
GUIDE_TAB_DEF = [
    ("hospital", "🏥 병의원·약국", "병의원·약국"),
    ("mart", "🛒 마트·편의", "마트·편의"),
    ("sports", "💪 운동·체육", "운동·체육"),
    ("kids", "🛝 놀이터·키즈", "놀이터·키즈"),
    ("trip", "🚗 아이 나들이", "아이 나들이"),
    ("event", "🎉 축제·공연", "축제·공연"),
    ("deal", "🎁 내주변할인", "할인·이벤트"),
    ("bus", "🚌 버스노선표", "버스노선표"),
]
HUB_NAV = [
    ("충남·세종", "https://seosan-info.github.io/"),
    ("서울", BASE),
    ("경기", "https://seosan-info.github.io/gyeonggi/"),
    ("전북", "https://seosan-info.github.io/jeonbuk/"),
    ("전남·광주", "https://seosan-info.github.io/jeonnam/"),
    ("충북", "https://seosan-info.github.io/chungbuk/"),
    ("강원", "https://seosan-info.github.io/gangwon/"),
    ("경북", "https://seosan-info.github.io/gyeongbuk/"),
    ("경남", "https://seosan-info.github.io/gyeongnam/"),
]
VERIFY = """<meta name="google-site-verification" content="LnQcZxpckdjcC6m1n7itm77sTdT8FqLbrXxszqJqA2k" />
<meta name="naver-site-verification" content="01f150ed731255cdedc901c8637d83a8ed151143" />"""


def esc(s) -> str:
    return html.escape("" if s is None else str(s), quote=True)


def fmt(n) -> str:
    try:
        return f"{int(n):,}"
    except (TypeError, ValueError):
        return str(n)


def rgba(hex_color: str, alpha: float) -> str:
    h = hex_color.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return f"rgba({r},{g},{b},{alpha})"


def load_regions() -> dict:
    return json.loads((HERE / "regions.json").read_text(encoding="utf-8"))


def counts_for(regions):
    """로컬에 index.html 이 있는 자치구 사이트에서 수록 건수를 읽는다."""
    out = {}
    try:
        import gen_guide as G
    except Exception as e:  # pragma: no cover
        print(f"[warn] gen_guide 를 읽지 못했습니다: {e}")
        return out
    for r in regions:
        if not r.get("open"):
            continue
        repo = SITES_DIR / r["slug"]
        if not (repo / "index.html").is_file():
            print(f"[warn] {r['slug']}: 로컬 index.html 이 없어 건수를 비웁니다")
            continue
        try:
            s = G.Site(repo)
            out[r["slug"]] = {"label": s.label, "updated": s.updated,
                              "counts": dict(s.tabs), "about": s.info.get("about", "")}
            print(f"[counts] {r['name']:<6} {s.tabs}")
        except Exception as e:
            print(f"[warn] {r['slug']}: 건수를 읽지 못했습니다 ({e})")
    return out


def ordered(regions):
    """열린 자치구를 먼저, 그 안에서 regions.json 순서대로."""
    return sorted(regions, key=lambda r: (0 if r.get("open") else 1, regions.index(r)))


def render_cards(regions) -> str:
    rows = []
    for r in ordered(regions):
        style = (f'--c:{r["color"]};--cb:{rgba(r["color"], .13)};--ct:{rgba(r["color"], .055)}')
        common = (f'data-r="{esc(r["slug"].replace("seoul-", ""))}" data-name="{esc(r["name"])}" '
                  f'data-en="{esc(r["en"])}" data-lat="{r["lat"]}" data-lng="{r["lng"]}"')
        if r.get("open"):
            rows.append(
                f'      <li {common} data-open="1"><a class="card" style="{style}" '
                f'href="https://seosan-info.github.io/{esc(r["slug"])}/">'
                f'<b>{esc(r["name"])}</b><i class="distb" hidden></i>'
                f'<span class="ar" aria-hidden="true"></span></a></li>'
            )
        else:
            rows.append(
                f'      <li {common} data-open="0"><div class="card soon" style="{style}">'
                f'<b>{esc(r["name"])}</b><i class="distb" hidden></i>'
                f'<span class="soonp" aria-hidden="true">준비 중</span></div></li>'
            )
    return "\n".join(rows)


def render_quick(regions) -> str:
    rows = ['        <a class="qlink hot" href="https://seosan-info.github.io/hotdeal/">🔥 오늘의 실시간핫딜 <span class="qa" aria-hidden="true">→</span></a>']
    for r in regions:
        if not r.get("open"):
            continue
        site = f'https://seosan-info.github.io/{r["slug"]}/'
        deal = f"{site}guide/deal/"
        if not (SITES_DIR / r["slug"] / "guide" / "deal" / "index.html").is_file():
            deal = site
        rows.append(f'        <a class="qlink" href="{esc(deal)}">🎁 {esc(r["name"])} 내주변할인</a>')
    return "\n".join(rows)


def render_hubnav() -> str:
    rows = []
    for label, url in HUB_NAV:
        if url == BASE:
            rows.append(f'      <a class="hubnav-link" href="{esc(url)}" aria-current="page">{esc(label)}'
                        f'<span class="sr"> · 현재 보고 있는 권역</span></a>')
        else:
            rows.append(f'      <a class="hubnav-link" href="{esc(url)}">{esc(label)}'
                        f'<span class="hn-ar" aria-hidden="true"></span></a>')
    return "\n".join(rows)


def jsonld(regions) -> str:
    opened = [r for r in regions if r.get("open")]
    obj = {
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "name": "서울 통합생활정보",
        "url": BASE,
        "description": "서울 25개 자치구의 시내버스·지하철 시간표, 야간·휴일 병원·약국, 아이랑 갈 만한 곳, 축제·공연, 마트 휴무일·할인을 자치구별로 모은 생활정보 허브입니다.",
        "inLanguage": "ko-KR",
        "isPartOf": {"@type": "WebSite", "name": "서울 통합생활정보", "url": BASE},
        "breadcrumb": {
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "생활정보 전체", "item": "https://seosan-info.github.io/"},
                {"@type": "ListItem", "position": 2, "name": "서울특별시", "item": BASE},
            ],
        },
        "hasPart": [
            {"@type": "WebPage", "name": f'{r["name"]} 생활정보',
             "url": f'https://seosan-info.github.io/{r["slug"]}/'} for r in opened
        ],
    }
    s = json.dumps(obj, ensure_ascii=False).replace("</", "<\\/")
    return f'<script type="application/ld+json">{s}</script>'


def build_index(regions, hub) -> str:
    tpl = (HERE / "index.template.html").read_text(encoding="utf-8")
    opened = [r for r in regions if r.get("open")]
    names = [r["name"] for r in opened]
    short = [n[:-1] if n.endswith("구") else n for n in names]
    total, n_open = len(regions), len(opened)
    hero_sub = (f'종로·중구부터 강남·송파·강동까지, 서울 {total}개 자치구 생활정보를 한 곳에서 골라 보세요. '
                f'지금은 {"·".join(short)} {n_open}개 구가 열려 있습니다.')
    if n_open == total:
        hero_sub = f'서울 {total}개 자치구 생활정보를 한 곳에서 골라 보세요. 자치구를 누르면 그 동네 생활정보로 바로 갑니다.'
        grid_note = f'<b>서울 {total}개 자치구</b>가 모두 열려 있습니다. 이름을 누르면 그 동네 생활정보로 바로 갑니다.'
    else:
        grid_note = (f'지금은 <b>{"·".join(short)}</b> {n_open}개 구가 열려 있습니다. '
                     f'나머지 {total - n_open}개 구는 사이트가 열리는 대로 이 목록에서 바로 연결됩니다.')
    foot = f'서울 통합생활정보 · 자치구 {total}곳(열린 곳 {n_open}곳) · 네이버지도·카카오맵 교차확인'
    out = tpl
    out = out.replace("{{VERIFY}}", VERIFY)
    out = out.replace("{{JSONLD}}", jsonld(regions))
    out = out.replace("{{HERO_SUB}}", hero_sub)
    out = out.replace("{{GRID_NOTE}}", grid_note)
    out = out.replace("{{CARDS}}", render_cards(regions))
    out = out.replace("{{QUICK}}", render_quick(regions))
    out = out.replace("{{HUBNAV}}", render_hubnav())
    out = out.replace("{{FOOT_INFO}}", foot)
    out = out.replace("{{OPEN_N}}", str(n_open))
    left = re.findall(r"\{\{[A-Z_]+\}\}", out)
    if left:
        raise SystemExit(f"치환하지 못한 토큰: {sorted(set(left))}")
    return out


def build_guide(regions, hub, counts) -> str:
    opened = [r for r in regions if r.get("open")]
    rest = [r for r in regions if not r.get("open")]
    tot = {}
    for r in opened:
        c = counts.get(r["slug"], {}).get("counts") or {}
        for k, v in c.items():
            tot[k] = tot.get(k, 0) + (v or 0)
    path = "guide/"
    title = (f"서울 자치구별 생활정보 가이드 — 병의원·마트·나들이·축제 목록 "
             f"({len(opened)}개 구 열림) | 서울 통합생활정보")
    desc = (f"서울 25개 자치구의 생활정보를 자치구별로 모았습니다. 지금 열린 "
            f"{', '.join(r['name'] for r in opened)}의 병의원·약국 {fmt(tot.get('hospital', 0))}곳, "
            f"마트·편의 {fmt(tot.get('mart', 0))}곳, 운동·체육 {fmt(tot.get('sports', 0))}곳, "
            f"놀이터·키즈 {fmt(tot.get('kids', 0))}곳, 아이 나들이 {fmt(tot.get('trip', 0))}곳, "
            f"축제·공연 {fmt(tot.get('event', 0))}건, 할인 브랜드 {fmt(tot.get('deal', 0))}곳을 이름·주소·전화와 함께 정리했습니다.")
    h1 = "서울 자치구별 생활정보 가이드"
    lead = (f"서울 25개 자치구 중 지금 열린 {len(opened)}곳의 목록으로 바로 갑니다. "
            f"표의 숫자를 누르면 그 구의 주제별 목록이 나옵니다. 나머지 {len(rest)}개 구는 사이트가 열리는 대로 숫자가 채워집니다.")
    body = []
    body.append('<ul class="sum">')
    body.append(f'<li>지금 열린 자치구 <b>{len(opened)}곳</b> — {", ".join(esc(r["name"]) for r in opened)}</li>')
    body.append(f'<li>병의원·약국 <b>{fmt(tot.get("hospital", 0))}곳</b> · 마트·편의 <b>{fmt(tot.get("mart", 0))}곳</b> · '
                f'운동·체육 <b>{fmt(tot.get("sports", 0))}곳</b> · 놀이터·키즈 <b>{fmt(tot.get("kids", 0))}곳</b></li>')
    body.append(f'<li>아이 나들이 <b>{fmt(tot.get("trip", 0))}곳</b> (차로 3시간 안) · 축제·공연·전시 <b>{fmt(tot.get("event", 0))}건</b> · '
                f'할인 브랜드 <b>{fmt(tot.get("deal", 0))}개</b></li>')
    body.append("</ul>")

    body.append("<h2>자치구별 수록 건수</h2>")
    body.append('<p class="note">숫자를 누르면 그 주제의 목록으로 바로 갑니다. 아직 사이트가 없는 구는 <b>준비 중</b>으로 두었습니다.</p>')
    body.append('<div class="scrollwrap"><table><thead><tr><th>자치구</th>')
    for _, lbl, _ in GUIDE_TAB_DEF:
        body.append(f"<th>{esc(lbl.split(' ', 1)[-1])}</th>")
    body.append("</tr></thead><tbody>")
    for r in opened:
        u = f'https://seosan-info.github.io/{r["slug"]}/'
        c = counts.get(r["slug"], {}).get("counts") or {}
        body.append(f'<tr><td class="cell"><a href="{u}guide/"><b>{esc(r["name"])}</b></a></td>')
        for k, _, _ in GUIDE_TAB_DEF:
            v = c.get(k)
            if v:
                label_txt = "시간표" if k == "bus" else fmt(v)
                body.append(f'<td><a href="{u}guide/{k}/">{label_txt}</a></td>')
            else:
                body.append('<td class="cell">-</td>')
        body.append("</tr>")
    body.append("</tbody></table></div>")

    body.append("<h2>열린 자치구 바로가기</h2>")
    for r in opened:
        u = f'https://seosan-info.github.io/{r["slug"]}/'
        c = counts.get(r["slug"], {}).get("counts") or {}
        cnts = " · ".join(f"{lbl.split(' ', 1)[-1]} {fmt(c[k])}" for k, lbl, _ in GUIDE_TAB_DEF
                          if c.get(k) and k != "bus")
        body.append(f'<a class="card" href="{u}"><b>{esc(r["name"])} 생활정보</b>'
                    f'<span>{esc(cnts) if cnts else "자치구 사이트에서 바로 확인"}</span>'
                    f'<span>전체 목록 보기 →</span></a>')
    if rest:
        body.append(f"<h2>준비 중인 자치구 <span class=\"n\">{len(rest)}곳</span></h2>")
        body.append('<p class="note">사이트가 열리는 대로 서울 통합생활정보 첫 화면과 이 표에 바로 연결됩니다.</p>')
        body.append('<ul class="list"><li><p class="nm">' +
                    esc(" · ".join(r["name"] for r in rest)) + "</p>"
                    '<p class="meta">준비 중 — 알림을 원하시면 자치구 사이트의 정보 수정 제보로 알려 주세요.</p></li></ul>')

    if opened:
        body.append("<h2>주제별로 보기</h2>")
        for k, lbl, kr in GUIDE_TAB_DEF:
            arr = [r for r in opened if (counts.get(r["slug"], {}).get("counts") or {}).get(k)]
            if not arr:
                continue
            body.append(f"<h3>{esc(lbl)} — {esc(kr)}</h3>")
            body.append('<p class="links">' + "".join(
                f'<a href="https://seosan-info.github.io/{r["slug"]}/guide/{k}/">{esc(r["name"])}</a>' for r in arr) + "</p>")

    main = "\n".join(body)
    ld = json.dumps({
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "생활정보 전체", "item": "https://seosan-info.github.io/"},
            {"@type": "ListItem", "position": 2, "name": "서울 통합생활정보", "item": BASE},
            {"@type": "ListItem", "position": 3, "name": "자치구별 가이드", "item": BASE + path},
        ],
    }, ensure_ascii=False).replace("</", "<\\/")
    nav = "".join(
        f'<li><a href="https://seosan-info.github.io/{r["slug"]}/guide/">{esc(r["name"])}</a></li>' for r in opened)
    foot = (f'<h2>열린 자치구</h2>\n<ul>\n{nav}\n'
            f'<li><a href="{BASE}">🏠 서울 통합생활정보</a></li>\n</ul>')
    try:
        import gen_guide as G
        css = G.CSS
    except Exception:
        css = ""
    updated = hub.get("updated", "")
    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="robots" content="index,follow">
<link rel="canonical" href="{esc(BASE + path)}">
<meta property="og:type" content="article">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{esc(BASE + path)}">
<meta property="og:locale" content="ko_KR">
<meta name="twitter:card" content="summary">
<style>
{css}
/* 허브 가이드 보정: 좁은 화면에서 표는 가로 스크롤, 문장은 단어 단위로 끊는다 */
.lead,.sum li,.note,.card span{{word-break:keep-all}}
.scrollwrap table{{min-width:660px}}
.scrollwrap td.cell{{white-space:nowrap}}
</style>
<script type="application/ld+json">{ld}</script>
</head>
<body>
<header class="top"><div class="wrap">
<a class="back" href="{esc(BASE)}">← 서울 통합생활정보 열기</a>
<p class="site">서울 통합생활정보 · 자치구 {len(regions)}곳</p>
</div></header>
<main><div class="wrap">
<h1>{esc(h1)}</h1>
<p class="lead">{esc(lead)}</p>
<p class="stamp">자료 기준 {esc(updated)} · 각 자치구 사이트의 자료를 그대로 옮겨 적었습니다.</p>
{main}
</div></main>
<footer><div class="wrap">
{foot}
<p class="fine">서울 통합생활정보는 서울 25개 자치구의 시내버스·지하철 시간표, 야간·휴일 병원·약국, 아이랑 갈 만한 곳, 축제·공연, 마트 휴무일·할인을 한 장에 모은 생활정보 허브입니다. 이 페이지는 검색으로 바로 찾아올 수 있도록 자치구별 목록을 정리한 것입니다. 영업시간·요금·운행 시각은 바뀔 수 있으니 방문 전에 해당 자치구 사이트나 업소에 확인하세요.</p>
</div></footer>
</body>
</html>
"""


SITEMAP = """<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url>
    <loc>{base}</loc>
  </url>
  <url>
    <loc>{base}guide/</loc>
    <lastmod>{updated}</lastmod>
  </url>
</urlset>
"""

ROBOTS = """# {base}  (서울 통합생활정보 허브)
# robots.txt는 호스트 루트(https://seosan-info.github.io/robots.txt)에만 있으면
# 하위 경로 전체에 적용됩니다. 이 파일은 같은 내용을 허브 폴더에도 남겨 둔 것입니다.

User-agent: *
Allow: /

Sitemap: {base}sitemap.xml
"""


def write(path: Path, text: str, dry=False):
    if dry:
        print(f"[dry] {path} ({len(text.encode('utf-8')):,} bytes)")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    print(f"[write] {path.relative_to(ROOT)} ({len(text.encode('utf-8')):,} bytes)")


def check(files):
    for f in files:
        t = f.read_text(encoding="utf-8")
        body = re.sub(r"<script.*?</script>", " ", t, flags=re.S)
        body = re.sub(r"<style.*?</style>", " ", body, flags=re.S)
        text = re.sub(r"<[^>]+>", " ", body)
        text = re.sub(r"\s+", " ", text).strip()
        lds = re.findall(r'<script type="application/ld\+json">(.*?)</script>', t, re.S)
        ok = 0
        for s in lds:
            try:
                json.loads(s.replace("<\\/", "</"))
                ok += 1
            except Exception as e:
                print(f"  !! JSON-LD 오류 {f.name}: {e}")
        print(f"[check] {f.relative_to(ROOT)}  h1={len(re.findall(r'<h1[ >]', t))} "
              f"ld={ok}/{len(lds)} text={len(text):,} undefined={'undefined' in text}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    conf = load_regions()
    regions, hub = conf["regions"], conf["hub"]
    counts = counts_for(regions)
    idx = build_index(regions, hub)
    guide = build_guide(regions, hub, counts)
    write(ROOT / "index.html", idx, args.dry_run)
    write(ROOT / "guide" / "index.html", guide, args.dry_run)
    write(ROOT / "sitemap.xml", SITEMAP.format(base=BASE, updated=hub.get("updated", "")), args.dry_run)
    write(ROOT / "robots.txt", ROBOTS.format(base=BASE), args.dry_run)
    n_open = len([r for r in regions if r.get("open")])
    print(f"[done] 자치구 {len(regions)}곳 (열림 {n_open}곳) · 건수 읽은 사이트 {len(counts)}곳")
    if args.check:
        check([ROOT / "index.html", ROOT / "guide" / "index.html"])


if __name__ == "__main__":
    main()
