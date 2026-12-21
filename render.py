"""Build Dr. Sameh Armia's own site (separate repo: andrewsabry668-ai/dr-sameh-armia).

Each reel plays from this site and downloads as the original file from the shoot,
served from this repo's "originals" GitHub release (the files are 100 MB+, over the
100 MB limit for a normal git file). A smaller web copy downloads from the repo.

    cd /downloads && python3 build_sameh.py
"""

import hashlib
import json
import os
import shutil

OUT = os.path.dirname(os.path.abspath(__file__))
ANDREW = "/downloads/andrew-portfolio-site"
RELEASE_BASE = "https://github.com/andrewsabry668-ai/dr-sameh-armia/releases/download/originals/"

# file stem, duration, original size in bytes, web copy size in bytes
MANIFEST = os.path.join(OUT, "reels.json")
with open(MANIFEST, encoding="utf-8") as fh:
    REELS = [(r["stem"], r["duration"], r["orig_size"], r["web_size"]) for r in json.load(fh)]

FONTS = ["melange-400.woff2", "melange-500.woff2", "gt-america-400.woff2", "gt-america-700.woff2"]

DL_ICON = (
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" '
    'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<path d="M12 4v10"/><path d="m8 11 4 4 4-4"/><path d="M5 19h14"/></svg>'
)

CSS = """
:root { --bg: #12100c; --panel: #1b1710; --ink: #f5efdd; --ink-2: rgba(245,239,221,.62);
  --gold: #f2c614; --hair: rgba(245,239,221,.14);
  --display: "KMR Melange Grotesk", Georgia, serif; --body: "GT America", system-ui, sans-serif; }
@font-face { font-family: "KMR Melange Grotesk"; src: url("assets/fonts/melange-400.woff2") format("woff2"); font-weight: 400; font-display: swap; }
@font-face { font-family: "KMR Melange Grotesk"; src: url("assets/fonts/melange-500.woff2") format("woff2"); font-weight: 500; font-display: swap; }
@font-face { font-family: "GT America"; src: url("assets/fonts/gt-america-400.woff2") format("woff2"); font-weight: 400; font-display: swap; }
@font-face { font-family: "GT America"; src: url("assets/fonts/gt-america-700.woff2") format("woff2"); font-weight: 700; font-display: swap; }
* { box-sizing: border-box; }
html, body { margin: 0; padding: 0; background: var(--bg); color: var(--ink); }
body { font-family: var(--body); -webkit-font-smoothing: antialiased; }
.wrap { max-width: 940px; margin: 0 auto; padding: 34px 22px calc(48px + env(safe-area-inset-bottom, 0px)); }
.brand { text-align: center; margin-bottom: 30px; }
.brand-name { display: block; font-family: var(--display); font-size: 20px; letter-spacing: .01em; }
.brand-role { display: block; margin-top: 5px; font-size: 11px; letter-spacing: .3em; text-transform: uppercase; color: var(--gold); }
.hero { border-top: 1px solid var(--hair); padding-top: 26px; }
.label { margin: 0; font-size: 11px; letter-spacing: .22em; text-transform: uppercase; color: var(--ink-2); }
h1 { margin: 10px 0 6px; font-family: var(--display); font-weight: 400; font-size: clamp(34px, 7vw, 54px); line-height: 1.05; letter-spacing: -.01em; }
.ar { margin: 0 0 18px; font-size: 17px; color: var(--gold); direction: rtl; unicode-bidi: isolate; text-align: left; }
.lead { margin: 0; font-size: 16px; line-height: 1.62; color: var(--ink-2); max-width: 56ch; }
.meta { margin: 16px 0 0; font-size: 12.5px; letter-spacing: .04em; color: var(--ink-2); }
.reels { margin-top: 34px; }
.reel { margin: 0 0 30px; }
.video { position: relative; aspect-ratio: 9 / 16; border-radius: 14px; overflow: hidden; background: #000;
  border: 1px solid var(--hair); max-width: 340px; margin: 0 auto; }
.video video { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; display: block; background: #000; }
.play { position: absolute; inset: 0; width: 100%; height: 100%; padding: 0; border: 0; background: transparent; cursor: pointer; z-index: 2; }
.play span { position: absolute; left: 50%; top: 50%; transform: translate(-50%, -50%);
  width: 62px; height: 62px; border-radius: 50%; display: grid; place-items: center;
  border: 1px solid rgba(242,198,20,.7); background: rgba(18,16,12,.55); color: var(--gold);
  -webkit-backdrop-filter: blur(3px); backdrop-filter: blur(3px); }
.play svg { width: 22px; height: 22px; margin-left: 3px; }
.reel-head { max-width: 340px; margin: 14px auto 0; display: flex; align-items: baseline; justify-content: space-between; gap: 10px; }
.reel-name { font-size: 15px; font-weight: 700; letter-spacing: .01em; }
.reel-meta { font-size: 12px; color: var(--ink-2); }
.actions { max-width: 340px; margin: 10px auto 0; display: grid; gap: 8px; }
.dl { display: flex; align-items: center; justify-content: center; gap: 8px; padding: 12px 14px;
  border-radius: 11px; text-decoration: none; font-size: 13.5px; font-weight: 700;
  border: 1px solid rgba(242,198,20,.5); background: rgba(242,198,20,.1); color: var(--gold); }
.dl:hover, .dl:focus-visible { background: rgba(242,198,20,.18); border-color: rgba(242,198,20,.8); }
.dl svg { width: 16px; height: 16px; }
.dl small { font-weight: 400; color: rgba(245,239,221,.55); font-size: 12px; }
.dl.is-light { border-color: var(--hair); background: transparent; color: var(--ink-2); font-weight: 400; }
.dl.is-light:hover { color: var(--ink); border-color: rgba(245,239,221,.3); background: rgba(245,239,221,.04); }
.note { margin: 4px auto 0; max-width: 340px; font-size: 11.5px; line-height: 1.5; color: rgba(245,239,221,.45); }
footer { margin-top: 40px; padding-top: 22px; border-top: 1px solid var(--hair); font-size: 13px; color: var(--ink-2); }
footer a { color: var(--gold); text-decoration: none; }
footer a:hover { text-decoration: underline; }
@media (min-width: 760px) {
  .wrap { padding: 48px 30px 64px; }
  .grid { display: grid; grid-template-columns: 1fr 1fr; gap: 34px 28px; }
  .reel { margin: 0; }
  .hero { padding-top: 34px; }
}
"""

