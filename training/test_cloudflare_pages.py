import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_cloudflare_pages_build_contract():
    package = json.loads((ROOT / "package.json").read_text(encoding="utf-8"))
    assert package["private"] is True
    assert package["scripts"]["build"] == "node scripts/verify-pages-build.mjs"


def test_cloudflare_pages_output_is_present():
    output = ROOT / "web"
    assert output.is_dir()
    assert (output / "index.html").is_file()


def test_cloudflare_pages_wrangler_assets_directory_matches_site():
    wrangler = (ROOT / "wrangler.toml").read_text(encoding="utf-8")
    assert 'directory = "./web"' in wrangler


def test_cloudflare_pages_wrangler_previews_block_is_present():
    wrangler = (ROOT / "wrangler.toml").read_text(encoding="utf-8")
    assert "[previews]" in wrangler


def test_cloudflare_pages_redirects_avoid_pretty_url_loops():
    redirects = (ROOT / "web" / "_redirects").read_text(encoding="utf-8")
    for line in redirects.splitlines():
        parts = line.split()
        if len(parts) < 2:
            continue
        source, target = parts[0], parts[1]
        if not target.endswith(".html"):
            continue
        target_name = target.rsplit("/", 1)[-1][:-5]
        assert source != "/" + target_name, (
            f"Rewrite en boucle avec les pretty URLs : {line}"
        )


def test_cloudflare_pages_custom_redirects_are_preserved():
    redirects = (ROOT / "web" / "_redirects").read_text(encoding="utf-8")
    assert "/equipe /team.html 200" in redirects
    assert "/equipe/JD /team-jd.html 200" in redirects
    assert "/promo /promo-blockus-v1.html 200" in redirects


def test_cloudflare_pages_workers_build_contract():
    wrangler = (ROOT / "wrangler.toml").read_text(encoding="utf-8")
    assert 'main = "./dist/worker/index.js"' in wrangler
    assert 'directory = "./web"' in wrangler
    assert 'binding = "ASSETS"' in wrangler
    package = json.loads((ROOT / "package.json").read_text(encoding="utf-8"))
    assert package["scripts"]["build:worker"] == (
        "npx wrangler pages functions build --outdir=./dist/worker/ "
        "--compatibility-date=2026-12-23"
    )
