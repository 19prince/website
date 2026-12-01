/* Copyright 2026 19 Prince
 * License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl). */
import {registry} from "@web/core/registry";

// One tour per cookies bar choice. The test browser can't reach Google, so
// each checks what the page tells Google (the last Consent Mode update),
// whether the Google tag was added, and what the consent cookie stores.

const AD_TYPES = ["ad_storage", "ad_user_data", "ad_personalization"];
const BAR = "#website_cookies_bar";

function lastConsentUpdate() {
    return (window.dataLayer || [])
        .filter((entry) => entry && entry[0] === "consent" && entry[1] === "update")
        .at(-1)?.[2];
}

function storedChoice() {
    const value = document.cookie.match(/(^|; )website_cookies_bar=([^;]+)/)?.[2];
    return value ? JSON.parse(decodeURIComponent(value)) : null;
}

function tagAdded() {
    return Boolean(
        document.querySelector('script[src*="googletagmanager.com/gtag/js"]')
    );
}

function fail(message) {
    throw new Error(
        `${message} | update=${JSON.stringify(lastConsentUpdate())}` +
            ` cookie=${JSON.stringify(storedChoice())} tag=${tagAdded()}`
    );
}

function checkConsentUpdate({analytics, ads, stored}) {
    const update = lastConsentUpdate();
    if (!stored) {
        if (update) {
            fail("Consent was updated before any choice");
        }
        return;
    }
    if (!update) {
        fail("No consent update after the choice");
    }
    if ((update.analytics_storage === "granted") !== analytics) {
        fail("Wrong analytics_storage");
    }
    for (const type of AD_TYPES) {
        if ((update[type] === "granted") !== ads) {
            fail(`Wrong ${type}`);
        }
    }
}

/**
 * @param {Object} expected
 * @param {Boolean} expected.analytics analytics_storage granted
 * @param {Boolean} expected.ads the three ad types granted
 * @param {Boolean} expected.stored a choice is in the cookie
 * @returns {Object} tour step checking the page state
 */
function check({analytics, ads, stored = true}) {
    return {
        content: `Expect analytics=${analytics} ads=${ads}`,
        // The bar dispatches the choice synchronously on click.
        trigger: "body",
        run() {
            checkConsentUpdate({analytics, ads, stored});
            if (tagAdded() !== (analytics || ads)) {
                fail("Google tag added when it shouldn't be, or missing");
            }
            const choice = storedChoice();
            if (stored !== Boolean(choice && "analytics" in choice)) {
                fail("Wrong stored choice");
            }
            if (stored && (choice.analytics !== analytics || choice.ads !== ads)) {
                fail("Stored choice doesn't match");
            }
        },
    };
}

const tours = {
    no_click: [
        {content: "The bar is shown", trigger: `${BAR} a#cookies-consent-all:visible`},
        check({analytics: false, ads: false, stored: false}),
    ],
    essentials: [
        {
            content: "Click Only essentials",
            trigger: `${BAR} a#cookies-consent-essential`,
            run: "click",
        },
        check({analytics: false, ads: false}),
    ],
    analytics_only: [
        {
            content: "Open Customize",
            trigger: `${BAR} .o_website_cookies_bar_categories_customize`,
            run: "click",
        },
        {
            content: "Turn on Analytics",
            trigger: `${BAR} input[name="analytics"]:visible`,
            run: "click",
        },
        {
            content: "Save choices",
            trigger: `${BAR} .o_website_cookies_bar_categories_save`,
            run: "click",
        },
        check({analytics: true, ads: false}),
    ],
    agree_with_ads: [
        {
            content: "The bar says I agree includes advertising",
            trigger: `${BAR} .o_website_cookies_bar_categories_ads_notice:visible`,
        },
        {
            content: "Click I agree",
            trigger: `${BAR} a#cookies-consent-all`,
            run: "click",
        },
        check({analytics: true, ads: true}),
    ],
    agree_with_gpc: [
        {
            content: "The browser sends Global Privacy Control",
            trigger: `${BAR} a#cookies-consent-all`,
            run() {
                Object.defineProperty(navigator, "globalPrivacyControl", {
                    configurable: true,
                    get: () => true,
                });
            },
        },
        {
            content: "Click I agree",
            trigger: `${BAR} a#cookies-consent-all`,
            run: "click",
        },
        // Advertising is neither signalled to Google nor stored.
        check({analytics: true, ads: false}),
    ],
};

for (const [name, steps] of Object.entries(tours)) {
    registry
        .category("web_tour.tours")
        .add(`website_cookies_bar_categories_${name}`, {url: "/", steps: () => steps});
}
