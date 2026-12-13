#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""서울 통합 허브 로컬 검증 — HTTP 200 · 384px 넘침 · 1280px 렌더 · 검색·가까운순 · 콘솔오류."""
import functools
import http.server
import json
import os
import re
import socketserver
import threading
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "out"
OUT.mkdir(exist_ok=True)
PORT = int(os.environ.get("VPORT", "8791"))
UA_MOBILE = ("Mozilla/5.0 (Linux; Android 13; SM-S911N) AppleWebKit/537.36 "
             "(KHTML, like Gecko) SamsungBrowser/23.0 Chrome/115.0.0.0 Mobile Safari/537.36")


class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve():
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", PORT), functools.partial(Q, directory=str(ROOT)))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def http_status(path):
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{PORT}{path}", timeout=10) as r:
            return r.status, len(r.read())
    except Exception as e:
        return "ERR", str(e)


def main():
    serve()
    rep = {"http": {}, "console": [], "pageerror": [], "request_fail": [], "widths": {}, "checks": {}}
    for p in ["/", "/index.html", "/guide/", "/manifest.json", "/sw.js", "/banner.jpg",
              "/og.jpg", "/robots.txt", "/sitemap.xml", "/icon-192.png", "/icon-512.png"]:
        rep["http"][p] = http_status(p)

    with sync_playwright() as pw:
        br = pw.chromium.launch(args=["--no-sandbox"])

        # ── 모바일 384px ─────────────────────────────────────────────
        ctx = br.new_context(viewport={"width": 384, "height": 832}, device_scale_factor=1,
                             user_agent=UA_MOBILE, locale="ko-KR",
                             geolocation={"latitude": 37.5665, "longitude": 126.9780,
                                          "accuracy": 30}, permissions=["geolocation"])
        pg = ctx.new_page()
        pg.on("console", lambda m: rep["console"].append({"w": 384, "type": m.type, "text": m.text[:300]})
              if m.type == "error" else None)
        pg.on("pageerror", lambda e: rep["pageerror"].append({"w": 384, "text": str(e)[:300]}))
        pg.on("requestfailed", lambda r: rep["request_fail"].append([r.url[:120], r.failure]))
        pg.on("response", lambda r: rep["request_fail"].append([r.status, r.url[:120]]) if r.status >= 400 else None)
        pg.goto(f"http://127.0.0.1:{PORT}/?notrack=1", wait_until="load", timeout=60000)
        pg.wait_for_timeout(1200)

        rep["widths"]["384"] = pg.evaluate("({sw:document.documentElement.scrollWidth,iw:innerWidth,"
                                           "bw:document.body.scrollWidth,ch:document.documentElement.clientWidth})")
        rep["checks"]["cards_384"] = pg.evaluate("""() => {
          const lis=[...document.querySelectorAll('#regions > li')];
          return {total:lis.length,
                  open:lis.filter(l=>l.querySelector('a.card')).length,
                  soon:lis.filter(l=>l.querySelector('.card.soon')).length,
                  first3:lis.slice(0,4).map(l=>l.getAttribute('data-name')),
                  text:document.body.innerText.replace(/\\s+/g,' ').slice(0,120)};
        }""")
        rep["checks"]["text_issues_384"] = pg.evaluate("""() => {
          const t=document.body.innerText;
          return {undef:(t.match(/undefined/g)||[]).length, nan:(t.match(/NaN/g)||[]).length,
                  nul:(t.match(/null/g)||[]).length, phone:(t.match(/010-\\d{4}/g)||[]).length};
        }""")
        rep["checks"]["forbidden_snippets"] = pg.evaluate("""() => {
          const h=document.documentElement.outerHTML;
          return {intent:(h.match(/intent:\\/\\//g)||[]).length,
                  coupangIntent:(h.match(/coupangIntent|coupangAppHandoff/g)||[]).length,
                  key:(h.match(/AIza[0-9A-Za-z_-]{10,}/g)||[]).length};
        }""")
        pg.screenshot(path=str(OUT / "hub-384.png"), full_page=True)

        # 검색
        pg.fill("#q", "강남")
        pg.wait_for_timeout(300)
        rep["checks"]["search_gangnam"] = pg.evaluate("""() => {
          const vis=[...document.querySelectorAll('#regions > li')].filter(l=>!l.hidden);
          return {n:vis.length, names:vis.map(l=>l.getAttribute('data-name')),
                  msg:(document.getElementById('geomsg')||{}).textContent,
                  emptyHidden:document.getElementById('empty').hidden};
        }""")
        pg.fill("#q", "없는동네")
        pg.wait_for_timeout(300)
        rep["checks"]["search_none"] = pg.evaluate("""() => ({
          emptyHidden:document.getElementById('empty').hidden,
          emptyText:(document.getElementById('empty').innerText||'').replace(/\\s+/g,' '),
          msg:(document.getElementById('geomsg')||{}).textContent})""")
        pg.click("#emptyreset")
        pg.wait_for_timeout(300)
        rep["checks"]["search_reset"] = pg.evaluate("""() => ({
          visible:[...document.querySelectorAll('#regions > li')].filter(l=>!l.hidden).length,
          val:document.getElementById('q').value})""")

        # 가까운순 (시청 좌표)
        pg.click("#geobtn")
        pg.wait_for_timeout(900)
        rep["checks"]["geo_sorted"] = pg.evaluate("""() => {
          const lis=[...document.querySelectorAll('#regions > li')];
          return {pressed:document.getElementById('geobtn').getAttribute('aria-pressed'),
                  order:lis.slice(0,6).map(l=>l.getAttribute('data-name')),
                  dist:lis.slice(0,3).map(l=>{const d=l.querySelector('.distb');return d&&!d.hidden?d.textContent:'';}),
                  msg:document.getElementById('geomsg').textContent};
        }""")
        pg.screenshot(path=str(OUT / "hub-384-geo.png"), full_page=True)
        pg.click("#geobtn")
        pg.wait_for_timeout(500)
        rep["checks"]["geo_reset"] = pg.evaluate("""() => {
          const lis=[...document.querySelectorAll('#regions > li')];
          return {pressed:document.getElementById('geobtn').getAttribute('aria-pressed'),
                  first:lis.slice(0,4).map(l=>l.getAttribute('data-name')),
                  distVisible:[...document.querySelectorAll('.distb')].filter(d=>!d.hidden).length};
        }""")

        # 위치 거부
        ctx2 = br.new_context(viewport={"width": 384, "height": 832}, user_agent=UA_MOBILE, locale="ko-KR")
        pg2 = ctx2.new_page()
        pg2.goto(f"http://127.0.0.1:{PORT}/?notrack=1", wait_until="load", timeout=60000)
        pg2.click("#geobtn")
        pg2.wait_for_timeout(1200)
        rep["checks"]["geo_denied"] = pg2.evaluate("""() => ({
          msg:document.getElementById('geomsg').textContent,
          warn:document.getElementById('geomsg').className,
          pressed:document.getElementById('geobtn').getAttribute('aria-pressed')})""")
        ctx2.close()

        # PWA 설치 버튼 → 모달
        pg.click("#installBtn")
        pg.wait_for_timeout(1600)
        rep["checks"]["install_modal"] = pg.evaluate("""() => ({
          hidden:document.getElementById('imodal').hidden,
          steps:document.querySelectorAll('#imosbody .im-step').length})""")
        pg.keyboard.press("Escape")
        ctx.close()

        # ── 412px / 데스크톱 1280px ──────────────────────────────────
        for w, h in [(412, 915), (1280, 900)]:
            ctx3 = br.new_context(viewport={"width": w, "height": h}, locale="ko-KR",
                                  geolocation={"latitude": 37.5145, "longitude": 127.1059},
                                  permissions=["geolocation"])
            p3 = ctx3.new_page()
            p3.on("console", lambda m, w=w: rep["console"].append({"w": w, "type": m.type, "text": m.text[:300]})
                  if m.type == "error" else None)
            p3.on("pageerror", lambda e, w=w: rep["pageerror"].append({"w": w, "text": str(e)[:300]}))
            p3.goto(f"http://127.0.0.1:{PORT}/?notrack=1", wait_until="load", timeout=60000)
            p3.wait_for_timeout(1000)
            rep["widths"][str(w)] = p3.evaluate("({sw:document.documentElement.scrollWidth,"
                                                "iw:innerWidth,bw:document.body.scrollWidth,"
                                                "ch:document.documentElement.clientWidth})")
            rep["checks"][f"cols_{w}"] = p3.evaluate("""() => {
              const g=document.getElementById('regions');
              const cs=getComputedStyle(g);
              const card=document.querySelector('.card');
              return {cols:cs.gridTemplateColumns.split(' ').length,
                      cardH:Math.round(card.getBoundingClientRect().height),
                      rows:document.querySelectorAll('#regions > li').length,
                      overflowY:(document.documentElement.scrollWidth>document.documentElement.clientWidth)};
            }""")
            p3.screenshot(path=str(OUT / f"hub-{w}.png"), full_page=True)
            ctx3.close()

        # ── 가이드 페이지 ────────────────────────────────────────────
        ctx4 = br.new_context(viewport={"width": 384, "height": 832}, user_agent=UA_MOBILE, locale="ko-KR")
        p4 = ctx4.new_page()
        p4.on("pageerror", lambda e: rep["pageerror"].append({"w": "guide", "text": str(e)[:300]}))
        p4.goto(f"http://127.0.0.1:{PORT}/guide/", wait_until="load", timeout=60000)
        p4.wait_for_timeout(600)
        rep["checks"]["guide"] = p4.evaluate("""() => ({
          sw:document.documentElement.scrollWidth, iw:innerWidth,
          h1:(document.querySelector('h1')||{}).textContent,
          rows:document.querySelectorAll('tbody tr').length,
          links:document.querySelectorAll('a').length})""")
        p4.screenshot(path=str(OUT / "guide-384.png"), full_page=True)
        ctx4.close()
        br.close()

    (ROOT / "out" / "verify.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(rep, ensure_ascii=False, indent=1)[:12000])


if __name__ == "__main__":
    main()
