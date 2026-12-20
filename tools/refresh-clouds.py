#!/usr/bin/env python3
"""tools/refresh-clouds.py: the packaged clouds' five days, brought up to the newest on NASA GIBS.

    python3 tools/refresh-clouds.py --cvcpkg CVCPKG [--arigl ARIGL] [--sources DIR] [--work DIR]
                                    [--today YYYY-MM-DD] [--base BRANCH] [--pr] [--summary FILE]

CVCPKG is a checkout of cy-pca/cvcpkg (its remote `origin`). The steps:

 1. The newest five whole days. Going back from yesterday (UTC; --today sets the day), each day's
    MODIS cloud fraction map is fetched from GIBS's WMS as the nasa-earth-imagery recipe fetches
    it, from Aqua: Terra's MODIS maps end on 2026-12-02. A recipe that still has Terra's days is
    moved to Aqua's (its file names, its WMS layer and its credits). A day is whole when its map has data over 90% of the globe, as a finished day's
    has (about 96%; the day still coming in has less). The five are the newest run of five whole
    days in a row, within 20 days. If they are the days the recipe has already, it stops there.
 2. The sources. What clouds.jpg is made from besides the days, the 2002 clouds and GIBS's
    colour map, is taken from --sources DIR where it has it, else from the recipe's URLs, each
    checked against the recipe's sha256. The rest of the recipe's files are left alone.
 3. The textures. `tools/make_textures.py --only clouds` on WORK/src remakes clouds.jpg (it checks
    the colour map is still the one today's clouds' shader decodes; no ETOPO needed).
    tools/render-frames.sh then remakes the terminal frames from the scene with ARIGL (default:
    arigl on PATH; it needs a display or EGL).
 4. components/earth/NOTICE.md: the five days, their sums, and the package's new version.
 5. The recipe, in a worktree of CVCPKG at WORK/cvcpkg on a new branch: its version becomes the
    run's day (YYYY.MM.DD; a second refresh that day bumps cvc_revision instead), with the five
    days and their sums in build.sh. It starts from origin/main when the recipe is there, else
    from origin/recipes/nasa-earth-imagery (cy-pca/cvcpkg#685, until it merges). The change is
    also written to WORK/nasa-earth-imagery.diff.
 6. With --pr, each change is committed on a branch, pushed and opened as a pull request with gh
    (GH_TOKEN): here clouds/refresh-<newest day> against BASE (default main), and in cy-pca/cvcpkg
    recipes/nasa-earth-imagery-<version>. Nothing is merged and no package is published: that is
    the owner's call. Without --pr the changes are left in this checkout and in WORK/cvcpkg.

--summary FILE writes what it did as Markdown (the workflow's step summary). It exits 3 when GIBS
does not answer at all, 0 when it is done or up to date. Needs Pillow and NumPy; the downloads are
Python's own.
"""
import argparse
import datetime as dt
import hashlib
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RECIPE = "recipes/nasa-earth-imagery"
SATELLITE = "Aqua"
LAYER = f"MODIS_{SATELLITE}_Cloud_Fraction_Day"
DAYS = 5
WHOLE = 0.90  # a whole day's share of the globe with data
LOOK_BACK = 20
AGENT = "ariadne-components refresh-clouds (+https://github.com/cy-pca/ariadne-components)"
DAY_RE = re.compile(r"MODIS_(Terra|Aqua)_Cloud_Fraction_Day_(\d{4}-\d\d-\d\d)\.png")


def say(*args):
    print("refresh-clouds:", *args, flush=True)


class Failed(Exception):
    """The refresh cannot go on; the message says why."""


class Unreachable(Failed):
    """GIBS did not answer at all."""


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def write(path, text):
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def run(cmd, cwd=None, capture=False):
    say("$", " ".join(cmd))
    r = subprocess.run(cmd, cwd=cwd, check=True, text=True,
                       stdout=subprocess.PIPE if capture else None)
    return r.stdout.strip() if capture else None


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


