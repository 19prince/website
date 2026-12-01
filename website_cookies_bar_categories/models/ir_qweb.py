# Copyright 2026 19 Prince
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
from urllib3.util import parse_url

from odoo import models
from odoo.http import request

# Google tag hosts follow Consent Mode (Analytics or Advertising), never
# External media alone. Same list as static/src/js/cookie_watcher.js.
CONSENT_MODE_HOSTS = (
    "googletagmanager.com",
    "google-analytics.com",
    "analytics.google.com",
)


def _host_in(host, domains):
    bare = (domain.removeprefix("www.") for domain in domains)
    return any(host == domain or host.endswith("." + domain) for domain in bare)


class IrQweb(models.AbstractModel):
    _inherit = "ir.qweb"

    def _get_template_cache_keys(self):
        """The <head> of website.layout is cached per page (t-cache) and holds
        the consent script, which depends on the visitor's choice: cache one
        version per choice, as core does with `cookies_allowed`."""
        return super()._get_template_cache_keys() + ["cookie_categories"]

    def _prepare_frontend_environment(self, values):
        """Server-side blocking of 3rd-party iframes and scripts follows the
        External media choice, not the general `optional` flag."""
        ir_qweb = super()._prepare_frontend_environment(values)
        website = request and request.env["website"].get_current_website()
        if not website or not website.cookies_bar:
            return ir_qweb
        categories = website._get_cookie_categories()
        return ir_qweb.with_context(
            cookies_allowed=bool(categories and categories["media"]),
            cookie_categories=categories and tuple(sorted(categories.items())),
        )

    def _post_processing_att(self, tagName, atts):
        """Core blocks 3rd-party scripts by External media (`cookies_allowed`).
        Google tag hosts follow Analytics or Advertising instead, as in
        static/src/js/cookie_watcher.js."""
        atts = super()._post_processing_att(tagName, atts)
        if (
            tagName != "script"
            or not request
            or self.env.context.get("inherit_branding")
            or request.env.user.has_group("website.group_website_restricted_editor")
        ):
            return atts
        website = request.env["website"].get_current_website()
        if not (website.cookies_bar and website.block_third_party_domains):
            return atts
        src = atts.get("data-nocookie-src") or atts.get("src") or ""
        host = (parse_url(src.lower()).host or "").removeprefix("www.")
        if not (
            host
            and _host_in(host, CONSENT_MODE_HOSTS)
            and _host_in(host, (website.blocked_third_party_domains or "").split())
        ):
            return atts
        categories = dict(self.env.context.get("cookie_categories") or ())
        allowed = categories.get("analytics") or categories.get("ads")
        if allowed and atts.get("data-need-cookies-approval"):
            atts["src"] = atts.pop("data-nocookie-src")
            del atts["data-need-cookies-approval"]
        elif not allowed and not atts.get("data-need-cookies-approval"):
            atts["data-need-cookies-approval"] = "true"
            atts["data-nocookie-src"] = atts["src"]
            atts["src"] = "about:blank"
        return atts
