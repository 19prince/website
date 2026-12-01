/* Copyright 2026 19 Prince
 * License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl). */

// Replaces core's website/static/src/js/content/cookie_watcher.js: same
// behaviour, but 3rd-party scripts follow the "External media" choice
// (`media` in the website_cookies_bar cookie) instead of the general
// `optional` flag, which this module uses for Analytics.
//
// Exception: Google tag hosts (core's default list blocks them) follow
// Analytics or Advertising, never External media alone. Otherwise the
// scripts that Google Tag Manager loads (gtag.js) would stay blocked for a
// visitor who accepted Analytics but not External media, and accepting
// External media would release Google tags.
//
// Called directly in the <head>; it must not import anything (see core).

window.watch3rdPartyScripts = function (thirdPartyDomainsBlockList) {
    "use strict";
    const removeWWW = (domain) =>
        domain.startsWith("www.") ? domain.slice(4) : domain;
    const blockList = thirdPartyDomainsBlockList.map(removeWWW);
    const cookieRegex = /(^|(; ))website_cookies_bar=(?<value>[^;]+)/;
    const REPLAY_SKIP = ["src", "data-nocookie-src", "data-need-cookies-approval"];
    const consentModeHosts = [
        "googletagmanager.com",
        "google-analytics.com",
        "analytics.google.com",
    ];
    // The cookies bar writes its cookie after dispatching the choice, while
    // Google Tag Manager may load scripts right away: keep the latest choice.
    let currentChoice = null;
    document.addEventListener("cookieCategoriesChanged", (ev) => {
        currentChoice = ev.detail;
    });
    const choice = () => {
        if (currentChoice) {
            return currentChoice;
        }
        const value = document.cookie.match(cookieRegex)?.groups.value;
        try {
            return (value && JSON.parse(decodeURIComponent(value))) || {};
        } catch {
            return {};
        }
    };
    const matches = (host, domains) =>
        domains.some((domain) => host === domain || host.endsWith(`.${domain}`));
    const allowed = (host) => {
        const c = choice();
        if (matches(host, consentModeHosts)) {
            return c.analytics === true || c.ads === true;
        }
        return c.media === true;
    };
    const scriptSrcDesc = Object.getOwnPropertyDescriptor(
        HTMLScriptElement.prototype,
        "src"
    );
    Object.defineProperty(HTMLScriptElement.prototype, "_src", scriptSrcDesc);
    Object.defineProperty(HTMLScriptElement.prototype, "src", {
        enumerable: true,
        configurable: true,
        get() {
            return this._src;
        },
        set(val) {
            const host = removeWWW(
                new URL(val, window.location.origin).host.toLowerCase()
            );
            if (!allowed(host) && matches(host, blockList)) {
                this.dataset.nocookieSrc = val;
                this.dataset.needCookiesApproval = "true";
                this._src = "about:blank";
            } else {
                this._src = val;
            }
        },
    });
    // Replays the scripts the new choice allows: External media releases
    // embeds, Analytics or Advertising the Google tag hosts. Media consent
    // alone never releases a Google tag host.
    document.addEventListener("cookieCategoriesChanged", () => {
        for (const scriptEl of document.querySelectorAll(
            "script[data-need-cookies-approval][data-nocookie-src]"
        )) {
            const url = scriptEl.dataset.nocookieSrc;
            const host = removeWWW(
                new URL(url, window.location.origin).host.toLowerCase()
            );
            if (!allowed(host)) {
                continue;
            }
            // Scripts must be recreated to run; switching src isn't enough.
            // Keep integrity, crossorigin, type, ... so an integrity-pinned
            // script is still checked.
            const newScript = document.createElement("script");
            for (const {name, value} of scriptEl.attributes) {
                if (!REPLAY_SKIP.includes(name)) {
                    newScript.setAttribute(name, value);
                }
            }
            // The nonce attribute is emptied once the page loads.
            newScript.nonce = scriptEl.nonce;
            newScript._src = url;
            scriptEl.insertAdjacentElement("beforebegin", newScript);
            scriptEl.remove();
        }
    });
};
