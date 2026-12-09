import sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from pagespeed import summary


class Speed(unittest.TestCase):
    def test_only_metrics(self):
        url = "https://coolcode.ca/"
        d = dict(
            requestedUrl=url,
            finalUrl=url,
            fetchTime="2026-01-01T00:00:00Z",
            lighthouseVersion="13.0.0",
            configSettings={"formFactor": "mobile"},
            categories={"performance": {"score": 0.82}},
            audits={
                "largest-contentful-paint": {"numericValue": 1800},
                "cumulative-layout-shift": {"numericValue": 0},
                "unrelated": "private",
            },
        )
        r = summary(dict(lighthouseResult=d), url)
        self.assertEqual(r["score"], 82)
        self.assertNotIn("private", str(r))
        for patch in [
            dict(finalUrl="https://example.org/"),
            dict(runtimeError=True),
            dict(categories={"performance": {"score": 2}}),
        ]:
            with self.assertRaises(ValueError):
                summary(dict(lighthouseResult={**d, **patch}), url)
