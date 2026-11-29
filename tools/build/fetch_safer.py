"""Download the EPA Ireland PM2.5 archive (SAFER, isoID 77) for the workflow safer.yml.

Each SAFER file sits behind a "Conditions of Download and Access" form. The person who
starts the workflow accepts those conditions by ticking its accept_conditions box; this
script then submits the same form a browser would, once per file.

Conditions (summary): cite the EPA as the source; tell the original authors of any
published use; the data are provided as is.

python3 tools/build/fetch_safer.py OUTDIR
"""
import concurrent.futures as cf
import html
import json
import os
import re
import sys
import time

import requests

BASE = "https://eparesearch.epa.ie/safer/"
LIST = BASE + "iso19115/displayAllAttachments.jsp?isoID={iso}"
UA = {"User-Agent": "airmaps.earth data fetch (https://airmaps.earth)"}


def listing(iso):
    t = requests.get(LIST.format(iso=iso), headers=UA, timeout=60).text
    out = []
    for r, a, name in re.findall(
            r'href\s*=\s*"\.\./downloadCheck\.jsp\?isoID=%d&(?:amp;)?rID=(\d+)&(?:amp;)?atID=(\d+)"\s*>\s*([^<]+?)\s*</a>' % iso, t):
        out.append({"rID": r, "atID": a, "name": html.unescape(name).strip()})
    return out


def is_html(b):
    head = b[:600].lstrip().lower()
    return head.startswith(b"<!doctype") or head.startswith(b"<html") or b"<head" in head


def fetch(iso, f, outdir):
    path = os.path.join(outdir, re.sub(r"[^A-Za-z0-9._'-]", "_", f["name"]))
    if os.path.exists(path) and os.path.getsize(path) > 200:
        with open(path, "rb") as fh:
            if not is_html(fh.read(600)):
                return f["name"], "kept"
    s = requests.Session()
    s.headers.update(UA)
    for attempt in range(3):
        try:
            s.get(BASE + f"downloadCheck.jsp?isoID={iso}&rID={f['rID']}&atID={f['atID']}", timeout=60)
            r = s.post(BASE + "downloadValidityCheck.jsp",
                       data={"agree": "agree", "isoID": str(iso), "atID": f["atID"], "rID": f["rID"]},
                       timeout=120)
            body = r.content
            if is_html(body):
                # some files come back on a page with a link or a refresh to the file itself
                t = r.text
                m = (re.findall(r'url\s*=\s*([^"\'>\s]+)', t, re.I)
                     + re.findall(r'href\s*=\s*["\']([^"\']*(?:download|attach|getFile|DownloadServlet)[^"\']*)["\']', t, re.I))
                m = [u for u in m if "downloadCheck" not in u and "display" not in u]
                if not m:
                    raise RuntimeError("got a page instead of the file, no link on it")
                u = requests.compat.urljoin(r.url, html.unescape(m[0]))
                r = s.get(u, timeout=120)
                body = r.content
                if is_html(body):
                    raise RuntimeError("followed " + u + " but still got a page")
            with open(path, "wb") as fh:
                fh.write(body)
            return f["name"], f"ok {len(body)} bytes"
        except Exception as e:
            err = str(e)
            time.sleep(5 * (attempt + 1))
    return f["name"], "FAILED " + err


def main():
    outdir = sys.argv[1]
    iso = int(os.environ.get("SAFER_ISO", "77"))
    os.makedirs(outdir, exist_ok=True)
    files = listing(iso)
    print(f"{len(files)} files listed for isoID {iso}")
    if not files:
        sys.exit("no files found on the listing page; the page layout may have changed")
    log = {}
    with cf.ThreadPoolExecutor(4) as ex:
        for fut in cf.as_completed([ex.submit(fetch, iso, f, outdir) for f in files]):
            n, st = fut.result()
            log[n] = st
            print(n, st, flush=True)
    with open(os.path.join(outdir, "_log.json"), "w") as fh:
        json.dump({"isoID": iso, "listed": len(files), "files": log,
                   "source": LIST.format(iso=iso),
                   "citation": "Environmental Protection Agency (Ireland), PM2.5 monitoring data archive, SAFER-Data"}, fh, indent=1)
    bad = [n for n, s in log.items() if s.startswith("FAILED")]
    print(f"{len(files) - len(bad)} downloaded, {len(bad)} failed")
    if len(bad) > len(files) // 2:
        sys.exit(1)


if __name__ == "__main__":
    main()
