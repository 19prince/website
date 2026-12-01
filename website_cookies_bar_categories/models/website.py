# Copyright 2026 19 Prince
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
import json

from odoo import fields, models
from odoo.http import request

COOKIE_CATEGORIES = ("analytics", "ads", "media")


class Website(models.Model):
    _inherit = "website"

    cookies_bar_ask_ads = fields.Boolean(
        string="Ask for advertising consent",
        help="Show an Advertising choice in the cookies bar. Only enable it if "
        "this website uses Google Ads or remarketing. Without it, Google "
        "advertising consent is never granted.",
    )
    cookies_bar_analytics_text = fields.Char(
        string="Analytics text",
        translate=True,
        help="Shown under Analytics in the cookies bar. Leave empty for the "
        "default text.",
    )
    cookies_bar_ads_text = fields.Char(
        string="Advertising text",
        translate=True,
        help="Shown under Advertising in the cookies bar. Name the ad and "
        "visitor identification services this website uses, so that consent "
        "is informed. Leave empty for the default text.",
    )
    cookies_bar_media_text = fields.Char(
        string="External media text",
        translate=True,
        help="Shown under External media in the cookies bar. Leave empty for "
        "the default text.",
    )

    def _get_cookies_bar_categories_shown(self):
        """Categories the cookies bar offers, given this website's setup.

        Analytics is always offered: besides Google Analytics it governs
        Odoo's own optional cookies (campaign tracking, recently viewed
        products, ...).
        """
        self.ensure_one()
        shown = ["analytics"]
        if self.cookies_bar_ask_ads:
            shown.append("ads")
        if self.block_third_party_domains:
            shown.append("media")
        return shown

    def _get_cookie_categories(self):
        """The visitor's per-category choice, or None if they haven't made one.

        A cookie written by core Odoo's two-button bar only says whether
        "optional" cookies were accepted. That answer never covered purposes
        the bar didn't name, so it counts as no choice: the bar shows again.
        """
        self.ensure_one()
        if not request or not self.cookies_bar:
            return None
        try:
            value = json.loads(request.cookies.get("website_cookies_bar") or "{}")
        except (ValueError, RecursionError):
            return None
        if not isinstance(value, dict) or "analytics" not in value:
            return None
        return {category: value.get(category) is True for category in COOKIE_CATEGORIES}
