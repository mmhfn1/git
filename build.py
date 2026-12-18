"""Builds giridharkannan.com/git: a list of public repos, plus each repo's page under /git/<repo>/."""
import json
import os
import shutil
import subprocess
import tempfile
import urllib.request
from datetime import datetime, timezone
from html import escape
from pathlib import Path

USER = "mmhfn1"
SKIP = {"git", f"{USER}.github.io"}  # this repo and the portfolio itself
# repo: (folder holding the page, folder to build in or None)
SPECIAL = {
    "ipl-analytics": ("dashboard", None),
    "constellation": ("frontend/dist", "frontend"),
}
TMP = tempfile.TemporaryDirectory()  # removed when the build ends
SITE, SRC = Path("_site"), Path(TMP.name)


def repos():
    # shortcut: first 100 repos only, add paging when there are more
    req = urllib.request.Request(f"https://api.github.com/users/{USER}/repos?per_page=100&sort=pushed")
    if token := os.environ.get("GITHUB_TOKEN"):
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=30) as r:
        found = json.load(r)
    # size 0 is an empty repo: nothing to show
    return [r for r in found if r["name"] not in SKIP and not r["private"] and r["size"]]


def run(*cmd, cwd=None, **env):
    subprocess.run([shutil.which(cmd[0]), *cmd[1:]], cwd=cwd, check=True, env={**os.environ, **env})


def page_folder(name):
    """Clone a repo and return the folder its page is in, or None if it can't be found."""
    src = SRC / name
    run("git", "clone", "-q", "--depth", "1", f"https://github.com/{USER}/{name}.git", str(src))
    if name in SPECIAL:
        folder, build_in = SPECIAL[name]
        if build_in:
            run("npm", "ci", cwd=src / build_in)
            run("npm", "run", "sync-data", cwd=src / build_in)
            run("npm", "run", "build", cwd=src / build_in, BASE_PATH=f"/git/{name}/")
        return src / folder
    return next((f for f in (src / "docs", src) if (f / "index.html").exists()), None)


def stamp(name, index):
    """Fill the build placeholders that a project's own workflow normally fills."""
    text = index.read_text(encoding="utf-8")
    if "{{BUILD_" in text:
        sha = subprocess.check_output(["git", "-C", str(SRC / name), "rev-parse", "--short=7", "HEAD"], text=True)
        text = text.replace("{{BUILD_SHA}}", sha.strip())
        text = text.replace("{{BUILD_DATE}}", datetime.now(timezone.utc).strftime("%B %d, %Y"))
        index.write_text(text, encoding="utf-8")


def redirect(name, url):
    url = escape(url)
    (SITE / name).mkdir()
    (SITE / name / "index.html").write_text(
        f'<!doctype html><html lang="en-GB"><meta charset="utf-8"><title>{escape(name)}</title>'
        f'<link rel="canonical" href="{url}"><meta http-equiv="refresh" content="0; url={url}">'
        f'<p><a href="{url}">Continue to {escape(name)}</a></p></html>\n', encoding="utf-8")


def row(r):
    """One list entry. The script in index.html updates these by class name, so change both together."""
    name, repo = escape(r["name"]), escape(r["html_url"])
    page = f'<li><a href="/git/{name}/">Open page</a></li>' if r["has_pages"] else ""
    about = f'<p class="about">{escape(r["description"] or "")}</p>'
    meta = " · ".join(filter(None, [escape(r["language"] or ""), f'Updated {r["pushed_at"][:10]}']))
    return (f'<li class="repo" data-repo="{name}"><div><h2><a href="/git/{name}/">{name}</a></h2><p class="meta">{meta}</p></div>'
            f'<div>{about}<ul class="links">{page}<li><a href="{repo}">Repository</a></li></ul></div></li>')


def main():
    shutil.rmtree(SITE, ignore_errors=True)
    SITE.mkdir()
    found = sorted(repos(), key=lambda r: not r["has_pages"])  # pages first, newest first within each
    assert found, "GitHub returned no repos; keeping the version that is already live"
    for r in found:
        name = r["name"]
        if not r["has_pages"]:
            redirect(name, r["html_url"])
        elif folder := page_folder(name):
            shutil.copytree(folder, SITE / name, ignore=shutil.ignore_patterns(".git*", "*.md"))
            stamp(name, SITE / name / "index.html")
        else:
            redirect(name, f"https://giridharkannan.com/{name}/")
    html = Path("index.html").read_text(encoding="utf-8")
    (SITE / "index.html").write_text(html.replace("<!-- repos -->", "\n".join(map(row, found))), encoding="utf-8")
    for r in found:
        assert (SITE / r["name"] / "index.html").stat().st_size, r["name"]
    print("built", len(found), "projects")


if __name__ == "__main__":
    main()
