Nothing to do after configuration. Visitors who click "I agree" in the
cookies bar are measured by Google Analytics; visitors who choose "Only
essentials", or who have not answered yet, are not. When Advertising is
offered, "I agree" includes it and the bar says so.

To check a page, open your browser's developer tools and look at the
`consent` entries of `dataLayer`. All four types start `denied`. After
"I agree", `analytics_storage` is `granted`; the three advertising types
(`ad_storage`, `ad_user_data`, `ad_personalization`) are `granted` only
when "Ask for advertising consent" is enabled, the visitor accepted
Advertising ("I agree" or its switch), and the browser sends no Global
Privacy Control signal. After "Only essentials" all four stay
`denied`.

**For developers.** Core uses one `optional` flag and one pair of events
for two different things. This module splits them:

- the `optional` flag in the `website_cookies_bar` cookie (and
  `ir.http._is_allowed_cookie('optional')`) follows **Analytics**. It
  governs Odoo's own optional cookies (campaign tracking, recently viewed
  products, survey and forum cookies) and modules that only know that flag;
- the `optionalCookiesAccepted` / `optionalCookiesDenied` events, the
  server-side blocking of 3rd-party iframes and scripts, and the script
  watcher follow **External media**, except Google tag hosts
  (`googletagmanager.com`, `google-analytics.com`, `analytics.google.com`),
  which follow **Analytics** or **Advertising** only;
- the full choice is in the cookie as `analytics`, `ads` and `media`, and
  each change dispatches `cookieCategoriesChanged` with that object as
  `detail`.
