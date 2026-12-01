# Copyright 2026 19 Prince
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
{
    "name": "Website Cookies Bar Categories",
    "summary": "Cookies bar with separate analytics, advertising and media choices",
    "category": "Website",
    "version": "18.0.1.0.0",
    "author": "19 Prince, Odoo Community Association (OCA)",
    "website": "https://github.com/OCA/website",
    "license": "AGPL-3",
    "images": ["static/description/cookies_bar_customize.png"],
    "depends": ["website"],
    "data": [
        "templates/website.xml",
        "views/res_config_settings_views.xml",
    ],
    "assets": {
        "web.assets_frontend": [
            "website_cookies_bar_categories/static/src/js/cookies_bar.esm.js",
            "website_cookies_bar_categories/static/src/scss/cookies_bar.scss",
        ],
        "web.assets_tests": [
            "website_cookies_bar_categories/static/tests/tours/*.esm.js",
        ],
    },
}