PLAY_SCRIPT = """<script>
document.querySelectorAll('.video').forEach(function (holder) {
  var video = holder.querySelector('video');
  var layer = holder.querySelector('.play');
  if (!video || !layer) return;
  layer.addEventListener('click', function (event) {
    event.preventDefault();
    var started = video.play();
    layer.remove();
    if (started && started.catch) started.catch(function () {});
  });
});
</script>"""


def fmt_mb(n):
    mb = n / 1048576.0
    return ("%.0f MB" % mb) if mb >= 10 else ("%.1f MB" % mb)


def fmt_dur(sec):
    m, s = divmod(int(round(sec)), 60)
    return "%d:%02d" % (m, s)


def reel_block(i, stem, dur, orig_size, web_size):
    label = "Reel %02d" % (i + 1)
    alt = "Dr. Sameh Armia, %s, %s" % (label, fmt_dur(dur))
    return (
        '<article class="reel">'
        '<div class="video">'
        '<video src="assets/videos/%s.mp4" poster="assets/posters/%s.jpg" controls playsinline '
        'webkit-playsinline preload="none" aria-label="%s"></video>'
        '<button type="button" class="play" aria-label="Play %s">'
        '<span aria-hidden="true"><svg viewBox="0 0 24 24" fill="currentColor"><path d="M9 6.5 18 12l-9 5.5z"/></svg></span>'
        "</button></div>"
        '<div class="reel-head"><span class="reel-name">%s</span><span class="reel-meta">%s &middot; 1080&times;1920</span></div>'
        '<div class="actions">'
        '<a class="dl" href="%s%s.mp4" download="%s.mp4">%s Download original <small>%s</small></a>'
        '<a class="dl is-light" href="assets/videos/%s.mp4" download="sameh-%s-web.mp4">Smaller copy <small>%s</small></a>'
        "</div>"
        '<p class="note">The original is the exact file from the shoot, full quality.</p>'
        "</article>"
        % (stem, stem, alt, label, label, fmt_dur(dur),
           RELEASE_BASE, stem, "sameh-" + stem, DL_ICON, fmt_mb(orig_size),
           stem, stem, fmt_mb(web_size))
    )


