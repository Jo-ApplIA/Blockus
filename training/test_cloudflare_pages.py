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


def test_cloudflare_pages_wrangler_output_matches_site():
    wrangler = (ROOT / "wrangler.toml").read_text(encoding="utf-8")
    assert 'pages_build_output_dir = "./web"' in wrangler


def test_cloudflare_pages_wrangler_previews_block_is_present():
    wrangler = (ROOT / "wrangler.toml").read_text(encoding="utf-8")
    assert "[previews]" in wrangler