REACHED = []  # whether any request was answered (download), to tell GIBS down from no days


def download(url, path, tries=4):
    """URL to PATH (through a .part file), with retries; False on a 4xx or when every try fails."""
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": AGENT})
            with urllib.request.urlopen(req, timeout=120) as r, open(path + ".part", "wb") as f:
                shutil.copyfileobj(r, f)
            os.replace(path + ".part", path)
            REACHED.append(url)
            return True
        except urllib.error.HTTPError as e:
            REACHED.append(url)
            say(f"{url}: HTTP {e.code}")
            if 400 <= e.code < 500:
                return False
        except (urllib.error.URLError, OSError) as e:
            say(f"{url}: {e}")
        time.sleep(3 * (k + 1))
    return False


# --- the recipe ---------------------------------------------------------------------------------

def read_files(build_sh):
    """build.sh's FILES: [(name, sha256, url)], its variables (EO, SVS, GIBS, WMS) expanded."""
    text = read(build_sh)
    env = {}
    for name, value in re.findall(r'^([A-Z]+)="?([^"\n]*)"?$', text, re.M):
        env[name] = re.sub(r"\$\{(\w+)\}", lambda m: env.get(m.group(1), m.group(0)), value)
    block = re.search(r'^FILES="\n(.*?)^"$', text, re.M | re.S)
    if not block:
        raise Failed(f"no FILES block in {build_sh}")
    files = []
    for line in block.group(1).splitlines():
        if line.strip():
            name, sum_, url = line.split()
            files.append((name, sum_, re.sub(r"\$\{(\w+)\}", lambda m: env[m.group(1)], url)))
    return files, env["WMS"]


def recipe_days(files):
    return sorted(m.group(2) for name, _, _ in files if (m := DAY_RE.fullmatch(name)))


def recipe_satellite(files):
    """Terra or Aqua: whose days the recipe has."""
    for name, _, _ in files:
        if m := DAY_RE.fullmatch(name):
            return m.group(1)
    raise Failed("the recipe has no MODIS cloud fraction days")


def to_satellite(text, old):
    """TEXT with the satellite OLD's days named as SATELLITE's: file names, the WMS layer, credits."""
    if old == SATELLITE:
        return text
    for a, b in ((f"MODIS_{old}_", f"MODIS_{SATELLITE}_"), (f"MODIS on {old}", f"MODIS on {SATELLITE}"),
                 (f"MODIS ({old})", f"MODIS ({SATELLITE})")):
        text = text.replace(a, b)
    return text


# --- the days -----------------------------------------------------------------------------------

def coverage(path):
    """The share of the map with data (not transparent), or 0 for what is not a 2048 x 1024 map."""
    try:
        im = Image.open(path)
        if im.size != (2048, 1024):
            return 0.0
        return float((np.asarray(im.convert("RGBA"))[..., 3] > 0).mean())
    except (OSError, ValueError):
        return 0.0


def newest_days(wms, today, gibs_dir):
    """The newest run of DAYS whole days in a row before TODAY: [(date, path)], oldest first."""
    os.makedirs(gibs_dir, exist_ok=True)
    run_ = []
    for back in range(1, LOOK_BACK + 1):
        day = (today - dt.timedelta(days=back)).isoformat()
        path = os.path.join(gibs_dir, f"{LAYER}_{day}.png")
        if not os.path.exists(path) and not download(f"{wms}&TIME={day}", path):
            say(f"{day}: no map")
            share = 0.0
        else:
            share = coverage(path)
        say(f"{day}: data over {share:.1%} of the globe")
        if share >= WHOLE:
            run_.append((day, path))
            if len(run_) == DAYS:
                return list(reversed(run_))
        else:
            run_ = []  # a gap: the run starts again before it
    if not REACHED:
        raise Unreachable("NASA GIBS did not answer")
    raise Failed(f"no {DAYS} whole days in a row in the last {LOOK_BACK}")


