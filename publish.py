#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""One-shot publisher for Wobbly-Life-Save-Studio.

Usage:
    python publish.py <GITHUB_TOKEN>
or set the environment variable GITHUB_TOKEN and run without arguments.

Requires a GitHub Personal Access Token with the "repo" scope.
Creates the public repo, sets the bilingual description, pushes the source,
then creates a Release and uploads WobblyStudio.exe as a downloadable asset.
"""
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request

REPO = "Wobbly-Life-Save-Studio"
DESCRIPTION = (
    "晃晃人生 · 单机存档管理器 | Wobbly Life Save Studio — "
    "免费开源的单机存档编辑工具：金钱、统计、游戏设置、全服饰/全载具合并，中文图形界面，自动备份。"
    " A free open-source offline save editor for Wobbly Life (Steam) with a Chinese GUI."
)
FILES = ["WobblyStudio.py", "README.md", "README.en.md", "LICENSE", ".gitignore", "requirements.txt"]
EXE = "WobblyStudio.exe"
BASE = os.path.dirname(os.path.abspath(__file__))


def api(token, method, path, payload=None, host="https://api.github.com", raw=None, headers=None):
    url = path if path.startswith("http") else host + path
    data = raw if raw is not None else (json.dumps(payload).encode() if payload is not None else None)
    h = {"Authorization": "Bearer " + token, "Accept": "application/vnd.github+json",
         "User-Agent": "WobblyStudio-Publisher"}
    if data is not None and raw is None:
        h["Content-Type"] = "application/json"
    if headers:
        h.update(headers)
    req = urllib.request.Request(url, data=data, headers=h, method=method)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            body = r.read()
            return r.status, (json.loads(body) if body else {})
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}")


def git(*args):
    cmd = ["git", "-C", BASE, "-c", "user.name=hankeye", "-c", "user.email=hankeye@users.noreply.github.com",
           "-c", "http.schannelCheckRevoke=false", "-c", "http.sslVerify=false"] + list(args)
    r = subprocess.run(cmd, capture_output=True)
    r.stdout = r.stdout.decode("utf-8", errors="replace")
    r.stderr = r.stderr.decode("utf-8", errors="replace")
    return r


def main():
    token = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("GITHUB_TOKEN", "")
    if not token and sys.stdin.isatty():
        import getpass
        print("Create a token with the 'repo' scope at https://github.com/settings/tokens")
        token = getpass.getpass("GitHub token (input hidden): ").strip()
    if not token:
        print("ERROR: pass a GitHub token: python publish.py <GITHUB_TOKEN>")
        return 1
    code, me = api(token, "GET", "/user")
    if code != 200:
        print("ERROR: token invalid:", code, me.get("message"))
        return 1
    owner = me["login"]
    print("Authenticated as", owner)

    code, r = api(token, "POST", "/user/repos",
                  {"name": REPO, "description": DESCRIPTION, "private": False,
                   "has_issues": True, "has_wiki": False, "license_template": "mit"})
    if code == 201:
        print("Created repo:", r["html_url"])
    elif code == 422 and "already exists" in str(r.get("errors", "")):
        print("Repo already exists, reusing it")
        api(token, "PATCH", "/repos/%s/%s" % (owner, REPO), {"description": DESCRIPTION})
    else:
        print("ERROR: create repo:", code, r.get("message"))
        return 1

    missing = [f for f in FILES if not os.path.exists(os.path.join(BASE, f))]
    if missing:
        print("ERROR: missing files:", missing)
        return 1

    if not os.path.isdir(os.path.join(BASE, ".git")):
        git("init", "-b", "main")
    git("add", *FILES)
    res = git("commit", "-m", "Initial release: Wobbly Life Save Studio v2 (bilingual README)")
    print("commit:", (res.stdout or res.stderr).strip().splitlines()[-1] if (res.stdout or res.stderr).strip() else "nothing to commit")
    remote = "https://%s:%s@github.com/%s/%s.git" % (owner, token, owner, REPO)
    git("remote", "remove", "origin")
    git("remote", "add", "origin", remote)
    res = git("push", "-u", "origin", "main", "--force")
    if res.returncode != 0:
        print("ERROR: push failed:", res.stderr[-800:])
        return 1
    print("Pushed source files to main")
    # strip the token from the local remote url
    git("remote", "set-url", "origin", "https://github.com/%s/%s.git" % (owner, REPO))

    if os.path.exists(os.path.join(BASE, EXE)):
        code, rel = api(token, "POST", "/repos/%s/%s/releases" % (owner, REPO),
                        {"tag_name": "v2.0.0", "name": "Wobbly Life Save Studio v2.0.0 / 晃晃人生单机存档管理器",
                         "body": "Bilingual release. `WobblyStudio.exe` is a single-file Chinese GUI app; "
                                 "no installation needed. Quit the game before editing. "
                                 "See README.md (中文) / README.en.md (English)."})
        if code not in (201, 422):
            print("WARN: create release:", code, rel.get("message"))
        else:
            if code == 422:
                code, rel = api(token, "GET", "/repos/%s/%s/releases/tags/v2.0.0" % (owner, REPO))
            upload_url = rel.get("upload_url", "").split("{")[0]
            if upload_url:
                size = os.path.getsize(os.path.join(BASE, EXE))
                print("Uploading %s (%.1f MB)..." % (EXE, size / 1048576))
                with open(os.path.join(BASE, EXE), "rb") as f:
                    code, up = api(token, "POST", upload_url + "?name=" + EXE, raw=f.read(),
                                   host="https://uploads.github.com",
                                   headers={"Content-Type": "application/octet-stream"})
                print("Upload:", "OK" if code in (201, 200) else (str(code) + " " + str(up.get("message"))))
                if code == 422:
                    print("(asset may already exist; delete it on the Releases page and retry)")

    print("\nDONE: https://github.com/%s/%s" % (owner, REPO))
    return 0


if __name__ == "__main__":
    sys.exit(main())
