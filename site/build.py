#!/usr/bin/env python3
"""site/build.py: the repository's GitHub Pages site, every component shown off with a live demo.

    python3 site/build.py ARIGL_WEB_SHARE SHELL_ARI OUT

ARIGL_WEB_SHARE is the arigl-web package's page (`cvcpkg install arigl-web --platform wasm
--prefix P`: P/share/arigl-web); SHELL_ARI is libcvc's Ariadne shell, components/shell.ari, of the
same release (the Pages workflow takes it from that release's tag). OUT gets:

    index.html, style.css   the gallery: each component of site/components.json with its pictures,
                            how to use it, its options, and links to its live demos
    img/                    the pictures the gallery shows, from docs/img, and CyberPC Angel's
                            logo and mark, from site/img (not MIT: site/img/NOTICE.md)
    web/                    arigl-web's page and modules (arigl and ari), once
    files/                  the documents: apps/, components/ and shell.ari
    shell/                  the Ariadne shell on apps/catalog.json, every component one of its
                            applications (shell/ari.html the same in a terminal page)
    <slug>/                 a component's own app (<slug>/ari.html in a terminal page)

Each page directory is arigl-web's index.html and ari.html pointed at ../web/ (their script tags
name the module, data-module) and an ariadne.config.json of its own, so the 55 MB module is
served once. A demo link may add the document's arguments (`?arg=--framing&arg=sunrise`, as
arigl-web's page takes them). A component with `"zone_args": true` (the earth) gets the browser's
time zone as arguments too (`--utc-offset`, `--zone`), ahead of a link's own. The build checks that every file a page names is there. Python's
standard library only.
"""
import html
import json
import os
import posixpath
import shutil
import sys
import urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


# CyberPC Angel's type (as cyberpcangel.com/cvcgl): VT323 and Gentium Book Basic, both OFL
FONTS = ("https://fonts.googleapis.com/css2?family=Gentium+Book+Basic:ital,wght@0,400;0,700;1,400"
         "&family=VT323&display=swap")


def esc(text):
    return html.escape(str(text), quote=True)


def demo_href(comp, demo):
    page_dir = "shell" if demo.get("shell") else comp["slug"]
    page = demo.get("page", "")
    query = "&".join("arg=" + urllib.parse.quote(a, safe="") for a in demo.get("args", []))
    return f"{page_dir}/{page}" + (f"?{query}" if query else "")


def pointed_pages(web):
    """arigl-web's index.html and ari.html, their stylesheets, scripts and module in ../web/."""
    with open(os.path.join(web, "index.html"), encoding="utf-8") as f:
        index = f.read()
    with open(os.path.join(web, "ari.html"), encoding="utf-8") as f:
        ari = f.read()
    index = index.replace('href="arigl-web.css"', 'href="../web/arigl-web.css"')
    index = index.replace('<script src="arigl-web.js"></script>',
                          '<script src="../web/arigl-web.js" data-module="../web/arigl"></script>')
    ari = ari.replace('href="xterm/', 'href="../web/xterm/').replace('src="xterm/', 'src="../web/xterm/')
    ari = ari.replace('href="ari-web.css"', 'href="../web/ari-web.css"')
    ari = ari.replace('src="ari-web.js"', 'src="../web/ari-web.js"')
    ari = ari.replace('data-module="ari"', 'data-module="../web/ari"')
    for page, needles in ((index, ('../web/arigl-web.js', 'data-module="../web/arigl"')),
                          (ari, ('../web/ari-web.js', 'data-module="../web/ari"'))):
        for n in needles:
            if n not in page:
                sys.exit(f"build: arigl-web's page changed; can't point it at ../web/ ({n})")
    return index, ari


# The browser's time zone, for a document's clock (the earth's --utc-offset and --zone): added to
# an inline config's args, which come before a link's own (?arg=), so those win.
ZONE_ARGS = """(function (c) {
  var m = -new Date().getTimezoneOffset(), a = Math.abs(m), name = "";
  var off = (m < 0 ? "-" : "+") + ("0" + Math.floor(a / 60)).slice(-2) + ("0" + (a % 60)).slice(-2);
  try { name = Intl.DateTimeFormat().resolvedOptions().timeZone || ""; } catch (e) {}
  c.args = (c.args || []).concat(["--utc-offset", off], name ? ["--zone", name] : []);
})(window.ARIADNE_CONFIG);
"""


def inline_config(config, zone):
    """A config as a script ahead of the page's own (arigl-web.js and ari-web.js take
    window.ARIADNE_CONFIG over the file), with the browser's time zone where ZONE."""
    return ("<script>window.ARIADNE_CONFIG = " + json.dumps(config).replace("</", "<\\/") + ";\n"
            + (ZONE_ARGS if zone else "") + "</script>\n")


