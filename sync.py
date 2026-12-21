"""Keep Dr. Sameh Armia's page in step with his Drive folder.

Runs on a schedule from GitHub Actions (and by hand). It lists the public Drive
folder, and for every video that is not in reels.json yet it:

  * downloads the original,
  * encodes a web playback copy (H.264 High@4.0, 720x1280, yuv420p, AAC, faststart),
  * cuts a poster from the first second,
  * uploads the original to this repo's "originals" release,
  * appends it to reels.json,
  * and rebuilds index.html from the manifest.

Nothing new means no commit and no push.

    python3 sync.py            # sync and rebuild
    python3 sync.py --check    # list what it sees, change nothing
"""

import json
import mimetypes
import os
import re
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request

import gdown

HERE = os.path.dirname(os.path.abspath(__file__))
FOLDER_ID = "1ioG8Kq0p92WRBMDDLcsSspsdaT7VLjWT"
MANIFEST = os.path.join(HERE, "reels.json")
API = "https://api.github.com"


def load():
    if not os.path.exists(MANIFEST):
        return []
    with open(MANIFEST, encoding="utf-8") as fh:
        return json.load(fh)


def save(reels):
    with open(MANIFEST, "w", encoding="utf-8") as fh:
        json.dump(reels, fh, ensure_ascii=False, indent=2)
        fh.write("\n")


def slug(name):
    stem = re.sub(r"\.(mp4|mov|m4v)$", "", name, flags=re.I)
    stem = re.sub(r"[^a-z0-9]+", "-", stem.lower()).strip("-")
    return stem or "reel"


def folder_files():
    """Every video in the public folder, as (drive_id, name)."""
    out = gdown.download_folder(id=FOLDER_ID, output=tempfile.mkdtemp(),
                                quiet=True, skip_download=True, use_cookies=False)
    files = []
    for f in out or []:
        name = os.path.basename(f.path)
        if name.lower().endswith((".mp4", ".mov", ".m4v")):
            files.append((f.id, name))
    return files


def media_env():
    """Do not expose the upload credential to media parsers or encoders."""
    env = os.environ.copy()
    env.pop("GITHUB_TOKEN", None)
    return env


def probe(path):
    cmd = ["ffprobe", "-v", "error", "-select_streams", "v:0",
           "-show_entries", "stream=width,height", "-show_entries", "format=duration",
           "-of", "default=nw=1:nk=1", path]
    values = subprocess.run(cmd, capture_output=True, text=True, check=True,
                            env=media_env()).stdout.split()
    return float(values[-1])


def encode(src, dst):
    cmd = ["ffmpeg", "-v", "error", "-y", "-i", src,
           "-vf", "scale=720:1280:force_original_aspect_ratio=decrease,pad=720:1280:(ow-iw)/2:(oh-ih)/2",
           "-c:v", "libx264", "-profile:v", "high", "-level", "4.0", "-pix_fmt", "yuv420p",
           "-crf", "27", "-preset", "veryfast", "-c:a", "aac", "-b:a", "96k", "-ac", "2",
           "-movflags", "+faststart", dst]
    subprocess.run(cmd, check=True, env=media_env())


def poster(src, dst):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "1", "-i", src, "-frames:v", "1",
                    "-vf", "scale=720:-2", "-q:v", "4", dst], check=True, env=media_env())


def gh(path, token, method="GET", data=None, raw=None, ctype=None):
    url = API + path
    body = None
    if raw is not None:
        body = raw
    elif data is not None:
        body = json.dumps(data).encode()
    req = urllib.request.Request(url, data=body, method=method)
    req.add_header("Authorization", "token " + token)
    req.add_header("Accept", "application/vnd.github+json")
    if ctype:
        req.add_header("Content-Type", ctype)
    elif data is not None:
        req.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read() or b"{}")


def upload_original(repo, token, stem, path):
    """Put the original on the 'originals' release so the download button works."""
    try:
        rel = gh("/repos/%s/releases/tags/originals" % repo, token)
    except urllib.error.HTTPError as exc:
        if exc.code != 404:
            raise
        rel = gh("/repos/%s/releases" % repo, token, "POST",
                 {"tag_name": "originals", "name": "Originals",
                  "body": "Original files from the shoot, served to the download buttons."})
    name = stem + ".mp4"
    ctype = mimetypes.guess_type(name)[0] or "video/mp4"
    with open(path, "rb") as fh:
        payload = fh.read()
    url = "https://uploads.github.com/repos/%s/releases/%d/assets?name=%s" % (repo, rel["id"], name)
    req = urllib.request.Request(url, data=payload, method="POST")
    req.add_header("Authorization", "token " + token)
    req.add_header("Content-Type", ctype)
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read())


def main():
    check = "--check" in sys.argv
    reels = load()
    known = {r["drive_id"] for r in reels}
    files = folder_files()
    print("folder: %d videos, manifest: %d" % (len(files), len(reels)))
    new = [(i, n) for i, n in files if i not in known]
    if not new:
        print("nothing new")
        return 0
    print("new: " + ", ".join(n for _, n in new))
    if check:
        return 0

    token = os.environ.get("GITHUB_TOKEN")
    repo = os.environ.get("GITHUB_REPOSITORY")
    if not token or not repo:
        print("GITHUB_TOKEN / GITHUB_REPOSITORY missing", file=sys.stderr)
        return 2

    videos = os.path.join(HERE, "assets", "videos")
    posters = os.path.join(HERE, "assets", "posters")
    os.makedirs(videos, exist_ok=True)
    os.makedirs(posters, exist_ok=True)

    for drive_id, name in new:
        stem = slug(name)
        taken = {r["stem"] for r in reels}
        base, n = stem, 2
        while stem in taken:
            stem = "%s-%d" % (base, n)
            n += 1
        with tempfile.TemporaryDirectory() as tmp:
            original = os.path.join(tmp, stem + ".mp4")
            print("downloading", name)
            gdown.download(id=drive_id, output=original, quiet=True, use_cookies=False)
            duration = probe(original)
            web = os.path.join(videos, stem + ".mp4")
            print("encoding", stem)
            encode(original, web)
            poster(original, os.path.join(posters, stem + ".jpg"))
            print("uploading original", stem)
            upload_original(repo, token, stem, original)
            reels.append(dict(stem=stem, drive_id=drive_id, duration=round(duration, 1),
                              orig_size=os.path.getsize(original),
                              web_size=os.path.getsize(web)))
        save(reels)

    save(reels)
    import render
    render.main()
    print("rebuilt with %d reels" % len(reels))
    return 0


if __name__ == "__main__":
    sys.exit(main())
