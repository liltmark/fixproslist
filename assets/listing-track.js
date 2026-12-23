/* FixProsList listing traffic tracking (23 Dec 2026)
   Counts, per listing: detail views, Call-button taps, Visit-Website clicks.
   The buyer's own phone number and website stay exactly as they are —
   no forwarding, no recording, no number change. A "call tap" is a tap on
   the Call button, not proof a call connected.
   Events go to the owner dashboard (admin.fixproslist.com) which stores
   only the listing, the event type and the page. No visitor identity. */
(function () {
  if (window.__fplListingTrack) return;
  window.__fplListingTrack = true;
  var ENDPOINT = "https://admin.fixproslist.com/api/track";

  function send(eventType, d) {
    try {
      if (/bot|crawl|spider|slurp|headless|lighthouse/i.test(navigator.userAgent || "")) return;
      var payload = JSON.stringify({
        event: eventType,
        listing_id: String(d.id || "").slice(0, 120),
        business: String(d.business || "").slice(0, 160),
        service: String(d.service || "").slice(0, 60),
        city: String(d.city || "").slice(0, 80),
        state: String(d.state || "").slice(0, 10),
        phone: String(d.phone || "").slice(0, 30),
        page: (location.pathname + location.hash).slice(0, 200)
      });
      if (!d.id && !d.business) return;
      if (navigator.sendBeacon) {
        navigator.sendBeacon(ENDPOINT, new Blob([payload], { type: "text/plain" }));
      } else {
        fetch(ENDPOINT, { method: "POST", body: payload, keepalive: true, mode: "no-cors",
          headers: { "Content-Type": "text/plain" } }).catch(function () {});
      }
      if (typeof window.gtag === "function") {
        window.gtag("event", "listing_" + eventType, {
          listing_id: d.id || "", business: d.business || "",
          service: d.service || "", city: d.city || ""
        });
      }
    } catch (e) { /* tracking must never break the page */ }
  }

  /* Detail view, called by the directory app when a listing page renders.
     Once per listing per browser session, so refreshes don't inflate. */
  window.fplListingView = function (l) {
    if (!l || !l.id) return;
    try {
      var k = "fpl_view_" + l.id;
      if (sessionStorage.getItem(k)) return;
      sessionStorage.setItem(k, "1");
    } catch (e) {}
    send("view", { id: l.id, business: l.business, service: l.service,
      city: l.city, state: l.state, phone: l.phone });
  };

  function fromData(a) {
    return {
      id: a.getAttribute("data-listing-id") || "",
      business: a.getAttribute("data-business") || "",
      service: a.getAttribute("data-service") || "",
      city: a.getAttribute("data-city") || "",
      state: a.getAttribute("data-state") || "",
      phone: a.getAttribute("data-phone") || ""
    };
  }

  /* Static listing page (/listing/<slug>.html): identity from the page. */
  function staticListing() {
    var m = location.pathname.match(/\/listing\/([^/]+)\.html$/);
    if (!m) return null;
    var biz = document.querySelector(".bizname");
    var cta = document.querySelector("a.cta[href^='tel:']");
    var meta = document.querySelector(".meta");
    var parts = meta ? meta.textContent.split("·").map(function (s) { return s.trim(); }) : [];
    var loc = (parts[1] || "").split(",").map(function (s) { return s.trim(); });
    return {
      id: "static-" + m[1],
      business: biz ? biz.textContent.trim() : m[1],
      service: parts[0] || "",
      city: loc[0] || "", state: loc[1] || "",
      phone: cta ? cta.getAttribute("href").replace("tel:", "") : ""
    };
  }

  document.addEventListener("click", function (e) {
    var a = e.target && e.target.closest ? e.target.closest("a") : null;
    if (!a) return;
    var href = a.getAttribute("href") || "";

    /* Directory app links carry the listing identity in data attributes. */
    if (a.hasAttribute("data-listing-id")) {
      var d = fromData(a);
      if (href.indexOf("tel:") === 0) send("call_click", d);
      else if (/^https?:\/\//.test(href) && href.indexOf("fixproslist.com") === -1) send("website_click", d);
      return;
    }

    /* Static listing page: only the listing's own call number and its own
       website count. Service-line numbers and related listings do not. */
    var s = staticListing();
    if (!s) return;
    if (href.indexOf("tel:") === 0) {
      var digits = href.replace(/\D/g, ""), own = String(s.phone).replace(/\D/g, "");
      if (own && digits.slice(-10) === own.slice(-10)) send("call_click", s);
    } else if (/^https?:\/\//.test(href) && a.target === "_blank" &&
               href.indexOf("fixproslist.com") === -1 &&
               href.indexOf("google.com") === -1 && href.indexOf("g.page") === -1) {
      send("website_click", s);
    }
  }, true);

  /* Static listing page view (once per session). */
  function staticView() {
    var s = staticListing();
    if (s) window.fplListingView(s);
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", staticView);
  else staticView();
})();
