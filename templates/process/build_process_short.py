#!/usr/bin/env python3
"""Build a "how JARVIS research works" Short/Reel (1080x1920 MP4, ~21s) from a day's card JSON.

Usage: python3 templates/process/build_process_short.py cards/YYYY-MM-DD/<slug>.json --source "NHL.com game recap" [--out <mp4>]

It only re-uses facts already on the verified card (nugget hit/total/head/player, teams, time).
It never adds odds, picks, grades or results. Writes <slug>-process.mp4 next to the JSON by default.
"""
import argparse, html, json, pathlib, subprocess, tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
B = json.loads((ROOT / "templates/v3/brand.json").read_text())
FONTS = ROOT / "assets/fonts"
LOGO = ROOT / B["logo"]

CSS = f"""
@font-face{{font-family:Anton;src:url('{(FONTS/'anton-latin-400-normal.woff2').as_uri()}')}}
@font-face{{font-family:Inter;font-weight:700;src:url('{(FONTS/'inter-latin-700-normal.woff2').as_uri()}')}}
@font-face{{font-family:Inter;font-weight:900;src:url('{(FONTS/'inter-latin-900-normal.woff2').as_uri()}')}}
@font-face{{font-family:Mono;src:url('{(FONTS/'jetbrains-mono-latin-700-normal.woff2').as_uri()}')}}
*{{margin:0;box-sizing:border-box}}
body{{width:1080px;height:1920px;background:radial-gradient(1200px 900px at 50% 30%,#16202c,{B['ink']});color:{B['white']};
 font-family:Inter;display:flex;flex-direction:column;padding:90px 80px;overflow:hidden}}
.top{{display:flex;align-items:center;gap:22px}} .top img{{height:110px}}
.brand{{font-family:Anton;font-size:58px;letter-spacing:1px}} .brand b{{color:{B['lime']};font-weight:400}}
.mid{{flex:1;display:flex;flex-direction:column;justify-content:center;gap:40px}}
.step{{font-family:Mono;font-size:40px;color:{B['cyan']};letter-spacing:4px}}
h1{{font-family:Anton;font-weight:400;font-size:150px;line-height:1;text-transform:uppercase}}
h1 em{{font-style:normal;color:{B['lime']}}}
p{{font-size:52px;line-height:1.3;font-weight:700;color:#c9d2de}}
.big{{font-family:Anton;font-size:300px;color:{B['lime']};line-height:1}}
.grid{{display:flex;flex-wrap:wrap;gap:16px;max-width:920px}}
.grid i{{width:70px;height:70px;border-radius:10px;background:{B['lime']}}} .grid i.x{{background:transparent;border:5px solid #44505f}}
.pill{{align-self:flex-start;background:{B['card']};border:3px solid {B['line']};border-radius:20px;padding:26px 34px;font-family:Mono;font-size:40px;color:{B['white']}}}
.cta{{background:{B['lime']};color:{B['ink']};font-family:Anton;font-size:76px;text-align:center;padding:34px 20px;border-radius:24px}}
.url{{text-align:center;font-family:Anton;font-size:70px;letter-spacing:2px}}
.fine{{text-align:center;font-size:30px;color:#8a94a6;margin-top:24px}}
"""


def page(inner):
    return (f"<!doctype html><html><head><meta charset='utf-8'><style>{CSS}</style></head><body>"
            f"<div class='top'><img src='{LOGO.as_uri()}'><div class='brand'>JARVIS <b>SPORTS AI</b></div></div>"
            f"<div class='mid'>{inner}</div><div class='fine'>Research, not picks. {html.escape(B['fine'])}</div></body></html>")


def slides(d, source):
    e = html.escape
    n = d["nugget"]; a, h = d["away"], d["home"]
    hit, tot = int(n["hit"]), int(n["total"])
    head = n["head"].split(":", 1)[-1].strip()
    grid = "".join("<i></i>" if i < hit else "<i class='x'></i>" for i in range(tot))
    return [
        page(f"<div class='step'>// HOW THE RESEARCH WORKS</div><h1>How JARVIS<br>reads a <em>game</em></h1>"
             f"<p>{e(a['name'])} at {e(h['name'])} · {e(d['time'])}</p>"),
        page(f"<div class='step'>STEP 1 · PULL THE LOGS</div><h1>Every game.<br><em>This season.</em></h1>"
             f"<p>JARVIS starts from each player's real game log, current season only.</p>"),
        page(f"<div class='step'>STEP 2 · PICK A STAT LEVEL</div><h1>{e(n['player'].split()[-1])}:<br><em>{e(head)}</em></h1>"
             f"<p>One clear stat level, the same for every game.</p>"),
        page(f"<div class='step'>STEP 3 · COUNT EVERY GAME</div><div class='big'>{hit}/{tot}</div><div class='grid'>{grid}</div>"
             f"<p>{e(n['text'])}</p>"),
        page(f"<div class='step'>STEP 4 · CHECK THE SOURCE</div><h1>No guesses.<br><em>Verified.</em></h1>"
             f"<div class='pill'>SOURCE: {e(source)}</div><p>Hits and games are counted, never rounded up.</p>"),
        page(f"<div class='step'>// YOUR TURN</div><h1>See it on<br><em>2 real cards</em></h1>"
             f"<div class='cta'>FREE 2-CARD RESEARCH SAMPLE</div><div class='url'>{e(B['url'])}</div>"),
    ]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("card"); ap.add_argument("--source", required=True); ap.add_argument("--out")
    a = ap.parse_args()
    card = pathlib.Path(a.card).resolve(); d = json.loads(card.read_text())
    out = pathlib.Path(a.out) if a.out else card.with_name(card.stem + "-process.mp4")
    from playwright.sync_api import sync_playwright
    with tempfile.TemporaryDirectory() as td, sync_playwright() as pw:
        br = pw.chromium.launch(); pg = br.new_page(viewport={"width": 1080, "height": 1920})
        pngs = []
        for i, s in enumerate(slides(d, a.source)):
            f = pathlib.Path(td) / f"s{i}.html"; f.write_text(s); pg.goto(f.as_uri()); pg.wait_for_timeout(300)
            p = pathlib.Path(td) / f"s{i}.png"; pg.screenshot(path=str(p)); pngs.append(p)
        br.close()
        durs = [3.5] * len(pngs); fade = 0.4
        ins = sum((["-loop", "1", "-t", str(t), "-i", str(p)] for p, t in zip(pngs, durs)), [])
        chain, prev, off = [], "[0:v]", 0.0
        for i in range(1, len(pngs)):
            off += durs[i - 1] - fade
            chain.append(f"{prev}[{i}:v]xfade=transition=slideleft:duration={fade}:offset={off:.2f}[v{i}]"); prev = f"[v{i}]"
        total = sum(durs) - fade * (len(pngs) - 1)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *ins, "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
                        "-filter_complex", ";".join(chain) + f";{prev}format=yuv420p,fps=30[v]",
                        "-map", "[v]", "-map", f"{len(pngs)}:a", "-t", f"{total:.2f}", "-c:v", "libx264", "-preset", "veryfast",
                        "-crf", "20", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(out)], check=True)
    print("wrote", out)


if __name__ == "__main__":
    main()
