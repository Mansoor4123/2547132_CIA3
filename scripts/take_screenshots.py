"""Capture screenshots for the lab report.

Terminal outputs (screenshots/*.txt) are rendered as terminal-style images,
and the app / Prometheus / Grafana UIs are captured from the running cluster.
Usage: .venv/bin/python scripts/take_screenshots.py
"""
import html
import pathlib

from playwright.sync_api import sync_playwright

OUT = pathlib.Path(__file__).resolve().parent.parent / "screenshots"

TERMINAL_CSS = """
body{margin:0;background:#1e1e1e;font-family:Menlo,Monaco,monospace}
.bar{background:#323232;padding:8px 12px;display:flex;gap:8px;align-items:center}
.dot{width:12px;height:12px;border-radius:50%}
.t{color:#aaa;font:12px -apple-system,sans-serif;margin-left:12px}
pre{color:#e6e6e6;font-size:13px;line-height:1.45;padding:14px 18px;margin:0;white-space:pre}
.p{color:#6ee36e}
"""


def render_terminal(page, txt_file: pathlib.Path):
    lines = []
    for line in txt_file.read_text().splitlines():
        esc = html.escape(line)
        lines.append(f'<span class="p">{esc}</span>' if line.startswith("$ ") else esc)
    doc = (f"<html><head><style>{TERMINAL_CSS}</style></head><body><div id=w style='display:inline-block;min-width:900px'>"
           "<div class=bar><span class=dot style='background:#ff5f56'></span><span class=dot style='background:#ffbd2e'>"
           f"</span><span class=dot style='background:#27c93f'></span><span class=t>{txt_file.stem} — zsh</span></div>"
           f"<pre>{chr(10).join(lines)}</pre></div></body></html>")
    page.set_content(doc)
    page.locator("#w").screenshot(path=str(OUT / f"{txt_file.stem}.png"))
    print("saved", txt_file.stem)


def shot(page, url, name, wait=3000, full=False):
    page.goto(url)
    page.wait_for_timeout(wait)
    page.screenshot(path=str(OUT / f"{name}.png"), full_page=full)
    print("saved", name)


with sync_playwright() as p:
    browser = p.chromium.launch(channel="chrome", headless=True)

    term = browser.new_page(viewport={"width": 1400, "height": 400})
    for f in sorted(OUT.glob("*.txt")):
        render_terminal(term, f)

    page = browser.new_page(viewport={"width": 1440, "height": 900})
    shot(page, "http://localhost:30080/", "08-app-browser", 1000)
    shot(page, "http://localhost:30080/api/items", "09-app-api-items", 1000)

    # Prometheus
    shot(page, "http://localhost:30090/targets?search=devops", "10-prometheus-targets", 4000)
    q = "sum(rate(app_requests_total[1m])) by (path)"
    shot(page, f"http://localhost:30090/query?g0.expr={q}&g0.tab=graph&g0.range_input=15m", "11-prometheus-query", 4000)
    shot(page, "http://localhost:30090/alerts", "12-prometheus-alerts", 4000)

    # Grafana
    page.goto("http://localhost:30030/login")
    page.fill("input[name='user']", "admin")
    page.fill("input[name='password']", "admin123")
    page.click("button[type='submit']")
    page.wait_for_timeout(3000)
    page.set_viewport_size({"width": 1600, "height": 1100})
    shot(page, "http://localhost:30030/d/devops-app?orgId=1&refresh=10s", "13-grafana-app-dashboard", 8000)
    shot(page, "http://localhost:30030/dashboards?query=Kubernetes", "14-grafana-dashboard-list", 3000)
    shot(page, "http://localhost:30030/d/85a562078cdf77779eaa1add43ccec1e/kubernetes-compute-resources-namespace-pods"
               "?orgId=1&var-namespace=devops-app", "15-grafana-k8s-namespace", 8000)

    browser.close()