CLOUD_SOURCES = ("cloud_combined_2048.jpg", "MODIS_Cloud_Fraction.xml")  # clouds.jpg's, but the days


def gather_sources(files, sources, src_dir):
    """The recipe's files clouds.jpg is made from, but the days, into SRC_DIR, each checked by its
    sha256."""
    os.makedirs(src_dir, exist_ok=True)
    for name, want, url in files:
        if name not in CLOUD_SOURCES:
            continue
        dst = os.path.join(src_dir, name)
        have = os.path.join(sources, name) if sources else None
        if have and os.path.isfile(have) and sha256(have) == want:
            shutil.copyfile(have, dst)
        elif not (os.path.isfile(dst) and sha256(dst) == want):
            if not download(url, dst):
                raise Failed(f"could not fetch {name} from {url}")
        got = sha256(dst)
        if got != want:
            raise Failed(f"{name} is not the recipe's (sha256 {got}, the recipe has {want}); if GIBS "
                         "changed its colour map, check it against today's clouds' shader first")


# --- the edits ----------------------------------------------------------------------------------

def replace_days(text, old_days, new_days, old_sums, new_sums):
    """The old days in TEXT as the new: their names, sums and TIME=s, and the range 'A to B'. All at
    once, through placeholders, so a day in both lists is not replaced twice."""
    pairs = [(f"{old_days[0]} to {old_days[-1]}", f"{new_days[0]} to {new_days[-1]}")]
    for old, new in zip(old_days, new_days):
        pairs += [(f"_{old}.png", f"_{new}.png"), (f"TIME={old}", f"TIME={new}"),
                  (old_sums[old], new_sums[new])]
    for k, (old, _) in enumerate(pairs):
        text = text.replace(old, f"\0{k}\0")
    for k, (_, new) in enumerate(pairs):
        text = text.replace(f"\0{k}\0", new)
    return text


def bump_version(recipe_yaml, version):
    text = read(recipe_yaml)
    m = re.search(r'^(  upstream_version: )"([^"]+)"$', text, re.M)
    r = re.search(r"^(  cvc_revision: )(\d+)$", text, re.M)
    if not m or not r:
        raise Failed(f"no upstream_version or cvc_revision in {recipe_yaml}")
    revision = int(r.group(2)) + 1 if m.group(2) == version else 1
    text = text[:m.start()] + f'{m.group(1)}"{version}"' + text[m.end():]
    text = re.sub(r"^(  cvc_revision: )\d+$", rf"\g<1>{revision}", text, count=1, flags=re.M)
    write(recipe_yaml, text)
    return f"{version}+cvc.{revision}" if revision > 1 else version


def git_out(repo, *args):
    return subprocess.run(["git", "-C", repo, *args], check=True, text=True,
                          stdout=subprocess.PIPE).stdout.strip()


def cvcpkg_worktree(cvcpkg, work, branch):
    """A worktree of CVCPKG at WORK/cvcpkg on BRANCH, from main if the recipe is there, else from
    the recipe's own branch. Returns (path, base)."""
    run(["git", "-C", cvcpkg, "fetch", "--quiet", "origin"])
    base = "main"
    if subprocess.run(["git", "-C", cvcpkg, "cat-file", "-e", f"origin/main:{RECIPE}/recipe.yaml"],
                      stderr=subprocess.DEVNULL).returncode != 0:
        base = "recipes/nasa-earth-imagery"
    path = os.path.join(work, "cvcpkg")
    if os.path.exists(path):
        run(["git", "-C", cvcpkg, "worktree", "remove", "--force", path])
    run(["git", "-C", cvcpkg, "worktree", "add", "--quiet", "-B", branch, path, f"origin/{base}"])
    return path, base


