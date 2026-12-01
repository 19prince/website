Odoo's cookies bar has a single "optional cookies" choice, and Odoo's
Google Analytics integration ties every Google consent type to it. When a
visitor clicks "I agree", Odoo grants `analytics_storage` **and** the three
advertising types (`ad_storage`, `ad_user_data`, `ad_personalization`),
although the bar never mentions advertising. With the cookies bar disabled,
Odoo grants all four on every page load without asking.

This module gives visitors a choice per purpose and makes the Google
consent signal match it:

- the bar offers **I agree**, **Customize** and **Only essentials**, all
  the same width. "I agree" and "Only essentials" get the same filled
  style, so refusing is as easy and as visible as accepting. "I agree"
  accepts every category offered. When *Advertising* is offered, the bar
  adds "This includes advertising cookies. You can choose under
  Customize." to its text, so accepting all is an informed choice;
- **Customize** shows one switch per category, unchecked, and **Save
  choices** stores exactly what is checked. Categories appear only when
  the website uses them:
  - *Analytics* (always offered): Odoo's own optional cookies, such as
    campaign tracking and recently viewed products, and Google Analytics
    when a measurement ID is set;
  - *Advertising*: Google advertising consent, only when "Ask for
    advertising consent" is enabled; with a Global Privacy Control signal
    the switch is shown off and disabled, and no grant is stored;
  - *External media*: embedded content (videos, maps, ...) from blocked
    3rd-party domains; it stays blocked until this category is accepted,
    whatever the other choices. It never releases Google tag hosts;
- all four Google consent types start denied; the Google tag (`gtag.js`)
  loads only after consent, so a visitor who hasn't accepted sends no
  request to Google;
- withdrawing consent denies the consent types again, removes the `_ga`
  cookies and, when a tag had already loaded, reloads the page: a Google
  Tag Manager container and the tags it started (ad pixels, ...) can't be
  stopped in place, so the page starts again under the new choice;
- an answer given to Odoo's two-button bar doesn't cover these purposes,
  so the bar is shown again to visitors who gave one;
- the Consent Mode defaults are the first script in `<head>`, before any
  Google Tag Manager snippet however it is added (website custom code,
  `website_google_tag_manager`, ...), and every choice sends the matching
  consent update. Google tags inside GTM follow the visitor's choice;
  other tags need consent conditions set in GTM;
- with the cookies bar disabled, nothing is granted.
