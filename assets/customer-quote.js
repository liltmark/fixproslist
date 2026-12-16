/* FixProsList customer conversion layer (2026-12-16)
   Sticky mobile call bar + short free-quote form + GA4 events.
   Service-correct tracked lines (LeadSmart map 2026-12-15). Retired
   (833) 461-1023 is never used. Honest copy only: no invented reviews,
   ratings, prices or coverage claims. */
(function () {
  "use strict";
  if (window.__fplQuote) return;
  window.__fplQuote = true;

  var script = document.currentScript;
  var SERVICES = [
    { key: "roofing", label: "Roofing", phone: "+18442110179", display: "(844) 211-0179", match: /roof/ },
    { key: "garage-doors", label: "Garage Door Repair", phone: "+18312931196", display: "(831) 293-1196", match: /garage/ },
    { key: "pest-control", label: "Pest Control", phone: "+13232188406", display: "(323) 218-8406", match: /pest|termite/ },
    { key: "plumbing", label: "Plumbing", phone: "+18445781727", display: "(844) 578-1727", match: /plumb|drain|water-heater|sewer|sump/ },
    { key: "electrical", label: "Electrical", phone: "+18666874517", display: "(866) 687-4517", match: /electric|rewir/ },
    { key: "hvac", label: "HVAC / AC Repair", phone: "+18589550579", display: "(858) 955-0579", match: /hvac|\bac\b|air-condition|heat-pump|furnace/ },
    { key: "appliances", label: "Appliance Repair", phone: "+13238311502", display: "(323) 831-1502", match: /appliance|refrigerator|washing-machine/ },
    { key: "painting", label: "Painting", phone: "+13214780719", display: "(321) 478-0719", match: /paint/ },
    { key: "flooring", label: "Carpet & Flooring", phone: "+13803330948", display: "(380) 333-0948", match: /floor|carpet/ },
    { key: "windows", label: "Replacement Windows", phone: "+18337543775", display: "(833) 754-3775", match: /window/ },
    { key: "handyman", label: "Handyman", phone: "+13862966181", display: "(386) 296-6181", match: /handyman/ },
    { key: "emergency", label: "24/7 Emergency Help", phone: "+13862966181", display: "(386) 296-6181", match: /emergency/ }
  ];
  var GENERAL = { key: "general", label: "Home Services", phone: "+13862966181", display: "(386) 296-6181" };

  function detect() {
    var forced = script && script.getAttribute("data-service");
    if (forced) {
      for (var i = 0; i < SERVICES.length; i++) if (SERVICES[i].key === forced) return SERVICES[i];
    }
    var hay = (location.pathname + " " + document.title).toLowerCase();
    for (var j = 0; j < SERVICES.length; j++) if (SERVICES[j].match.test(hay)) return SERVICES[j];
    return GENERAL;
  }
  var svc = detect();
  var showForm = !(script && script.getAttribute("data-form") === "off");

  function track(name, params) {
    try {
      if (typeof window.gtag === "function") window.gtag("event", name, params || {});
    } catch (e) { /* analytics must never break the page */ }
  }

  var css = [
    ".fpl-sticky-bar{display:none}",
    "@media(max-width:820px){",
    ".fpl-sticky-bar{display:flex;position:fixed;left:0;right:0;bottom:0;z-index:999;gap:8px;padding:8px 10px calc(8px + env(safe-area-inset-bottom));background:rgba(255,255,255,.97);border-top:1px solid #d9e2ec;box-shadow:0 -4px 18px rgba(15,42,67,.14)}",
    ".fpl-sticky-bar a{flex:1;text-align:center;text-decoration:none;font-weight:800;font-size:15px;padding:13px 8px;border-radius:10px;line-height:1.2}",
    ".fpl-sticky-call{background:#0f6b3a;color:#fff!important}",
    ".fpl-sticky-quote{background:#f59e0b;color:#1a1a1a!important}",
    "body{padding-bottom:72px}",
    ".wa-float{bottom:84px!important}",
    "}",
    ".fpl-quote{max-width:880px;margin:34px auto;padding:26px 22px;border:1px solid #d9e2ec;border-radius:16px;background:#f7fafc;color:#123}",
    ".fpl-quote h2{margin:0 0 8px;font-size:clamp(22px,4vw,30px);line-height:1.15}",
    ".fpl-quote p{margin:0 0 16px;color:#345}",
    ".fpl-quote form{display:grid;grid-template-columns:1fr 1fr;gap:12px}",
    ".fpl-quote label{font-weight:700;font-size:14px;display:block}",
    ".fpl-quote input,.fpl-quote select,.fpl-quote textarea{width:100%;box-sizing:border-box;margin-top:5px;padding:12px;border:1px solid #b9c9d6;border-radius:9px;font:inherit;background:#fff}",
    ".fpl-quote .wide{grid-column:1/-1}",
    ".fpl-quote button{grid-column:1/-1;background:#f59e0b;color:#1a1a1a;border:0;border-radius:10px;padding:15px;font:inherit;font-weight:900;font-size:17px;cursor:pointer}",
    ".fpl-quote button:disabled{opacity:.6;cursor:wait}",
    ".fpl-quote .fine{font-size:13px;color:#567;margin:14px 0 0}",
    ".fpl-quote .msg{grid-column:1/-1;font-weight:700;display:none}",
    "@media(max-width:640px){.fpl-quote form{grid-template-columns:1fr}.fpl-quote{margin:24px 12px}}"
  ].join("\n");
  var style = document.createElement("style");
  style.textContent = css;
  document.head.appendChild(style);

  /* Sticky mobile call bar */
  var bar = document.createElement("div");
  bar.className = "fpl-sticky-bar";
  bar.setAttribute("role", "region");
  bar.setAttribute("aria-label", "Call or get free quotes");
  var quoteHref = showForm ? "#fpl-quote" : (document.querySelector(".quote-cta") ? "#fpl-partner-quote" : "/#/post-a-job");
  bar.innerHTML =
    '<a class="fpl-sticky-call" href="tel:' + svc.phone + '">Call ' + svc.display + "</a>" +
    '<a class="fpl-sticky-quote" href="' + quoteHref + '">Get Free Quotes</a>';
  document.body.appendChild(bar);
  if (!showForm) {
    var pc = document.querySelector(".quote-cta");
    if (pc && !pc.id) pc.id = "fpl-partner-quote";
  }

  /* Short quote form */
  if (showForm && !document.getElementById("fpl-quote")) {
    var options = SERVICES.concat([GENERAL]).map(function (s) {
      return '<option value="' + s.label + '"' + (s.key === svc.key ? " selected" : "") + ">" + s.label + "</option>";
    }).join("");
    var heading = svc.key === "general"
      ? "Get free quotes from local pros near you"
      : "Get free " + svc.label.toLowerCase() + " quotes near you";
    var section = document.createElement("section");
    section.className = "fpl-quote";
    section.id = "fpl-quote";
    section.innerHTML =
      "<h2>" + heading + "</h2>" +
      "<p>Tell us the job in 30 seconds. We pass your request to pros who may be able to help — you compare quotes and hire only if the price works. Prefer to talk? Call <a href=\"tel:" + svc.phone + "\">" + svc.display + "</a>.</p>" +
      '<form id="fpl-quote-form" novalidate>' +
      '<label>Your name<input name="name" autocomplete="name" required placeholder="Full name"></label>' +
      '<label>Phone<input name="phone" type="tel" autocomplete="tel" required placeholder="(555) 123-4567"></label>' +
      '<label>Service needed<select name="service">' + options + "</select></label>" +
      '<label>City or ZIP<input name="city_zip" autocomplete="postal-code" required placeholder="Miami, FL or 33101"></label>' +
      '<label class="wide">What needs doing? (optional)<textarea name="job" rows="2" placeholder="e.g. Roof leak over the kitchen, need repair quote"></textarea></label>' +
      '<input type="text" name="_honey" style="display:none" tabindex="-1" autocomplete="off">' +
      '<div class="msg" id="fpl-quote-msg" role="status"></div>' +
      '<button type="submit">Request Free Quotes</button>' +
      "</form>" +
      '<p class="fine">Free to request, no obligation to hire. FixProsList is a directory and does not perform the work or take advance payments — you pay your pro directly. Phone numbers shown are tracked partner lines; calls may be routed and recorded for quality and billing. Any cost figures in our guides are planning estimates, not quotes — your written quote from the pro is the real price.</p>';

    var footer = document.querySelector("footer");
    if (footer && footer.parentNode) footer.parentNode.insertBefore(section, footer);
    else document.body.appendChild(section);

    var form = section.querySelector("#fpl-quote-form");
    var msg = section.querySelector("#fpl-quote-msg");
    form.addEventListener("submit", function (ev) {
      ev.preventDefault();
      var data = new FormData(form);
      var name = String(data.get("name") || "").trim();
      var phone = String(data.get("phone") || "").trim();
      var cityZip = String(data.get("city_zip") || "").trim();
      msg.style.display = "block";
      if (!name || phone.replace(/\D/g, "").length < 7 || !cityZip) {
        msg.style.color = "#b00020";
        msg.textContent = "Please add your name, a valid phone number, and your city or ZIP so a pro can reach you.";
        return;
      }
      var btn = form.querySelector("button");
      btn.disabled = true;
      btn.textContent = "Sending…";
      var payload = {
        name: name,
        phone: phone,
        service: String(data.get("service") || svc.label),
        city_zip: cityZip,
        job: String(data.get("job") || ""),
        page: location.href,
        _subject: "FixProsList quote request — " + String(data.get("service") || svc.label) + " — " + cityZip,
        _template: "table",
        _captcha: "false",
        _honey: String(data.get("_honey") || "")
      };
      fetch("https://formsubmit.co/ajax/info@fixproslist.com", {
        method: "POST",
        headers: { "Content-Type": "application/json", Accept: "application/json" },
        body: JSON.stringify(payload)
      }).then(function (r) { return r.json().catch(function () { return {}; }).then(function (j) { return { ok: r.ok, j: j }; }); })
        .then(function (res) {
          if (res.ok && String(res.j.success) !== "false") {
            msg.style.color = "#0f6b3a";
            msg.textContent = "Request received. A pro may contact you at " + phone + " — please keep your phone handy. Never pay anyone in advance.";
            track("quote_form_submit", { service: payload.service, page: location.pathname });
            form.reset();
          } else {
            throw new Error("formsubmit rejected");
          }
        })
        .catch(function () {
          msg.style.color = "#b00020";
          msg.innerHTML = 'Sorry, the form did not go through. Please call <a href="tel:' + svc.phone + '">' + svc.display + "</a> instead — that reaches a pro fastest.";
          track("quote_form_error", { service: payload.service, page: location.pathname });
        })
        .then(function () {
          btn.disabled = false;
          btn.textContent = "Request Free Quotes";
        });
    });
  }

  /* GA4 click events (call / WhatsApp / sticky quote) */
  document.addEventListener("click", function (ev) {
    var a = ev.target && ev.target.closest ? ev.target.closest("a") : null;
    if (!a) return;
    var href = a.getAttribute("href") || "";
    if (href.indexOf("tel:") === 0) track("call_click", { number: href.slice(4), service: svc.key, page: location.pathname });
    else if (href.indexOf("wa.me") !== -1) track("whatsapp_click", { page: location.pathname });
    else if (a.classList.contains("fpl-sticky-quote")) track("sticky_quote_click", { service: svc.key, page: location.pathname });
  }, true);
})();
