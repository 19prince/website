/* Copyright 2026 19 Prince
 * License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl). */
import {registry} from "@web/core/registry";

/**
 * @returns {Object|undefined} the last Google consent update in dataLayer
 */
function lastConsentUpdate() {
    return (window.dataLayer || [])
        .filter((entry) => entry && entry[0] === "consent" && entry[1] === "update")
        .at(-1)?.[2];
}

registry.category("web_tour.tours").add("website_cookies_bar_categories_agree", {
    url: "/",
    steps: () => [
        {
            content: "Nothing is granted before the visitor chooses",
            trigger: "#website_cookies_bar a#cookies-consent-all",
            run() {
                if (lastConsentUpdate()) {
                    throw new Error("Consent was updated before any choice.");
                }
            },
        },
        {
            content: "Click I agree",
            trigger: "#website_cookies_bar a#cookies-consent-all",
            run: "click",
        },
        {
            content: "I agree, advertising not asked: only analytics is granted",
            // The bar dispatches the choice synchronously on click.
            trigger: "body",
            run() {
                const update = lastConsentUpdate();
                if (!update || update.analytics_storage !== "granted") {
                    throw new Error(
                        `analytics_storage not granted: ${JSON.stringify(update)}`
                    );
                }
                for (const type of [
                    "ad_storage",
                    "ad_user_data",
                    "ad_personalization",
                ]) {
                    if (update[type] !== "denied") {
                        throw new Error(
                            `${type} not denied: ${JSON.stringify(update)}`
                        );
                    }
                }
            },
        },
    ],
});

registry.category("web_tour.tours").add("website_cookies_bar_categories_withdraw", {
    url: "/",
    steps: () => [
        {
            content: "Click I agree: the tag loads",
            trigger: "#website_cookies_bar a#cookies-consent-all",
            run: "click",
        },
        {
            content: "Withdraw consent",
            trigger: "body",
            run() {
                document.body.classList.add("o_wcbc_before_reload");
                document.dispatchEvent(
                    new CustomEvent("cookieCategoriesChanged", {
                        detail: {analytics: false, ads: false, media: false},
                    })
                );
            },
        },
        {
            content: "The page reloads, so tags that already ran stop",
            trigger: "body:not(.o_wcbc_before_reload)",
        },
    ],
});
