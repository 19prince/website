- After a visitor withdraws consent, Google's tag may still send hits it
  had already queued under consent (GA4 batches hits; a final
  `user_engagement` is flushed on its own timer). They are marked as
  collected with consent and cover activity before the withdrawal only;
  nothing is sent for activity after it. Stopping them would need patching
  `navigator.sendBeacon` / `fetch`.
- Accepting *External media* lets embedded sites load their own trackers:
  for example the YouTube player contacts Google's ad servers. The bar text
  says those sites may set their own cookies.
- No consent log (who accepted what, when).
- The choice is stored per host; a shared choice across subdomains (e.g.
  `www.` and `apps.`) would need the cookie on the parent domain.
- Google Tag Manager added outside this module still loads on every page
  (only the consent signals are controlled): GTM's Google tags then run in
  Advanced Consent Mode (cookieless pings before consent), and non-Google
  tags need consent conditions configured in GTM.
- Odoo 20.0 accepts Google Tag Manager IDs in the same field; the 20.0
  port must cover them.
- 19.0 and 20.0 ports: the cookies bar moved to the Interaction API in
  19.0, so `static/src/js/cookies_bar.esm.js` must be rewritten, not
  copied.
- Not tested together with OCA `website_google_tag_manager`.