def main():
    reels = "".join(reel_block(i, r[0], r[1], r[2], r[3]) for i, r in enumerate(REELS))
    css_v = hashlib.sha1(CSS.encode("utf-8")).hexdigest()[:10]
    n = len(REELS)
    word = {1: "One", 2: "Two", 3: "Three", 4: "Four", 5: "Five", 6: "Six", 7: "Seven",
            8: "Eight", 9: "Nine", 10: "Ten"}.get(n, str(n))
    html = """<!doctype html>
<html lang="en" dir="ltr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="color-scheme" content="dark">
<title>Dr. Sameh Armia — Video work</title>
<meta name="description" content="Video work for Dr. Sameh Armia. %(word)s reels, filmed and edited by Andrew Sabry, with the original files ready to download.">
<meta property="og:type" content="article">
<meta property="og:title" content="Dr. Sameh Armia — Video work">
<meta property="og:description" content="%(word)s reels, filmed and edited by Andrew Sabry. Watch them here or download the original files.">
<meta name="theme-color" content="#12100c">
<link rel="icon" href="favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="styles.css?v=%(css_v)s">
</head>
<body>
<div class="wrap">
<div class="brand"><span class="brand-name">Andrew Sabry</span><span class="brand-role">Filmmaker</span></div>
<header class="hero">
<p class="label">Video work</p>
<h1>Dr. Sameh Armia</h1>
<p class="ar">شغل دكتور سامح</p>
<p class="lead">%(word)s reels filmed and edited for Dr. Sameh Armia. Watch them right here, and download the original file whenever you want it: no Drive link, no waiting.</p>
<p class="meta">%(count)d reels &middot; 1080&times;1920 &middot; originals included</p>
</header>
<section class="reels grid">%(reels)s</section>
<footer>
Filmed and edited by Andrew Sabry. <a href="https://andrewsabry668-ai.github.io/">See his work</a> &middot; <a href="https://wa.me/201207555850">WhatsApp 201207555850</a>
</footer>
</div>
%(script)s
</body>
</html>
""" % dict(css_v=css_v, reels=reels, script=PLAY_SCRIPT, word=word, count=n)

    open(os.path.join(OUT, "index.html"), "w", encoding="utf-8").write(html)
    open(os.path.join(OUT, "styles.css"), "w", encoding="utf-8").write(CSS)
    fav = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">'
           '<rect width="64" height="64" rx="14" fill="#12100c"/>'
           '<text x="32" y="43" text-anchor="middle" font-family="Georgia, serif" font-size="30" '
           'font-weight="700" fill="#f2c614">SA</text></svg>\n')
    open(os.path.join(OUT, "favicon.svg"), "w", encoding="utf-8").write(fav)
    os.makedirs(os.path.join(OUT, "assets", "fonts"), exist_ok=True)
    for f in FONTS:
        src = os.path.join(ANDREW, "assets", "fonts", f)
        if os.path.exists(src):
            shutil.copyfile(src, os.path.join(OUT, "assets", "fonts", f))
    print("built", OUT, len(html), "bytes")


if __name__ == "__main__":
    main()
