import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
S8Q_DIR = ROOT / "data" / "sankey_8q"
NON_STOCK_DIRS = {
    "macro", "rotation", "rates", "valuation", "assets", "data",
    "scripts", "logs", "exports", "reports",
}


def sanitize(s):
    return s.replace("\u2014", "-").replace("\u2013", "-")


def inject_one(slug):
    html_path = ROOT / slug / "index.html"
    json_path = S8Q_DIR / f"{slug}.json"
    if not html_path.exists() or not json_path.exists():
        return False

    txt = html_path.read_text(encoding="utf-8")
    # Remove any previous SANKEY_8Q block
    txt = re.sub(r"\n?<!-- SANKEY_8Q_START -->[\s\S]*?<!-- SANKEY_8Q_END -->\n?", "\n", txt)

    payload_str = json.dumps(
        json.loads(json_path.read_text(encoding="utf-8")),
        ensure_ascii=False,
    ).replace("</", "<\\/")

    block = (
        "<!-- SANKEY_8Q_START -->\n"
        '<link rel="stylesheet" href="../assets/sankey_8q.css?v=1" />\n'
        f'<script type="application/json" id="sankey-8q-data">{payload_str}</script>\n'
        f'<script src="../assets/sankey_8q.js?v=1" data-slug="{slug}" defer></script>\n'
        "<!-- SANKEY_8Q_END -->\n"
    )

    if "<!-- CHATBOT_WIDGET_START -->" in txt:
        txt = txt.replace("<!-- CHATBOT_WIDGET_START -->", block + "<!-- CHATBOT_WIDGET_START -->", 1)
    elif "</body>" in txt:
        txt = txt.replace("</body>", block + "</body>", 1)
    else:
        txt += "\n" + block

    html_path.write_text(sanitize(txt), encoding="utf-8")
    return True


def main():
    slugs = sorted([
        p.parent.name for p in ROOT.glob("*/index.html")
        if p.parent.name not in NON_STOCK_DIRS
    ])
    done = 0
    missing = []
    for slug in slugs:
        if inject_one(slug):
            done += 1
        else:
            missing.append(slug)
    print(f"SANKEY_8Q_INJECTED count={done}/{len(slugs)} missing={missing}")


if __name__ == "__main__":
    main()
