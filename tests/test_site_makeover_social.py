"""Tests for social-card generation and section mapping in site_makeover."""

import importlib.util
from pathlib import Path

import pytest

HOOK = Path(__file__).resolve().parent.parent / "hooks" / "site_makeover.py"
spec = importlib.util.spec_from_file_location("site_makeover", HOOK)
site_makeover = importlib.util.module_from_spec(spec)
spec.loader.exec_module(site_makeover)


@pytest.mark.parametrize(
    "url,section",
    [
        ("https://gh.usful.be/", "home"),
        ("https://gh.usful.be/nl/", "home"),
        ("https://gh.usful.be/about/", "about"),
        ("https://gh.usful.be/nl/blog/2026/post/", "blog"),
        ("https://gh.usful.be/projects/", "projects"),
        ("https://gh.usful.be/abbreviations/", "abbreviations"),
        ("https://gh.usful.be/nl/abbreviations/api/", "abbreviations"),
        ("https://gh.usful.be/thuis-v4/usage/", "thuis"),
        ("https://gh.usful.be/home-lab-docs/", "home-lab"),
        ("https://gh.usful.be/radio-community/", "radio"),
        ("https://gh.usful.be/clock/", "projects"),
        ("https://gh.usful.be/something-else/", "default"),
    ],
)
def test_section_mapping(url, section):
    assert site_makeover._section(url) == section


def test_social_image_url_languages():
    assert (
        site_makeover._social_image_url("blog", "en")
        == "https://gh.usful.be/assets/images/social/blog-en.png"
    )
    assert (
        site_makeover._social_image_url("blog", "nl")
        == "https://gh.usful.be/nl/assets/images/social/blog-nl.png"
    )


def test_generate_social_images(tmp_path):
    pytest.importorskip("PIL")
    from PIL import Image

    for lang in ("en", "nl"):
        count = site_makeover._generate_social_images(tmp_path / lang, lang)
        assert count == len(site_makeover.SOCIAL_SECTIONS)
        for section in site_makeover.SOCIAL_SECTIONS:
            path = tmp_path / lang / "assets/images/social" / f"{section}-{lang}.png"
            assert path.exists() and path.stat().st_size > 1000
            with Image.open(path) as img:
                assert img.size == (1200, 630)
                assert img.format == "PNG"
