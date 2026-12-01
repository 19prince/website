# Copyright 2026 19 Prince
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
import json

from odoo.tests import HttpCase, tagged

GA_KEY = "G-TEST123456"
LEGACY_ACCEPTED = json.dumps({"required": True, "optional": True})


def choice(analytics=False, ads=False, media=False):
    return json.dumps(
        {
            "required": True,
            "optional": analytics or ads or media,
            "analytics": analytics,
            "ads": ads,
            "media": media,
        }
    )


@tagged("post_install", "-at_install")
class TestTrackingCode(HttpCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.website = cls.env["website"].get_current_website()
        cls.website.write(
            {
                "google_analytics_key": GA_KEY,
                "cookies_bar": True,
                "block_third_party_domains": True,
                "cookies_bar_ask_ads": False,
            }
        )

    def _home(self, consent=None):
        self.opener.cookies.clear()
        if consent is not None:
            self.opener.cookies.set("website_cookies_bar", consent)
        res = self.url_open("/")
        self.assertEqual(res.status_code, 200)
        return res.text

    def assertNoCoreGrant(self, html):
        for snippet in ("allConsentsGranted", "updateConsents"):
            self.assertNotIn(snippet, html)

    def test_core_tracking_scripts_replaced(self):
        html = self._home()
        self.assertIn('id="tracking_code_consent"', html)
        self.assertIn(f'var gaId = "{GA_KEY}";', html)
        # Core's runtime patch looks this id up and would re-grant ads.
        self.assertNotIn('id="tracking_code_config"', html)
        # gtag.js is never in the page source; it loads only after consent.
        self.assertNotIn('id="tracking_code"', html)
        self.assertNotIn('src="https://www.googletagmanager.com/gtag/js', html)
        self.assertNoCoreGrant(html)

    def test_no_choice_yet(self):
        html = self._home()
        self.assertIn("var choice = null;", html)
        self.assertIn("analytics_storage: 'denied'", html)

    def test_legacy_answer_is_no_choice(self):
        # Core's two-button "I agree" never covered the categories.
        html = self._home(LEGACY_ACCEPTED)
        self.assertIn("var choice = null;", html)

    def test_stored_choice_rendered(self):
        html = self._home(choice(analytics=True))
        self.assertIn(
            'var choice = {"analytics": true, "ads": false, "media": false};', html
        )
        self.assertIn("var askAds = false;", html)

    def test_head_cache_follows_choice(self):
        # <head> is t-cached per page: the visitor's choice must be part of
        # the cache key, or the first visitor's choice is served to all.
        for consent, expected in (
            (None, "var choice = null;"),
            (choice(analytics=True), '"analytics": true'),
            (None, "var choice = null;"),
            (choice(media=True), '"media": true'),
        ):
            with self.subTest(consent=consent):
                head = self._home(consent).split("</head>")[0]
                self.assertIn(expected, head)

    def test_cookies_bar_off_grants_nothing(self):
        # Core treats a disabled cookies bar as full consent.
        self.website.cookies_bar = False
        html = self._home(choice(analytics=True))
        self.assertIn("var choice = null;", html)
        self.assertNotIn('id="o_website_cookies_bar_categories"', html)

    def test_media_only_grants_no_google_consent(self):
        html = self._home(choice(media=True))
        self.assertIn(
            'var choice = {"analytics": false, "ads": false, "media": true};', html
        )


@tagged("post_install", "-at_install")
class TestCategoriesPanel(HttpCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.website = cls.env["website"].get_current_website()
        cls.website.write({"cookies_bar": True})

    def _shown(self):
        html = self.url_open("/").text
        return [
            c
            for c in ("analytics", "ads", "media")
            if f'name="{c}"' in html
            and f'id="o_website_cookies_bar_categories_{c}"' in html
        ]

    def test_category_texts_per_website(self):
        self.website.write(
            {"cookies_bar_ask_ads": True, "block_third_party_domains": True}
        )
        html = self.url_open("/").text
        self.assertIn("Measure and personalize our ads", html)
        self.website.cookies_bar_ads_text = "LinkedIn Insight Tag and RB2B"
        html = self.url_open("/").text
        self.assertIn("LinkedIn Insight Tag and RB2B", html)
        self.assertNotIn("Measure and personalize our ads", html)

    def test_categories_follow_website_setup(self):
        cases = (
            # (GA key, ask ads, block 3rd-party domains) -> categories
            ((False, False, False), ["analytics"]),
            ((True, False, False), ["analytics"]),
            ((True, True, False), ["analytics", "ads"]),
            ((False, True, True), ["analytics", "ads", "media"]),
            ((True, True, True), ["analytics", "ads", "media"]),
        )
        for (ga, ads, media), expected in cases:
            with self.subTest(ga=ga, ads=ads, media=media):
                self.website.write(
                    {
                        "google_analytics_key": GA_KEY if ga else False,
                        "cookies_bar_ask_ads": ads,
                        "block_third_party_domains": media,
                    }
                )
                self.assertEqual(self._shown(), expected)
                # "I agree" includes Advertising: the bar must say so.
                self.assertEqual(
                    "This includes advertising cookies" in self.url_open("/").text,
                    ads,
                )
                self.assertEqual(
                    self.website._get_cookies_bar_categories_shown(), expected
                )


@tagged("post_install", "-at_install")
class TestGoogleTagManager(HttpCase):
    """Consent defaults must precede any Google Tag Manager snippet, which
    treats unset consent as granted, however GTM is added."""

    GTM = "<script>/* gtm-marker */</script>"

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.website = cls.env["website"].get_current_website()
        cls.website.write(
            {
                "google_analytics_key": False,
                "cookies_bar": True,
                "custom_code_head": cls.GTM,
            }
        )

    def test_defaults_before_custom_code_gtm(self):
        html = self.url_open("/").text
        head = html.split("</head>")[0]
        self.assertIn('id="tracking_code_consent"', head)
        self.assertIn("var gaId = null;", head)
        self.assertLess(
            head.index("gtag('consent', 'default'"), head.index("gtm-marker")
        )

    def test_nothing_injected_without_bar_or_ga(self):
        self.website.cookies_bar = False
        html = self.url_open("/").text
        self.assertNotIn('id="tracking_code_consent"', html)

    def test_gtm_id_in_analytics_field_loads_after_consent(self):
        self.website.write(
            {"google_analytics_key": "GTM-TEST123", "custom_code_head": ""}
        )
        html = self.url_open("/").text
        self.assertIn('var gaId = "GTM-TEST123";', html)
        # The container is never in the page source: loaded only after consent.
        self.assertNotIn("gtm.js?id=GTM-TEST123", html)
        self.assertNotIn('src="https://www.googletagmanager.com/gtm.js', html)
        # A 'js' command queued before a GTM container stops its non-Google
        # tags: it may only be sent on the gtag.js (G-) branch.
        script = html.split('id="tracking_code_consent"')[1].split("</script>")[0]
        self.assertGreater(script.index("gtag('js'"), script.index("} else {"))

    def test_categories_shown_to_logged_in_editor(self):
        # Odoo marks publishers as `editable` outside edit mode too.
        self.authenticate("admin", "admin")
        html = self.url_open("/").text
        self.assertIn('id="o_website_cookies_bar_categories"', html)


@tagged("post_install", "-at_install")
class TestConsentTour(HttpCase):
    def test_agree_without_ads_grants_analytics_only(self):
        website = self.env["website"].get_current_website()
        website.write(
            {
                "google_analytics_key": False,
                "cookies_bar": True,
                "cookies_bar_ask_ads": False,
            }
        )
        self.start_tour("/", "website_cookies_bar_categories_agree")

    def test_withdrawal_reloads_loaded_tags(self):
        website = self.env["website"].get_current_website()
        website.write(
            {
                "google_analytics_key": "GTM-TEST",
                "cookies_bar": True,
                "cookies_bar_ask_ads": True,
            }
        )
        self.start_tour("/", "website_cookies_bar_categories_withdraw")


@tagged("post_install", "-at_install")
class TestConsentChoices(HttpCase):
    """Each cookies bar choice, clicked in a browser
    (static/tests/tours/consent_choices.esm.js)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env["website"].get_current_website().write(
            {
                "google_analytics_key": GA_KEY,
                "cookies_bar": True,
                "cookies_bar_ask_ads": True,
            }
        )

    def _tour(self, name):
        self.start_tour("/", f"website_cookies_bar_categories_{name}")

    def test_no_click(self):
        self._tour("no_click")

    def test_only_essentials(self):
        self._tour("essentials")

    def test_customize_analytics_only(self):
        self._tour("analytics_only")

    def test_agree_with_ads(self):
        self._tour("agree_with_ads")

    def test_agree_with_gpc(self):
        self._tour("agree_with_gpc")
