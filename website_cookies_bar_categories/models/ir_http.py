# Copyright 2026 19 Prince
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
import json

from odoo import models
from odoo.http import request


class IrHttp(models.AbstractModel):
    _inherit = "ir.http"

    @classmethod
    def _is_allowed_cookie(cls, cookie_type):
        """Odoo's optional cookies (campaign tracking, recently viewed
        products, ...) follow the Analytics choice.

        The stored `optional` flag already equals Analytics; this only makes
        sure an answer given to core's two-button bar doesn't count before
        the bar asks again.

        A malformed cookie makes core's parser raise (an error page on every
        request): delete it and count it as no choice, so the bar shows again.
        """
        if cookie_type == "optional" and request:
            try:
                json.loads(request.cookies.get("website_cookies_bar") or "{}")
            except (ValueError, RecursionError):
                request.future_response.set_cookie("website_cookies_bar", max_age=0)
                return False
        result = super()._is_allowed_cookie(cookie_type)
        if not result or cookie_type != "optional" or not request:
            return result
        website = request.env["website"].get_current_website()
        if not website.cookies_bar:
            return result
        categories = website._get_cookie_categories()
        return bool(categories and categories["analytics"])