def write_page(out, name, index, ari, config, zone=False):
    d = os.path.join(out, name)
    os.makedirs(d, exist_ok=True)
    # The terminal page draws pictures in real pixels (iTerm2 inline images, which xterm.js's image
    # addon shows), as ari only does when its flags ask; arigl refuses --graphics without
    # --terminal, so the terminal page gets its own copy of the config, inline, ahead of its script.
    # A page whose document takes the browser's time zone (ZONE) has its config inline too.
    term = dict(config, flags=list(config.get("flags", [])) + ["--graphics", "iterm"])
    tag = '<script src="../web/ari-web.js"'
    ari = ari.replace(tag, inline_config(term, zone) + tag, 1)
    if zone:
        tag = '<script src="../web/arigl-web.js"'
        index = index.replace(tag, inline_config(config, zone) + tag, 1)
    for fname, text in (("index.html", index), ("ari.html", ari)):
        with open(os.path.join(d, fname), "w", encoding="utf-8") as f:
            f.write(text)
    with open(os.path.join(d, "ariadne.config.json"), "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2)
        f.write("\n")


def render_component(comp, repo):
    out = []
    slug = comp["slug"]
    out.append(f'<section class="component" id="{esc(slug)}" aria-labelledby="{esc(slug)}-title">')
    out.append('<div class="component-head">')
    out.append(f'<h2 id="{esc(slug)}-title">{esc(comp["title"])}</h2>')
    out.append(f'<p class="tagline">{esc(comp["tagline"])}</p>')
    out.append('</div>')
    hero = comp["hero"]
    primary = next((d for d in comp["demos"] if d.get("primary")), comp["demos"][0])
    out.append(f'<a class="hero panel" href="{esc(demo_href(comp, primary))}">'
               f'<img src="{esc(hero["src"])}" alt="{esc(hero["alt"])}" width="960" height="540">'
               f'<span class="btn">{esc(primary["label"])} &rarr;</span></a>')
    out.append(f'<p class="summary">{esc(comp["summary"])}</p>')
    out.append('<nav class="demos" aria-label="Live demos">')
    for demo in comp["demos"]:
        cls = "btn" if demo.get("primary") else "pill"
        out.append(f'<a class="{cls}" href="{esc(demo_href(comp, demo))}">{esc(demo["label"])}</a>')
    out.append('</nav>')
    out.append('<ul class="gallery">')
    for pic in comp["gallery"]:
        out.append(f'<li class="panel"><a href="{esc(pic["src"])}"><img src="{esc(pic["src"])}" '
                   f'alt="{esc(pic["caption"])}" loading="lazy" width="960" height="540"></a>'
                   f'<span>{esc(pic["caption"])}</span></li>')
    out.append('</ul>')
    out.append('<div class="details">')
    out.append('<div class="detail panel"><h3>Use it</h3>')
    out.append(f'<p>Installed (<code>cvcpkg install ariadne-components</code>), it is '
               f'<code>{esc(comp["cvc"])}</code>. As another document\'s background:</p>')
    out.append(f'<pre><code>{esc(comp["usage"])}</code></pre>')
    out.append(f'<p>On its own: <code>arigl {esc(comp["app"])}</code>, or '
               f'<code>arigl --shell apps/catalog.json</code> for libcvc\'s Ariadne shell.</p>')
    out.append('</div>')
    out.append('<div class="detail panel"><h3>Options</h3><dl class="options">')
    for name, what in comp["options"]:
        out.append(f'<dt><code>{esc(name)}</code></dt><dd>{esc(what)}</dd>')
    out.append('</dl></div>')
    out.append('<div class="detail panel"><h3>Runs in</h3><dl class="options">')
    for host, what in comp["hosts"]:
        out.append(f'<dt>{esc(host)}</dt><dd>{esc(what)}</dd>')
    out.append('</dl></div>')
    out.append('</div>')
    out.append(f'<p class="links"><a href="{esc(repo)}/blob/main/{esc(comp["document"])}">'
               f'the document</a><span class="sep">/</span><a href="{esc(repo)}/blob/main/docs/{esc(slug)}.md">documentation</a>'
               f'<span class="sep">/</span><a href="{esc(repo)}/blob/main/{esc(comp["credits"])}">'
               f'assets and credits</a></p>')
    out.append('</section>')
    return "\n".join(out)


def render(site):
    repo = site["repo"]
    comps = site["components"]
    shell = site["shell"]
    toc = "".join(f'<li><a href="#{esc(c["slug"])}">{esc(c["slug"])}</a></li>' for c in comps)
    body = "\n".join(render_component(c, repo) for c in comps)
    org = repo.rsplit("/", 2)[-2]
    name = site["title"]
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(name)}: Ariadne components, live</title>
<meta name="description" content="{esc(site["tagline"])}, running in your browser in libcvc's Ariadne shell.">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="{esc(FONTS)}">
<link rel="stylesheet" href="style.css">
<link rel="icon" type="image/png" href="img/cyberpcangel-mark.png">
</head>
<body>
<nav class="topbar" aria-label="Where this is"><a href="https://cyberpcangel.com/">cyberpcangel.com</a><span class="sep">/</span><span>graphics</span><span class="sep">/</span><span class="here">{esc(name)}</span></nav>
<header class="mast wrap">
<a class="logo" href="https://cyberpcangel.com/" title="CyberPC Angel, LLC"><img src="img/cyberpcangel-logo.png" alt="CyberPC Angel, LLC" width="371" height="88"></a>
<h1 class="h1">Ariadne <span class="dot">&middot;</span> components</h1>
<p class="tag">{esc(site["tagline"])}, running in your browser in
<a href="https://github.com/transfix/libcvc">libcvc</a>'s Ariadne shell, from CyberPC&nbsp;Angel.</p>
</header>
<main class="wrap">
<p class="prompt" aria-hidden="true"><span class="u">guest</span><span class="p">@</span><span class="u">cyberpcangel</span>:~/{esc(name)}$ <span class="c">ls components/</span><span class="cur"></span></p>
<p class="lede">Each one is an <code>.ari</code> document, a piece of an app or a whole one, and
they run in libcvc's stock hosts: <strong>arigl</strong>
in a window, <strong>arigl-web</strong> in a browser, <strong>ari</strong> in a terminal, and the
<strong>Ariadne shell</strong>, which runs them as its applications. No compiled code, no custom
host.</p>
<p class="cta"><a class="btn" href="shell/">{esc(shell["label"])} &rarr;</a>
<a class="pill" href="shell/ari.html">the shell in a terminal page</a></p>
<p class="note">{esc(shell["about"])} The live pages run arigl-web, libcvc's Ariadne host compiled
to WebAssembly: they need WebAssembly JSPI (Chrome 137, Firefox 153 or Safari 27 and later) and
download about 60 MB the first time.</p>
<ul class="toc" aria-label="Components">{toc}<li><a href="{esc(repo)}">github</a></li></ul>
{body}
</main>
<footer class="wrap site-foot">
<img src="img/cyberpcangel-mark.png" alt="" width="40" height="40">
<div class="col">
<p>From <a href="https://cyberpcangel.com/">CyberPC&nbsp;Angel,&nbsp;LLC</a> (<a href="https://github.com/{esc(org)}">{esc(org)}</a>):
<a href="{esc(repo)}">{esc(repo.removeprefix("https://"))}</a>, MIT licensed. Built on
<a href="https://github.com/transfix/libcvc">libcvc</a>, packages by <a href="https://cvcpkg.org">cvcpkg</a>.
More in the browser: <a href="https://cyberpcangel.com/cvcgl/">cvcGL &middot; WebAssembly examples</a>.</p>
<p>The earth's imagery is NASA's (Blue Marble, Black Marble, MODIS via GIBS, the CGI Moon Kit) and
NOAA's (ETOPO 2022); NASA and NOAA do not endorse this project. The CyberPC Angel logo and mark are CyberPC Angel,
LLC's, not under the MIT licence.</p>
</div>
</footer>
</body>
</html>
"""


def main():
    if len(sys.argv) != 4:
        sys.exit("usage: site/build.py ARIGL_WEB_SHARE SHELL_ARI OUT")
    share, shell_ari, out = (os.path.abspath(a) for a in sys.argv[1:4])
    if not (os.path.isfile(os.path.join(share, "index.html")) and os.path.isfile(os.path.join(share, "arigl.wasm"))):
        sys.exit(f"build: {share} is not arigl-web's page")
    with open(os.path.join(HERE, "components.json"), encoding="utf-8") as f:
        site = json.load(f)
    if os.path.exists(out):
        shutil.rmtree(out)
    os.makedirs(out)

    # arigl-web, once; the documents, once
    shutil.copytree(share, os.path.join(out, "web"))
    for junk in ("index.html", "ari.html", "ari_tvision.html", "ariadne.config.json"):
        p = os.path.join(out, "web", junk)
        if os.path.exists(p):
            os.remove(p)
    files = os.path.join(out, "files")
    for d in ("apps", "components"):
        shutil.copytree(os.path.join(ROOT, d), os.path.join(files, d))
    shutil.copy2(shell_ari, os.path.join(files, "shell.ari"))
    index, ari = pointed_pages(share)

    # a page per component (its own app), and the shell over all of them
    shell_preload, flags, kept = [site["shell"]["catalog"]], [], []
    for comp in site["components"]:
        with open(os.path.join(ROOT, comp["web_config"]), encoding="utf-8") as f:
            cfg = json.load(f)
        app_dir = posixpath.dirname(cfg["src"])
        cfg["title"] = comp["title"]
        cfg["src"] = "../files/" + cfg["src"]
        cfg["src_param"] = False
        write_page(out, comp["slug"], index, ari, cfg, zone=comp.get("zone_args", False))
        for p in cfg.get("preload", []):
            q = posixpath.normpath(posixpath.join(app_dir, p))
            if q not in shell_preload:
                shell_preload.append(q)
        # each option with its values (--net-allow ORIGIN, --component-path DIR) is one unit,
        # kept once across the apps, so a repeated option never leaves its value behind alone
        units = []
        for flag in cfg.get("flags", []):
            if flag.startswith("--") or not units:
                units.append([flag])
            elif units[-1][0] == "--component-path":
                # a search directory relative to the app's directory, again relative to the
                # shell's (files/)
                units[-1].append(posixpath.normpath(posixpath.join(app_dir, flag)))
            else:
                units[-1].append(flag)
        for unit in units:
            if unit not in kept:
                kept.append(unit)
                flags.extend(unit)
    # the shell's Settings window, which opens on a first run, starts closed here, and its main
    # window is a gradient, not arigl's stage of grid and axes: a visitor comes for the components
    write_page(out, "shell", index, ari, {
        "title": site["title"],
        "src": "../files/shell.ari",
        "src_param": False,
        "flags": flags + ["--set", "tree.settings.open=0",
                          "--set", "shell.settings.main_window.show=gradient"],
        "args": ["--catalog", site["shell"]["catalog"]],
        "preload": shell_preload,
    })

    # The cvc:// copies the pages' preloads name (files/cvc/components/ariadne-components/...,
    # which a config's --component-path searches): a mounted component's terminal frames,
    # copied from components/.
    cvc = "cvc/components/ariadne-components/"
    for rel in shell_preload:
        if rel.startswith(cvc):
            dst = os.path.join(files, rel)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy2(os.path.join(ROOT, "components", rel[len(cvc):]), dst)

    # the gallery
    os.makedirs(os.path.join(out, "img"))
    wanted = set()
    for comp in site["components"]:
        wanted.add(comp["hero"]["src"])
        wanted.update(p["src"] for p in comp["gallery"])
    for rel in sorted(wanted):
        src = os.path.join(ROOT, "docs", rel)
        if not os.path.isfile(src):
            sys.exit(f"build: {rel} is not in docs/")
        shutil.copy2(src, os.path.join(out, rel))
    for name in os.listdir(os.path.join(HERE, "img")):  # CyberPC Angel's logo and mark
        if name.endswith(".png"):
            shutil.copy2(os.path.join(HERE, "img", name), os.path.join(out, "img", name))
    shutil.copy2(os.path.join(HERE, "style.css"), os.path.join(out, "style.css"))
    with open(os.path.join(out, "index.html"), "w", encoding="utf-8") as f:
        f.write(render(site))
    open(os.path.join(out, ".nojekyll"), "w").close()  # serve the files as they are

    # every file a page names is there
    missing = []
    for name in ["shell"] + [c["slug"] for c in site["components"]]:
        with open(os.path.join(out, name, "ariadne.config.json"), encoding="utf-8") as f:
            cfg = json.load(f)
        doc = posixpath.normpath(posixpath.join(name, cfg["src"]))
        for rel in [doc] + [posixpath.normpath(posixpath.join(posixpath.dirname(doc), p))
                            for p in cfg.get("preload", [])]:
            if not os.path.isfile(os.path.join(out, rel)):
                missing.append(rel)
    for rel in ("web/arigl.js", "web/arigl.wasm", "web/arigl-web.js", "web/ari.js", "web/ari.wasm",
                "web/ari-web.js", "web/xterm/xterm.js"):
        if not os.path.isfile(os.path.join(out, rel)):
            missing.append(rel)
    if missing:
        sys.exit("build: missing " + ", ".join(missing))
    size = sum(os.path.getsize(os.path.join(d, n)) for d, _, ns in os.walk(out) for n in ns)
    print(f"build: {out}: {len(site['components'])} component(s) and the shell, {size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
