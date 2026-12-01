/* Copyright 2026 19 Prince
 * License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl). */
import "@website/snippets/s_popup/000";
import {_t} from "@web/core/l10n/translation";
import {cookie} from "@web/core/browser/cookie";
import {isVisible} from "@web/core/utils/ui";
import publicWidget from "@web/legacy/js/public/public_widget";

const CATEGORIES = ["analytics", "ads", "media"];

publicWidget.registry.cookies_bar.include({
    events: Object.assign({}, publicWidget.registry.cookies_bar.prototype.events, {
        "click .o_website_cookies_bar_categories_customize": "_onCustomizeClick",
        "click .o_website_cookies_bar_categories_save": "_onSaveClick",
    }),

    /**
     * @override
     */
    start() {
        // Must run before the popup reads its cookie: an answer given to
        // core's two-button bar doesn't cover the categories, so ask again.
        if (cookie.get(this.el.id) && !this._readCategories()) {
            cookie.delete(this.el.id);
        }
        const res = this._super(...arguments);
        if (!this.editableMode) {
            this._insertCategories();
            this._arrangeChoiceButtons();
        }
        return res;
    },

    // --------------------------------------------------------------------------
    // Private
    // --------------------------------------------------------------------------

    /**
     * @returns {Object|null} stored {analytics, ads, media}, or null
     */
    _readCategories() {
        let value = null;
        try {
            value = JSON.parse(cookie.get(this.el.id) || "null");
        } catch {
            return null;
        }
        if (!value || typeof value !== "object" || !("analytics" in value)) {
            return null;
        }
        return Object.fromEntries(CATEGORIES.map((c) => [c, value[c] === true]));
    },
    /**
     * Moves the server-rendered "Customize" button and categories form into
     * the bar. Done at runtime so it survives edits of the bar's content in
     * the website editor.
     */
    _insertCategories() {
        const sourceEl = document.getElementById("o_website_cookies_bar_categories");
        const acceptEl = this.el.querySelector("#cookies-consent-all");
        const contentEl = this.el.querySelector(".modal-content");
        if (!sourceEl || !acceptEl || !contentEl) {
            return;
        }
        this.customizeEl = sourceEl.querySelector(
            ".o_website_cookies_bar_categories_customize"
        );
        // Same look as the bar's own buttons, whatever layout is in use.
        this.customizeEl.className = `${acceptEl.className.replace("js_close_popup", "")} o_website_cookies_bar_categories_customize`;
        this.categoriesFormEl = sourceEl.querySelector(
            ".o_website_cookies_bar_categories_form"
        );
        contentEl.appendChild(this.categoriesFormEl);
        // "I agree" includes Advertising: say so in the bar's own text,
        // before the cookie policy link when there is one.
        const adsNoticeEl = sourceEl.querySelector(
            ".o_website_cookies_bar_categories_ads_notice"
        );
        if (adsNoticeEl) {
            const policyEl = contentEl.querySelector(".o_cookies_bar_text_policy");
            const textEl = policyEl?.closest("p") || contentEl.querySelector("p");
            if (policyEl && textEl?.contains(policyEl)) {
                policyEl.insertAdjacentElement("beforebegin", adsNoticeEl);
            } else if (textEl) {
                textEl.append(" ", adsNoticeEl);
            } else {
                contentEl.prepend(adsNoticeEl);
            }
        }
        sourceEl.remove();
        this._setChecks(this._readCategories());
    },
    /**
     * Groups the buttons as "I agree", "Customize", "Only essentials" in
     * equal-width columns (see cookies_bar.scss). "I agree" and "Only
     * essentials" get the same filled style so the two real choices carry
     * equal visual weight; "Customize" stays outlined. Only outline buttons
     * are filled: other styles set in the editor stay.
     * Runs after _insertCategories, which copies the original look.
     */
    _arrangeChoiceButtons() {
        const agreeEl = this.el.querySelector("#cookies-consent-all");
        const essentialEl = this.el.querySelector("#cookies-consent-essential");
        if (!agreeEl || !essentialEl) {
            return;
        }
        for (const buttonEl of [agreeEl, essentialEl]) {
            buttonEl.className = buttonEl.className.replace(
                /\bbtn-outline-(\w+)/,
                "btn-$1"
            );
        }
        const groupEl = document.createElement("span");
        groupEl.className = "o_website_cookies_bar_categories_choices";
        essentialEl.insertAdjacentElement("beforebegin", groupEl);
        groupEl.append(
            agreeEl,
            ...(this.customizeEl ? [this.customizeEl] : []),
            essentialEl
        );
    },
    /**
     * @param {Object|null} choice
     */
    _setChecks(choice) {
        for (const inputEl of this.categoriesFormEl.querySelectorAll("input[name]")) {
            inputEl.checked = Boolean(choice && choice[inputEl.name]);
        }
        // Global Privacy Control: Advertising is unavailable, shown off.
        const adsEl = this.categoriesFormEl.querySelector('input[name="ads"]');
        if (adsEl && navigator.globalPrivacyControl) {
            adsEl.checked = false;
            adsEl.disabled = true;
            adsEl
                .closest(".form-check")
                ?.querySelector(".o_website_cookies_bar_categories_gpc")
                ?.classList.remove("d-none");
        }
    },
    /**
     * Stores the choice in core's cookie and notifies listeners.
     *
     * Core uses one `optional` flag and one pair of events for two things.
     * They are split here:
     * - the `optional` flag = Analytics: it governs Odoo's own optional
     *   cookies (campaign tracking, recently viewed products, ...) and
     *   modules that only know that flag;
     * - `optionalCookiesAccepted` / `optionalCookiesDenied` = External media:
     *   every core listener of these events unblocks embedded 3rd-party
     *   content (the Google tag listens to `cookieCategoriesChanged`).
     *
     * @param {Object} requested {analytics, ads, media}
     */
    _applyChoice(requested) {
        // Global Privacy Control: never store an Advertising grant, so it
        // can't take effect later in a browser without the signal.
        const choice = {
            ...requested,
            ads: requested.ads && !navigator.globalPrivacyControl,
        };
        this.cookieValue = JSON.stringify({
            required: true,
            optional: choice.analytics,
            ...choice,
            ts: Date.now(),
        });
        if (this.categoriesFormEl) {
            this._setChecks(choice);
        }
        document.dispatchEvent(
            new Event(
                choice.media ? "optionalCookiesAccepted" : "optionalCookiesDenied"
            )
        );
        document.dispatchEvent(
            new CustomEvent("cookieCategoriesChanged", {detail: choice})
        );
        this._onHideModal();
        if (this.toggleEl) {
            this._updateToggleButtonState();
        }
    },

    // --------------------------------------------------------------------------
    // Handlers
    // --------------------------------------------------------------------------

    /**
     * "I agree" accepts every category offered; "Only essentials" none.
     * When Advertising is offered the bar says so (see _insertCategories).
     *
     * @override
     */
    _onAcceptClick(ev) {
        const all = ev.currentTarget.id === "cookies-consent-all";
        const offered = this.categoriesFormEl
            ? [...this.categoriesFormEl.querySelectorAll("input[name]")].map(
                  (el) => el.name
              )
            : ["analytics", "media"];
        this._applyChoice(
            Object.fromEntries(CATEGORIES.map((c) => [c, all && offered.includes(c)]))
        );
    },
    /**
     * Reopens the bar from a blocked embed's warning ("show_cookies_bar").
     * Core checks the general `optional` flag; embeds follow External media,
     * so check that and open the choices on the media switch.
     *
     * @override
     */
    _onShowCookiesBar() {
        if (this._readCategories()?.media || !this._popupAlreadyShown) {
            return;
        }
        const modalEl = this.el.querySelector(".modal");
        this.$el.find(".modal").modal("show");
        if (!isVisible(modalEl)) {
            window.alert(
                _t("Our cookies bar was blocked by your browser or an extension.")
            );
            return;
        }
        const mediaEl = this.categoriesFormEl?.querySelector('input[name="media"]');
        if (mediaEl) {
            this.categoriesFormEl.classList.remove("d-none");
            this.customizeEl?.setAttribute("aria-expanded", "true");
            mediaEl.focus();
        } else {
            modalEl.focus();
        }
    },
    /**
     * @param {Event} ev
     */
    _onCustomizeClick(ev) {
        ev.preventDefault();
        const hidden = this.categoriesFormEl.classList.toggle("d-none");
        ev.currentTarget.setAttribute("aria-expanded", String(!hidden));
        if (!hidden) {
            this.categoriesFormEl.querySelector("input")?.focus();
        }
    },
    /**
     * Saves exactly what is checked.
     *
     * @param {Event} ev
     */
    _onSaveClick(ev) {
        ev.preventDefault();
        const choice = Object.fromEntries(
            CATEGORIES.map((c) => [
                c,
                Boolean(
                    this.categoriesFormEl.querySelector(`input[name="${c}"]`)?.checked
                ),
            ])
        );
        this._applyChoice(choice);
        this._hidePopup();
    },
});
