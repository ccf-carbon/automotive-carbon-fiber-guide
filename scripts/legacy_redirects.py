"""Generate redirect pages for the retired GitHub Pages project URL."""
import argparse
import html
from pathlib import Path
from urllib.parse import quote

ROOT_URL = "https://ccf-carbon.github.io/"
ALIASES = {
    "page/1/index.html": "",
    "posts/page/1/index.html": "posts/",
    "posts/page/2/index.html": "posts/",
}

def output_url(relative):
    result = ALIASES.get(relative, relative.removesuffix("index.html"))
    return ROOT_URL + quote(result, safe="/")

def redirect_document(target):
    url = html.escape(target, quote=True)
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<title>CCF Knowledge Hub has moved</title>
<link rel="canonical" href="{url}">
<meta http-equiv="refresh" content="0; url={url}">
</head><body>
<p>This CCF Knowledge Hub page has moved. <a id="destination" href="{url}">Open the new address</a>.</p>
<script>
const target = new URL(document.getElementById('destination').href);
target.search = window.location.search;
target.hash = window.location.hash;
window.location.replace(target);
</script>
</body></html>
"""

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("build", type=Path)
    args = parser.parse_args()
    build = args.build.resolve()
    if not (build / "index.html").is_file() or not (build / "posts/index.html").is_file():
        parser.error("expected a completed CCF Hugo build")
    pages = sorted(build.rglob("index.html"))
    for path in pages:
        url = output_url(path.relative_to(build).as_posix())
        path.write_text(redirect_document(url), encoding="utf-8")
    print(f"Prepared {len(pages)} matching migration redirects")

if __name__ == "__main__":
    main()
