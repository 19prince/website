# Copyright 2026 19 Prince
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    website_cookies_bar_ask_ads = fields.Boolean(
        related="website_id.cookies_bar_ask_ads",
        readonly=False,
    )
    website_cookies_bar_analytics_text = fields.Char(
        related="website_id.cookies_bar_analytics_text",
        readonly=False,
    )
    website_cookies_bar_ads_text = fields.Char(
        related="website_id.cookies_bar_ads_text",
        readonly=False,
    )
    website_cookies_bar_media_text = fields.Char(
        related="website_id.cookies_bar_media_text",
        readonly=False,
    )
