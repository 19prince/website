# Copyright 2026 19 Prince
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
import json
import re

from odoo.tests import HttpCase, tagged

LEGACY_ACCEPTED = json.dumps({"required": True, "optional": True})
YOUTUBE = "https://www.youtube.com/embed/test123"
GTAG = "https://www.googletagmanager.com/gtag/js?id=G-TEST"
WATCHER = "/website_cookies_bar_categories/static/src/js/cookie_watcher.js"
CORE_WATCHER = "/website/static/src/js/content/cookie_watcher.js"


def choice(analytics=False, ads=False, media=False):
    return json.dumps(
        {
            "required": True,
            "optional": analytics,
            "analytics": analytics,
            "ads": ads,
            "media": media,
        }
    )


@tagged("post_install", "-at_install")
class TestMediaAndOptionalCookies(HttpCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.website = cls.env["website"].get_current_website()
        cls.website.write({"cookies_bar": True, "block_third_party_domains": True})
        cls.env["website.page"].create(
            {
                "name": "Embed test",
                "url": "/wcbc-embed",
                "website_id": cls.website.id,
                "is_published": True,
                "type": "qweb",
                "key": "website_cookies_bar_categories.test_embed_page",
                "arch": f"""<t t-name="website_cookies_bar_categories.test_embed_page">
                    <t t-call="website.layout">
                        <div id="wrap">
                            <iframe class="o_test_embed" src="{YOUTUBE}"/>
                            <script class="o_test_gtag" src="{GTAG}"
                                integrity="sha384-test" crossorigin="anonymous"/>
                        </div>
                    </t>
                </t>""",
            }
        )

    def _get(self, url, consent=None):
        self.opener.cookies.clear()
        if consent is not None:
            self.opener.cookies.set("website_cookies_bar", consent)
        res = self.url_open(url)
        self.assertEqual(res.status_code, 200)
        return res.text

    def _embed_tag(self, consent):
        html = self._get("/wcbc-embed", consent)
        match = re.search(r"<iframe[^>]*o_test_embed[^>]*>", html)
        self.assertTrue(match, "test embed not rendered")
        return match.group(0)

    def test_embeds_follow_media(self):
        for consent, blocked in (
            (None, True),
            (LEGACY_ACCEPTED, True),
            (choice(analytics=True), True),
            (choice(media=True), False),
        ):
            with self.subTest(consent=consent):
                tag = self._embed_tag(consent)
                self.assertEqual("data-need-cookies-approval" in tag, blocked, tag)
                self.assertEqual(f' src="{YOUTUBE}"' in tag, not blocked, tag)

    def test_script_watcher_always_loaded(self):
        # Also with External media accepted: Google tag hosts still need
        # Analytics or Advertising.
        for consent in (None, choice(analytics=True), choice(media=True)):
            with self.subTest(consent=consent):
                html = self._get("/", consent)
                self.assertNotIn(CORE_WATCHER, html)
                self.assertIn(WATCHER, html)

    def test_google_tag_host_ignores_media(self):
        for consent, blocked in (
            (None, True),
            (choice(media=True), True),
            (choice(analytics=True), False),
            (choice(ads=True), False),
            (choice(analytics=True, media=True), False),
        ):
            with self.subTest(consent=consent):
                html = self._get("/wcbc-embed", consent)
                match = re.search(r"<script[^>]*o_test_gtag[^>]*>", html)
                self.assertTrue(match, "test script not rendered")
                tag = match.group(0)
                self.assertEqual("data-need-cookies-approval" in tag, blocked, tag)
                released = f' src="{GTAG}"' in tag.replace("&amp;", "&")
                self.assertEqual(released, not blocked, tag)
                self.assertIn('integrity="sha384-test"', tag)

    def test_campaign_cookies_follow_analytics(self):
        for consent, allowed in (
            (None, False),
            (LEGACY_ACCEPTED, False),
            (choice(media=True), False),
            (choice(analytics=True), True),
        ):
            with self.subTest(consent=consent):
                self._get("/?utm_source=newsletter", consent)
                self.assertEqual(
                    self.opener.cookies.get("odoo_utm_source") == "newsletter",
                    allowed,
                )

    def test_malformed_cookie_is_no_choice(self):
        for url, value in (
            ("/", "{broken"),
            ("/?utm_source=newsletter", "{broken"),
            ("/", "[" * 2000),  # nesting past Python's recursion limit
        ):
            with self.subTest(url=url, value=value[:10]):
                # _get asserts a 200: no error page.
                self._get(url, value)
                self.assertNotIn("odoo_utm_source", self.opener.cookies)