def open_pr(repo, path, branch, base, title, body):
    run(["git", "-C", path, "push", "--quiet", "--force", "origin", f"HEAD:refs/heads/{branch}"])
    return run(["gh", "pr", "create", "--repo", repo, "--base", base, "--head", branch,
                "--title", title, "--body", body], capture=True)


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--cvcpkg", required=True, help="a checkout of cy-pca/cvcpkg")
    p.add_argument("--arigl", default="arigl", help="the arigl that renders the terminal frames")
    p.add_argument("--sources", help="a directory holding the recipe's other files (nasa-earth-imagery's share/)")
    p.add_argument("--work", default=os.path.join(ROOT, "build", "refresh-clouds"), help="scratch (build/refresh-clouds)")
    p.add_argument("--today", help="the day it runs, YYYY-MM-DD (default: today, UTC)")
    p.add_argument("--base", default="main", help="the branch this repository's pull request is against")
    p.add_argument("--pr", action="store_true", help="commit, push and open the two pull requests")
    p.add_argument("--summary", help="write what it did here, as Markdown")
    a = p.parse_args()
    today = dt.date.fromisoformat(a.today) if a.today else dt.datetime.now(dt.timezone.utc).date()
    lines = [f"## Packaged clouds refresh, {today.isoformat()}", ""]
    code = 0
    try:
        refresh(a, today, lines)
    except Unreachable as e:
        lines.append(f"Not refreshed: {e}.")
        code = 3
    except Failed as e:
        lines.append(f"Failed: {e}.")
        code = 1
    if a.summary:
        write(a.summary, "\n".join(lines) + "\n")
    if code:
        say(lines[-1])
    sys.exit(code)


