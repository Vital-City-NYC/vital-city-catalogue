/* The Vital City toolkit — one nav, one registry, every page.
 *
 * Each tool used to hand-maintain its own <nav class="toolnav">, which is why
 * the catalogue listed three tools, growth and contacts listed four, and the
 * catalogue analysis listed none. Adding a tool meant editing every page and
 * missing one. The list below is now the only place a tool is declared.
 *
 * Usage, from any page at any depth:
 *   <link rel="stylesheet" href="../toolkit.css">
 *   <script src="../toolkit.js" data-tool="growth" defer></script>
 * The script finds its own directory from its src, so relative depth is not
 * something a page has to get right. It mounts into [data-toolkit-nav] if the
 * page provides one, otherwise it prepends itself to <body>.
 */
(function () {
  "use strict";

  // Not listed: catalogue-analysis (reached from the catalogue page itself) and
  // growth/live (a phone app, not a desk tool).
  var TOOLS = [
    { id: "catalogue",  label: "Catalogue",  path: "catalogue/",         gated: true,  data: "data/meta.json",
      blurb: "Every piece Vital City has published, searchable by author, topic, issue and date, with readership and contributor contacts." },
    // Three views of one subject: the monthly dashboard here, signups by day
    // (signups/, drawn from the same file's daily series), and the Vital City
    // analytics Claude dashboard (daily data from vc_dashboard_build.py, plus
    // the seven weekly measures from the key-indicators Google Sheet, which
    // kpi_weekly.py writes every Monday).
    { id: "growth",     label: "Growth",     path: "growth/",            gated: true,  data: "growth/data.enc",
      blurb: "The newsletter list, signups, sends, site traffic and giving, with the ten key indicators and the weekly report.",
      views: [
        { id: "growth", label: "Dashboard", path: "growth/", gated: true, data: "growth/data.enc",
          blurb: "The newsletter list, signups, sends, site traffic and giving, by month, with the ten key indicators and the weekly report." },
        { id: "signups", label: "Signups by day", path: "signups/", gated: true, data: "growth/data.enc",
          blurb: "Newsletter signups and unsubscribes day by day, with the net for each day, one month at a time." },
        { id: "analytics", label: "Analytics", href: "https://claude.ai/artifact/2YceF8cyNHLBYWuKoSjwjy", gated: false, static: true,
          blurb: "Headline numbers updated through the day, with signups, newsletters, site traffic, giving, the app and the seven weekly key indicators. A Claude dashboard: open it signed in to claude.ai; the weekly indicators need the Google Sheets connector on." }
      ] },
    { id: "contacts",   label: "Contacts",   path: "network/",           gated: true,  data: "network/data.enc",
      blurb: "Everyone in Vital City's orbit: subscribers, contributors, press, funders and donors, searchable and exportable." },
    { id: "prospects",  label: "Prospects",  path: "prospects/",         gated: true,  data: "prospects/data.enc",
      blurb: "Foundations and individual donors worth approaching, ranked by the evidence in our own data." },
    // Two views: the reporter map, and the full list of everyone who has cited
    // Vital City (mentions/, drawn by mentions.js from the growth feed).
    { id: "press",      label: "Press",      path: "press/",             gated: true,  data: "press/data.enc",
      blurb: "Who covers New York City government, and who has cited Vital City.",
      views: [
        { id: "press", label: "Reporters", path: "press/", gated: true, data: "press/data.enc",
          blurb: "Who covers New York City government: reporters, the beats their own bylines prove, and how to reach them." },
        { id: "mentions", label: "Media mentions", path: "mentions/", gated: true, data: "growth/data.enc",
          blurb: "Every publication, government document and program that has cited Vital City, tagged by how it uses our work, on one page ready to copy." }
      ] },
    // A copy of a spreadsheet tab, encrypted by build_events.py when it changes.
    { id: "events",     label: "Events",     path: "events/",            gated: true,  data: "events/data.enc", static: true,
      blurb: "Every event Vital City has held since 2022, with format, turnout and cost, linked to its page on the website." },
    // Rebuilt weekly, not nightly, so the home page allows it eight days before calling it stale.
    // menu:false keeps it off the bar; the home page still lists it.
    { id: "influence",  label: "Influence",  menu: false,  path: "influence/",         gated: true,  data: "influence/data.enc", staleHours: 192,
      blurb: "Vital City's footprint in New York City policy (press, the official record, scholarship, Wikipedia, the web), measured against eleven peers the same way every year since 2022." },
    { id: "review",     label: "Review",     path: "review/",            gated: true,  data: "data/review.enc",
      blurb: "Quick yes-or-no lists: press mentions nobody has checked and names nobody has confirmed, most important first." },
    // Documents, not nightly datasets: "static" keeps the home page from
    // calling them stale. Both are rebuilt by build_manual.py when a source changes.
    { id: "manual",     label: "Manuals",    path: "manual/",            gated: true,
      blurb: "Plain how-to guides for staff: running the website, making the newsletter and the iPhone app.",
      views: [
        { id: "manual",            label: "Website",    path: "manual/",            gated: true, data: "manual/data.enc", static: true,
          blurb: "How the website works: arranging vitalcitynyc.org in Ghost, and what only Obox can change." },
        { id: "newsletter-manual", label: "Newsletter", path: "newsletter-manual/", gated: true, data: "newsletter-manual/data.enc", static: true,
          blurb: "How the Thursday newsletter is made: Google Docs, then Postcards, then Mailchimp." },
        { id: "app-manual",        label: "App",        path: "app-manual/",        gated: true, data: "app-manual/data.enc", static: true,
          blurb: "How the iPhone app works: where its content comes from, who can change what, how updates ship and its history." }
      ] },
    // One tab, two views: the city's calendar and the archive pieces worth
    // reposting against it. The bar shows "Calendar"; on either page the two
    // views appear beside it so you can switch without leaving the tab.
    { id: "calendar",   label: "Calendar",   gated: false,
      href: "https://vitalcity-nyc.github.io/nyc-policy-calendar/",
      blurb: "The New York City calendar and the archive pieces worth reposting against it.",
      views: [
        { id: "calendar",  label: "City calendar",   href: "https://vitalcity-nyc.github.io/nyc-policy-calendar/", gated: false,
          dataHref: "https://vitalcity-nyc.github.io/nyc-policy-calendar/data/events.json",
          blurb: "Hearings, budget dates, anniversaries, books and city life, sized by how much they matter." },
        { id: "resharing", label: "What to reshare", path: "resharing/", gated: true, data: "resharing/data.enc",
          blurb: "Which archive piece to post, and when, bound to the calendar's real dates." }
      ] }
  ];

  // The right end of each page's confidential strip says when its data was
  // built, in one wording and AP date style on every tool.
  var AP_MON = ["Jan.", "Feb.", "March", "April", "May", "June", "July", "Aug.", "Sept.", "Oct.", "Nov.", "Dec."];
  function apDate(v) {
    var d = v instanceof Date ? v : new Date(String(v || "").length === 10 ? v + "T12:00:00" : v);
    if (isNaN(d)) { return String(v || ""); }
    return AP_MON[d.getMonth()] + " " + d.getDate() + ", " + d.getFullYear();
  }
  window.vcApDate = apDate;

  // The installable app: one offline worker for the whole toolkit, registered
  // from every page. It changes nothing on screen; see sw.js.
  try {
    if ("serviceWorker" in navigator && location.protocol === "https:") {
      var swBase = (document.currentScript && document.currentScript.src || "").replace(/[^/]*$/, "");
      if (swBase) { navigator.serviceWorker.register(swBase + "sw.js", { scope: swBase }).catch(function () {}); }
    }
  } catch (e) {}
  window.vcTools = TOOLS;
  window.vcStamp = function (el, when, extra) {
    if (typeof el === "string") { el = document.querySelector(el); }
    if (!el || !when) { return; }
    el.textContent = "Updated " + apDate(when) + (extra ? " \u00b7 " + extra : "");
  };

  // Any tool can open another tool's encrypted file with the passphrase this
  // device already saved (the same {pass, exp} every gate writes). Used for
  // data/links.enc, the nightly file that joins the tools to one another:
  // the catalogue's piece page, the contact card's links, the home page's
  // Monday summary. Resolves to null, never throws, when there is no saved
  // passphrase or the file isn't published yet, so a page can simply leave
  // the joined section out.
  var kitRoot = null, opened = {};
  function savedPass() {
    try {
      var r = localStorage.getItem("vc_net_pass"); if (!r) { return null; }
      if (r.charAt(0) !== "{") { return r; }
      var o = JSON.parse(r); return (o && o.pass && o.exp > Date.now()) ? o.pass : null;
    } catch (e) { return null; }
  }
  function b64(s) { var b = atob(s), u = new Uint8Array(b.length); for (var i = 0; i < b.length; i++) { u[i] = b.charCodeAt(i); } return u; }
  window.vcOpen = function (path) {
    if (opened[path]) { return opened[path]; }
    var pass = savedPass();
    if (!pass || !window.crypto || !crypto.subtle) { return Promise.resolve(null); }
    var p = fetch((kitRoot || base()) + path, { cache: "no-cache" })
      .then(function (r) { if (!r.ok) { throw new Error(r.status); } return r.json(); })
      .then(function (blob) {
        return crypto.subtle.importKey("raw", new TextEncoder().encode(pass), "PBKDF2", false, ["deriveKey"])
          .then(function (km) {
            return crypto.subtle.deriveKey({ name: "PBKDF2", salt: b64(blob.salt), iterations: blob.iters, hash: "SHA-256" },
              km, { name: "AES-GCM", length: 256 }, false, ["decrypt"]);
          })
          .then(function (key) { return crypto.subtle.decrypt({ name: "AES-GCM", iv: b64(blob.iv) }, key, b64(blob.ct)); })
          .then(function (buf) { return unzip(blob, buf); })
          .then(function (buf) { return JSON.parse(new TextDecoder().decode(buf)); });
      })
      .catch(function () { delete opened[path]; return null; });
    opened[path] = p;
    return p;
  };
  window.vcLinks = function () { return window.vcOpen("data/links.enc"); };

  // Bigger files are zipped before they are sealed and say so with "gz".
  function unzip(blob, buf) {
    if (!blob.gz) { return Promise.resolve(buf); }
    return new Response(new Blob([buf]).stream().pipeThrough(new DecompressionStream("gzip"))).arrayBuffer();
  }

  // ----- Saving, for every page that lets staff change something ----------
  // Edits go to a Google Sheet through one small script, one row per key. The
  // script answers {"ok":true} or {"error":"..."}, and this reads the answer:
  // an edit stays in this device's outbox until the sheet says it has it, the
  // corner of the page says which it is, and anything left over is sent again
  // the next time a toolkit page opens. (Until Dec. 2026 the answer was
  // ignored, and for three weeks that autumn nothing was being saved.)
  var STORE = "https://script.google.com/macros/s/AKfycbw-lsFo3rHWZX3BnL0mEOo1kgRGqcsznH8WC3e5bcEu95zuwMG7NSCYpazP2Z4z7w3hPQ/exec";
  var OUTBOX = "vc_outbox", line = Promise.resolve();
  function outbox() { try { return JSON.parse(localStorage.getItem(OUTBOX) || "{}"); } catch (e) { return {}; } }
  function setOutbox(o) { try { localStorage.setItem(OUTBOX, JSON.stringify(o)); } catch (e) {} }
  function say(kind, text, retry) {
    var el = document.getElementById("vcSaveNote");
    if (!el) {
      el = document.createElement("div"); el.id = "vcSaveNote"; el.className = "vcx-save"; el.setAttribute("role", "status");
      document.body.appendChild(el);
    }
    el.className = "vcx-save on " + kind; el.textContent = text;
    if (retry) {
      var b = document.createElement("button"); b.type = "button"; b.textContent = "Try again";
      b.addEventListener("click", flush); el.appendChild(b);
    }
    clearTimeout(say.t);
    if (kind === "ok") { say.t = setTimeout(function () { el.className = "vcx-save"; }, 2600); }
  }
  function send(key) {
    var item = outbox()[key]; if (!item) { return Promise.resolve({ ok: true }); }
    var ctl = window.AbortController ? new AbortController() : null;
    var timer = ctl && setTimeout(function () { ctl.abort(); }, 25000);
    return fetch(window.vcStoreURL || STORE, { method: "POST", headers: { "Content-Type": "text/plain;charset=utf-8" }, signal: ctl ? ctl.signal : undefined,
      body: JSON.stringify({ pass: savedPass() || "", key: key, override: item.o }) })
      .then(function (r) { return r.json(); })
      .then(function (a) {
        if (!a || !a.ok) { return { ok: false, error: (a && a.error) || "no answer" }; }
        var o = outbox(); if (o[key] && o[key].at === item.at) { delete o[key]; setOutbox(o); }
        return { ok: true };
      }, function () { return { ok: false, error: "offline" }; })
      .then(function (x) { clearTimeout(timer); return x; });
  }
  function report(res) {
    var n = Object.keys(outbox()).length;
    if (res.ok && !n) { say("ok", "Saved for everyone"); return res; }
    if (res.ok) { return res; }
    var many = n === 1 ? "1 change is" : n + " changes are";
    say("bad", res.error === "auth"
      ? "Not saved: the sheet that keeps edits did not accept the passphrase. " + many + " kept on this device."
      : res.error === "offline"
        ? "Not saved: couldn\u2019t reach the sheet that keeps edits. " + many + " kept on this device."
        : "Not saved: the sheet that keeps edits answered \u201c" + res.error + "\u201d. " + many + " kept on this device.", true);
    return res;
  }
  window.vcSave = function (key, override) {
    var o = outbox(); o[key] = { o: override, at: Date.now() + Math.random() }; setOutbox(o);
    say("busy", "Saving\u2026");
    line = line.then(function () { return send(key); }).then(report);
    return line;
  };
  function flush() {
    var keys = Object.keys(outbox()); if (!keys.length || !savedPass()) { return; }
    say("busy", "Sending " + keys.length + (keys.length === 1 ? " change" : " changes") + " that hadn\u2019t been saved\u2026");
    keys.forEach(function (k, i) {
      line = line.then(function (prev) { return i && prev && !prev.ok ? prev : send(k); });   // one refusal is enough
    });
    line = line.then(report);
  }
  window.vcUnsaved = function () { return Object.keys(outbox()); };

  // ----- One search box for everything -------------------------------------
  // data/search.enc, built nightly. Fetched the first time someone searches.
  function plainText(s) { return String(s == null ? "" : s).normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/[\u2018\u2019]/g, "'"); }
  function pid(str) {                                   // the contact tool's own link id
    var h1 = 0xdeadbeef, h2 = 0x41c6ce57;
    for (var i = 0, ch; i < str.length; i++) { ch = str.charCodeAt(i); h1 = Math.imul(h1 ^ ch, 2654435761); h2 = Math.imul(h2 ^ ch, 1597334677); }
    h1 = Math.imul(h1 ^ (h1 >>> 16), 2246822507); h1 ^= Math.imul(h2 ^ (h2 >>> 13), 3266489909);
    h2 = Math.imul(h2 ^ (h2 >>> 16), 2246822507); h2 ^= Math.imul(h1 ^ (h1 >>> 13), 3266489909);
    return (4294967296 * (2097151 & h2) + (h1 >>> 0)).toString(36);
  }
  window.vcPersonURL = function (key) { return (kitRoot || "") + "network/#" + encodeURIComponent(JSON.stringify({ person: pid(key || "") })); };
  var INDEX = null;
  function makeIndex(d) {
    var rows = [], root = kitRoot, yr = function (s) { return s ? apDate(s) : ""; };
    d.people.forEach(function (p) {
      var f = p[3], bits = [];
      if (f.indexOf("u") >= 0) { bits.push("Unsubscribed"); } else if (f.indexOf("s") >= 0) { bits.push("Subscriber" + (p[7] ? " since " + p[7].slice(0, 4) : "")); }
      if (p[4]) { bits.push(p[4] + (p[4] === 1 ? " gift, $" : " gifts, $") + p[5].toLocaleString()); } else if (f.indexOf("d") >= 0) { bits.push("Donor"); }
      if (f.indexOf("a") >= 0) { bits.push(p[6] ? "Wrote " + p[6] + (p[6] === 1 ? " piece" : " pieces") : "Contributor"); }
      if (f.indexOf("p") >= 0) { bits.push("Press"); }
      rows.push({ g: "People", t: p[0] || p[1][0] || "", s: [p[2], p[1][0]].filter(Boolean).join(" \u00b7 "), m: bits.join(" \u00b7 "),
        h: plainText(p[0] + " " + p[1].join(" ") + " " + p[2]), n: plainText(p[0]), w: (f.indexOf("d") >= 0 ? 3 : 0) + (f.indexOf("a") >= 0 ? 3 : 0) + (f.indexOf("w") >= 0 ? 2 : 0) + (f.indexOf("u") >= 0 ? -3 : 0),
        u: window.vcPersonURL(p[1][0] || "name:" + (p[0] || "").toLowerCase()) });
    });
    d.pieces.forEach(function (p) { rows.push({ g: "Articles", t: p[0], s: [p[3], yr(p[2])].filter(Boolean).join(" \u00b7 "), m: "", h: plainText(p[0] + " " + p[3]), n: plainText(p[0]), w: p[2] > "2026" ? 1 : 0, u: root + "catalogue/#piece=" + encodeURIComponent(p[1]) }); });
    d.funders.forEach(function (p) { rows.push({ g: "Funders", t: p[0], s: p[2] ? "Current funder" : "Possible funder", m: "", h: plainText(p[0] + " " + p[3]), n: plainText(p[0]), w: p[2] ? 2 : 0, u: root + "prospects/#cards" }); });
    d.reporters.forEach(function (p) { rows.push({ g: "Reporters", t: p[0], s: p[2], m: p[3] ? p[3] + " stories on file" : "", h: plainText(p[0] + " " + p[2]), n: plainText(p[0]), w: 0, u: root + "press/?q=" + encodeURIComponent(p[0]) }); });
    d.cites.forEach(function (p) { rows.push({ g: "Who cited us", t: p[0], s: [p[2], yr(p[3])].filter(Boolean).join(" \u00b7 "), m: "", h: plainText(p[0] + " " + p[2]), n: plainText(p[0]), w: 0, u: p[1], x: 1 }); });
    return rows;
  }
  var GROUPS = ["People", "Articles", "Funders", "Reporters", "Who cited us"];
  function find(q) {
    var ws = plainText(q).split(/\s+/).filter(Boolean), whole = ws.join(" "), by = {}, count = {};
    INDEX.forEach(function (r) {
      for (var i = 0; i < ws.length; i++) { if (r.h.indexOf(ws[i]) < 0) { return; } }
      var s = r.w + (r.n === whole ? 100 : r.n.indexOf(whole) === 0 ? 50 : (" " + r.n).indexOf(" " + whole) >= 0 ? 30 : r.n.indexOf(whole) >= 0 ? 12 : 0);
      (by[r.g] = by[r.g] || []).push([s, r]); count[r.g] = (count[r.g] || 0) + 1;
    });
    return GROUPS.filter(function (g) { return by[g]; }).map(function (g) {
      by[g].sort(function (a, b) { return b[0] - a[0]; });
      return { g: g, n: count[g], top: by[g][0][0], rows: by[g].slice(0, g === "People" ? 8 : 5).map(function (x) { return x[1]; }) };
    }).sort(function (a, b) { return (b.top >= 30) - (a.top >= 30) || GROUPS.indexOf(a.g) - GROUPS.indexOf(b.g); });
  }
  function openSearch() {
    if (document.getElementById("vcFind")) { return; }
    var from = document.activeElement, sel = -1, links = [];
    var box = document.createElement("div"); box.id = "vcFind"; box.className = "vcx-find";
    box.innerHTML = '<div class="vcx-findbox" role="dialog" aria-modal="true" aria-label="Search the toolkit"><div class="vcx-findtop">'
      + '<input type="search" id="vcFindQ" placeholder="A person, an article, a funder, a reporter, a citation" autocomplete="off" spellcheck="false" aria-label="Search the toolkit">'
      + '<button type="button" aria-label="Close search">Close</button></div><div class="vcx-findout" id="vcFindOut" aria-live="polite"></div></div>';
    document.body.appendChild(box);
    var q = box.querySelector("input"), out = box.querySelector("#vcFindOut");
    function close() { box.remove(); document.removeEventListener("keydown", key, true); try { from && from.focus(); } catch (e) {} }
    function note(s) { out.textContent = ""; var p = document.createElement("div"); p.className = "vcx-fine"; p.textContent = s; out.appendChild(p); links = []; }
    function mark(i) { if (!links.length) { return; } sel = (i + links.length) % links.length; links.forEach(function (a, j) { a.classList.toggle("on", j === sel); }); links[sel].scrollIntoView({ block: "nearest" }); }
    function draw() {
      if (!INDEX) { return; }
      var v = q.value.trim(); sel = -1;
      if (v.length < 2) { note("Type at least two letters. Arrow keys move, Return opens."); return; }
      var gs = find(v); if (!gs.length) { note("Nothing in the toolkit matches that."); return; }
      out.textContent = ""; links = [];
      gs.forEach(function (g) {
        var h = document.createElement("div"); h.className = "vcx-findg"; h.textContent = g.g + (g.n > g.rows.length ? " \u00b7 first " + g.rows.length + " of " + g.n.toLocaleString() : ""); out.appendChild(h);
        g.rows.forEach(function (r) {
          var a = document.createElement("a"); a.href = r.u; if (r.x) { a.target = "_blank"; a.rel = "noopener"; }
          a.className = "vcx-findr";
          [["b", r.t], ["span", r.s], ["i", r.m]].forEach(function (x) { if (x[1]) { var e = document.createElement(x[0]); e.textContent = x[1]; a.appendChild(e); } });
          // a link to the page already open only changes the part after #, which pages read on load
          a.addEventListener("click", function () { var same = a.href.split("#")[0] === location.href.split("#")[0] && !r.x; setTimeout(function () { close(); if (same) { location.reload(); } }, 0); });
          out.appendChild(a); links.push(a);
        });
      });
    }
    function key(e) {
      if (e.key === "Escape") { e.preventDefault(); e.stopPropagation(); close(); }
      else if (e.key === "ArrowDown") { e.preventDefault(); mark(sel + 1); }
      else if (e.key === "ArrowUp") { e.preventDefault(); mark(sel - 1); }
      else if (e.key === "Enter" && e.target === q && links.length) { e.preventDefault(); links[Math.max(sel, 0)].click(); }
      else if (e.key === "Tab" && !box.contains(document.activeElement)) { e.preventDefault(); q.focus(); }
    }
    document.addEventListener("keydown", key, true);
    box.addEventListener("click", function (e) { if (e.target === box || e.target.tagName === "BUTTON") { close(); } });
    q.addEventListener("input", draw); q.focus();
    if (INDEX) { draw(); return; }
    note("Loading the index\u2026");
    window.vcOpen("data/search.enc").then(function (d) {
      if (!d) { note(savedPass() ? "The search index isn\u2019t available. Check your connection, then try again." : "Sign in to the toolkit first, then search."); return; }
      INDEX = makeIndex(d); draw();
    });
  }
  window.vcFind = openSearch;
  document.addEventListener("keydown", function (e) {
    var slash = e.key === "/" && !e.metaKey && !e.ctrlKey && !e.altKey, k = (e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k";
    if (!slash && !k) { return; }
    var t = e.target; if (slash && t && (/^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName) || t.isContentEditable)) { return; }
    if (!savedPass()) { return; }
    e.preventDefault(); openSearch();
  });

  function base() {
    var s = document.currentScript;
    if (!s) {
      var all = document.getElementsByTagName("script");
      for (var i = all.length - 1; i >= 0; i--) {
        if (/toolkit\.js(\?|$)/.test(all[i].src)) { s = all[i]; break; }
      }
    }
    return s ? s.src.replace(/[^/]*$/, "") : "./";
  }

  function build(current, root) {
    var nav = document.createElement("nav");
    nav.className = "vckit";
    nav.setAttribute("aria-label", "Vital City toolkit");

    var mark = document.createElement("a");
    mark.className = "vckit-mark";
    mark.href = root;
    mark.innerHTML = '<span class="vckit-vc">Vital City</span><span class="vckit-tk">toolkit</span>';
    nav.appendChild(mark);

    var list = document.createElement("div");
    list.className = "vckit-list";

    TOOLS.forEach(function (t) {
      if (t.menu === false && t.id !== current) { return; }
      var inGroup = !!(t.views && t.views.some(function (v) { return v.id === current; }));
      var here = t.id === current || inGroup;
      var exact = t.id === current && !t.views;          // the tab is this very page
      var a = document.createElement(exact ? "span" : "a");
      a.className = "vckit-link" + (here ? " here" : "");
      if (!exact) { a.href = t.href || (root + t.path); }
      if (here) { a.setAttribute("aria-current", "page"); }
      // Six of the eight tools are gated, so a dot on each said almost nothing
      // and put a row of specks across the bar. The tooltip still says it.
      a.title = t.blurb + (t.gated ? " Passphrase required." : "");
      a.appendChild(document.createTextNode(t.label));
      list.appendChild(a);
      if (inGroup) {
        var sub = document.createElement("span");
        sub.className = "vckit-views";
        t.views.forEach(function (v) {
          var on = v.id === current;
          var b = document.createElement(on ? "span" : "a");
          b.className = "vckit-view" + (on ? " on" : "");
          if (!on) { b.href = v.href || (root + v.path); }
          b.title = v.blurb + (v.gated ? " Passphrase required." : "");
          b.appendChild(document.createTextNode(v.label));
          sub.appendChild(b);
        });
        list.appendChild(sub);
      }
    });

    nav.appendChild(list);

    var find = document.createElement("button");
    find.type = "button"; find.className = "vckit-find"; find.title = "Search people, articles, funders, reporters and citations. Press / from any page.";
    find.innerHTML = '<span>Search everything</span><kbd>/</kbd>';
    find.addEventListener("click", openSearch);
    nav.appendChild(find);

    // Page utilities (how it works, print, theme, lock) ride at the right end
    // of the same bar. They used to float over the title as a second row of
    // links; one bar carries navigation left, page controls right.
    var utils = document.querySelector(".mastlinks");
    if (utils) { utils.classList.add("vckit-utils"); nav.appendChild(utils); }

    return nav;
  }

  function mount() {
    var script = document.querySelector('script[data-tool]');
    var current = script ? script.getAttribute("data-tool") : "";
    var nav = build(current, base());
    var slot = document.querySelector("[data-toolkit-nav]");
    if (slot) { slot.appendChild(nav); }
    else { document.body.insertBefore(nav, document.body.firstChild); }
    setTimeout(flush, 1500);      // anything an earlier visit couldn't save
  }

  kitRoot = base();   // while this script is still the current one

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", mount);
  } else {
    mount();
  }
})();
