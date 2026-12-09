"""One optional mobile lab check per UTC day on an explicitly owned page."""

import datetime as dt, json, math, os, re, urllib.parse, urllib.request, urllib.error
from pathlib import Path
from targets import settings, target_url

ROOT = Path(__file__).resolve().parents[1]


def number(v, limit):
    if type(v) not in (int, float) or not math.isfinite(v) or not 0 <= v <= limit:
        raise ValueError("Invalid metric")
    return v


def summary(payload, url):
    d = payload["lighthouseResult"]
    if (
        d.get("runtimeError")
        or d["requestedUrl"] != url
        or d["finalUrl"] != url
        or d["configSettings"]["formFactor"] != "mobile"
    ):
        raise ValueError("Unexpected test")
    at = dt.datetime.fromisoformat(d["fetchTime"].replace("Z", "+00:00"))
    if not at.tzinfo or not re.fullmatch(
        r"[0-9]+(?:\.[0-9]+){1,3}", d["lighthouseVersion"]
    ):
        raise ValueError("Invalid source metadata")
    return dict(
        at=at.astimezone(dt.timezone.utc).isoformat(),
        url=url,
        version=d["lighthouseVersion"],
        score=round(100 * number(d["categories"]["performance"]["score"], 1)),
        lcp=round(
            number(d["audits"]["largest-contentful-paint"]["numericValue"], 3600000)
        ),
        cls=round(
            number(d["audits"]["cumulative-layout-shift"]["numericValue"], 1000), 4
        ),
    )


def run():
    key = os.getenv("PAGESPEED_API_KEY", "").strip()
    if not key:
        print("Optional PageSpeed collection is off.")
        return
    config = settings(ROOT)
    url = target_url(config["pagespeed_url"], config)
    dest = ROOT / "data/pagespeed.json"
    rows = json.loads(dest.read_text()) if dest.exists() else []
    today = dt.datetime.now(dt.timezone.utc).date().isoformat()
    if any(r["url"] == url and r["at"][:10] == today for r in rows):
        return
    params = urllib.parse.urlencode(
        dict(url=url, strategy="mobile", category="performance")
    )

    # Keep the credential out of the URL, build output, redirect requests and diagnostics.
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *args):
            return None

    req = urllib.request.Request(
        "https://pagespeedonline.googleapis.com/pagespeedonline/v5/runPagespeed?"
        + params,
        headers={"X-Goog-Api-Key": key},
    )
    with urllib.request.build_opener(NoRedirect()).open(req, timeout=150) as r:
        row = summary(json.load(r), url)
    if row["at"][:10] != today:
        raise ValueError("Unexpected measurement date")
    rows.append(row)
    tmp = dest.with_suffix(".tmp")
    tmp.write_text(json.dumps(rows, indent=2) + "\n")
    tmp.replace(dest)
    print("Saved mobile Lighthouse result", row["at"], row["score"])


if __name__ == "__main__":
    try:
        run()
    except urllib.error.HTTPError as e:
        print(f"::warning::PageSpeed HTTP {e.code}. Previous readings retained.")
    except Exception:
        print("::warning::No valid PageSpeed reading. Previous readings retained.")