def refresh(a, today, lines):
    version = today.strftime("%Y.%m.%d")
    work = os.path.abspath(a.work)
    cvcpkg = os.path.abspath(a.cvcpkg)
    os.makedirs(work, exist_ok=True)

    # 1. the days, against the recipe as cvcpkg has it now
    probe, base = cvcpkg_worktree(cvcpkg, work, f"recipes/nasa-earth-imagery-{version}")
    files, wms = read_files(os.path.join(probe, RECIPE, "build.sh"))
    old_days = recipe_days(files)
    old_sat = recipe_satellite(files)
    days = newest_days(to_satellite(wms, old_sat), today, os.path.join(work, "gibs"))
    new_days = [d for d, _ in days]
    say("the newest whole days:", ", ".join(new_days), f"(packaged: {', '.join(old_days)})")
    if new_days == old_days and old_sat == SATELLITE:
        run(["git", "-C", cvcpkg, "worktree", "remove", "--force", probe])
        lines.append(f"Up to date: the packaged days are the newest whole days, {new_days[0]} to {new_days[-1]}.")
        return

    # 2. the sources
    src = os.path.join(work, "src")
    shutil.rmtree(src, ignore_errors=True)
    gather_sources(files, a.sources, src)
    old_sums = {DAY_RE.fullmatch(n).group(2): s for n, s, _ in files if DAY_RE.fullmatch(n)}
    new_sums = {}
    for day, path in days:
        shutil.copyfile(path, os.path.join(src, os.path.basename(path)))
        new_sums[day] = sha256(path)

    # 3. the textures and the frames
    tex = os.path.join(work, "textures")
    run([sys.executable, os.path.join(ROOT, "tools", "make_textures.py"), src, tex, "--only", "clouds"])
    shutil.copyfile(os.path.join(tex, "clouds.jpg"), os.path.join(ROOT, "components", "earth", "textures", "clouds.jpg"))
    run(["bash", os.path.join(ROOT, "tools", "render-frames.sh"), a.arigl])

    # 4. the recipe, then NOTICE.md with its version
    recipe = os.path.join(probe, RECIPE)
    for name in ("build.sh", "recipe.yaml"):
        path = os.path.join(recipe, name)
        write(path, replace_days(to_satellite(read(path), old_sat), old_days, new_days, old_sums, new_sums))
    full = bump_version(os.path.join(recipe, "recipe.yaml"), version)
    for name in ("build.sh", "recipe.yaml"):
        stale = [d for d in sorted(set(old_days) - set(new_days)) if d in read(os.path.join(recipe, name))]
        if f"MODIS_{old_sat}_" in read(os.path.join(recipe, name)) and old_sat != SATELLITE:
            stale.append(f"MODIS_{old_sat}_")
        if stale:
            raise Failed(f"{name} still names {', '.join(stale)}: update it by hand")
    write(os.path.join(work, "nasa-earth-imagery.diff"), git_out(probe, "diff") + "\n")
    notice = os.path.join(ROOT, "components", "earth", "NOTICE.md")
    text = replace_days(to_satellite(read(notice), old_sat), old_days, new_days, old_sums, new_sums)
    write(notice, re.sub(r"\(version [^;]+;", f"(version {full};", text))
    lines += [f"The packaged clouds' days: MODIS on {SATELLITE}, {new_days[0]} to {new_days[-1]} "
              f"(were {old_sat}'s, {old_days[0]} to {old_days[-1]}).",
              "", "| Day | sha256 |", "|---|---|"]
    lines += [f"| {d} | `{new_sums[d]}` |" for d in new_days]
    lines += ["", f"nasa-earth-imagery {full}, from cvcpkg's `{base}`."]

    if not a.pr:
        lines += ["", f"No pull request opened: the changes are in this checkout and in `{probe}`."]
        say("done; no pull request (--pr opens them)")
        return

    # 5. the pull requests: cvcpkg's first, so this one can name it
    span = f"{new_days[0]} to {new_days[-1]}"
    run(["git", "-C", probe, "commit", "--quiet", "-am",
         f"recipes: nasa-earth-imagery {full}, the cloud days {span}\n\n"
         f"The newest five whole days of MODIS ({SATELLITE}) cloud fraction on NASA GIBS, with their\n"
         "sha256s, by cy-pca/ariadne-components' tools/refresh-clouds.py."])
    cvcpkg_pr = open_pr(
        "cy-pca/cvcpkg", probe, f"recipes/nasa-earth-imagery-{version}", base,
        f"nasa-earth-imagery {full}: MODIS cloud fraction {span}",
        f"The newest five whole days of MODIS ({SATELLITE}) cloud fraction on NASA GIBS, {span} (were "
        f"{old_sat}'s, {old_days[0]} to {old_days[-1]}; Terra's maps end on 2026-12-02), with their sha256s, by cy-pca/ariadne-components' "
        "`tools/refresh-clouds.py`. The other files are unchanged.\n\n"
        "Not published: publishing the package is a separate step.")
    lines += ["", f"cy-pca/cvcpkg: {cvcpkg_pr}"]
    branch = f"clouds/refresh-{new_days[-1]}"
    run(["git", "-C", ROOT, "switch", "--quiet", "-C", branch])
    run(["git", "-C", ROOT, "add", "components/earth/textures/clouds.jpg", "components/earth/frames",
         "components/earth/NOTICE.md"])
    run(["git", "-C", ROOT, "commit", "--quiet", "-m",
         f"earth: the packaged clouds, {span}\n\n"
         "clouds.jpg and the terminal frames remade from the newest five whole days of MODIS\n"
         f"cloud fraction on NASA GIBS (tools/refresh-clouds.py), as nasa-earth-imagery {full}\n"
         f"has them ({cvcpkg_pr})."])
    here_pr = open_pr(
        "cy-pca/ariadne-components", ROOT, branch, a.base, f"earth: the packaged clouds, {span}",
        f"The packaged clouds' five days, {span} (were {old_days[0]} to {old_days[-1]}): `clouds.jpg`, "
        f"the terminal frames and `NOTICE.md`, by `tools/refresh-clouds.py`. Their sources are "
        f"nasa-earth-imagery {full}: {cvcpkg_pr}.\n\nNothing is published.")
    lines.append(f"cy-pca/ariadne-components: {here_pr}")


if __name__ == "__main__":
    main()
