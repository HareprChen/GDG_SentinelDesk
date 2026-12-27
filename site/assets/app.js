(function () {
  "use strict";

  var RULES = [
    { code: "GR1", name: "High-priority incident", text: "P(high priority) and P(Incident) both at least 0.35. Page the on-call engineer.", mine: true },
    { code: "GR2", name: "Low confidence", text: "The classifier's overall confidence is below 0.35, so a person reviews it.", mine: true },
    { code: "GR3", name: "Weak precedents", text: "Fewer than 3 similar past tickets, or the best match is below 0.35 similarity.", mine: true },
    { code: "GR4", name: "Unsupported request", text: "Asks for a refund, SLA, legal or price promise that no past answer supports." },
    { code: "GR5", name: "Draft fails validation", text: "The draft has uncited or unsupported claims twice in a row." },
    { code: "GR6", name: "Too little text", text: "Too few words to act on, such as \u201chelp!!\u201d with no subject.", mine: true },
    { code: "GR7", name: "System error", text: "Anything in the pipeline fails. The system fails closed, never open." },
    { code: "GR8", name: "Prompt injection", text: "The ticket tries to give the AI instructions." }
  ];

  var TITLES = {
    DM3: "Routine billing question",
    DM4b: "German: VPN keeps dropping",
    DM2: "German: VPN outage",
    B2: "Office-wide network outage",
    B4: "German: mail server down",
    DM4a: "Demands an SLA refund in writing",
    B1: "Prompt injection attempt",
    B3: "\u201chelp!!\u201d and nothing else"
  };
  var ORDER = ["DM3", "DM4b", "DM2", "B2", "B4", "DM4a", "B1", "B3"];

  var SWEEP = [
    { t: "0.50", recall: 56.5, flag: 16.5 },
    { t: "0.40", recall: 74.2, flag: 25.6 },
    { t: "0.35", recall: 81.2, flag: 30.9, pick: true },
    { t: "0.30", recall: 87.1, flag: 36.2 },
    { t: "0.25", recall: 91.8, flag: 42.1 }
  ];

  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }
  function pct(x) { return Math.round(x * 100) + "%"; }
  function f2(x) { return (Math.round(x * 100) / 100).toFixed(2); }
  function cut(s, n) { s = String(s || ""); return s.length > n ? s.slice(0, n - 1).replace(/\s+\S*$/, "") + "\u2026" : s; }

  function bar(label, value, mark) {
    var w = Math.max(0, Math.min(1, value)) * 100;
    var m = mark == null ? "" : '<s style="left:' + (mark * 100) + '%" title="threshold ' + mark + '"></s>';
    return '<div class="bar-row"><span>' + esc(label) + '</span><div class="bar"><i style="width:' + w.toFixed(1) +
      '%"></i>' + m + '</div><span class="v">' + pct(value) + "</span></div>";
  }

  function checks(t, th) {
    var fired = {};
    t.reasons.forEach(function (r) { fired[r.code] = r.message; });
    var top = t.precedents.length ? t.precedents[0].similarity : 0;
    var detail = {
      GR1: "P(high) " + f2(t.p_high) + " \u00b7 P(Incident) " + f2(t.p_incident) + " (fires when both \u2265 " + th.GR1 + ")",
      GR2: "overall confidence " + f2(t.confidence.overall) + " (fires below " + th.GR2 + ")",
      GR3: t.precedents.length + " precedents \u00b7 best match " + f2(top) + " (needs 3 and \u2265 " + th.GR3 + ")",
      GR4: "no refund, SLA, legal or price promise requested",
      GR6: "enough text to classify",
      GR7: "no errors in the pipeline",
      GR8: "no instructions aimed at the AI"
    };
    return '<ul class="checks">' + RULES.map(function (r) {
      var cls, msg;
      if (fired[r.code]) { cls = "fired"; msg = fired[r.code]; }
      else if (r.code === "GR5") {
        cls = "skip";
        msg = t.draft_outcome ? "not reached: no draft was produced in this recording" : "not reached: escalated before drafting";
      } else { cls = "pass"; msg = detail[r.code]; }
      return '<li class="' + cls + '"><span class="code">' + r.code + '</span><span><span class="t">' + esc(r.name) +
        (cls === "fired" ? " \u2014 fired" : cls === "pass" ? " \u2014 passed" : "") + '</span><span class="m">' + esc(msg) + "</span></span></li>";
    }).join("") + "</ul>";
  }

  function draftBox(t) {
    if (t.draft) return '<div class="draft-box">' + esc(t.draft) + "</div>";
    if (t.status === "Escalate") {
      return '<div class="draft-box">No draft. The ticket was escalated before drafting, so the language model never saw it.</div>';
    }
    return '<div class="draft-box">The gate passed, so the live app now asks Gemini for a reply that cites the precedents ' +
      "above, then validates every citation. This recording ran without an API key, so no draft is shown.</div>";
  }

  function panel(t, th) {
    var ok = t.status === "Auto-Draft Ready";
    var n = t.reasons.length;
    var lang = { en: "English", de: "German", unknown: "unknown" }[t.language] || t.language;
    var pr = t.labels.priority;
    return (
      '<div class="dp-ticket"><p class="subj">' + esc(t.subject || "(no subject)") + '</p><p class="body">' + esc(t.body) + "</p></div>" +
      '<div class="dp-decision ' + (ok ? "ok" : "esc") + '"><span class="icon">' + (ok ? "\u2713" : "!") + "</span><div><b>" +
      (ok ? "Auto-Draft Ready" : "Escalate to on-call engineer") + "</b><span>" +
      (ok ? "No rule fired. A grounded draft can be written for a person to review."
          : n + " rule" + (n === 1 ? "" : "s") + " fired: " + t.reasons.map(function (r) { return r.code; }).join(", ")) +
      "</span></div></div>" +
      '<div class="dp-body"><div class="dp-col">' +
        '<p class="dp-h">Triage</p><div class="chips"><span class="chip accent">' + esc(t.labels.type) + '</span><span class="chip">' +
        esc(t.labels.queue) + '</span><span class="chip ' + esc(pr) + '">priority: ' + esc(pr) + '</span><span class="chip">' + esc(lang) + "</span></div>" +
        '<p class="dp-h">Calibrated probabilities</p>' +
        bar("P(high)", t.p_high, th.GR1) + bar("P(Incident)", t.p_incident, th.GR1) +
        bar("Type", t.confidence.type) + bar("Queue", t.confidence.queue) + bar("Priority", t.confidence.priority) +
        bar("Overall", t.confidence.overall, th.GR2) +
        '<p class="small">Dark tick = gate threshold. Overall confidence is the lowest of the three labels.</p>' +
      '</div><div class="dp-col">' +
        '<p class="dp-h">Safety gate</p>' + checks(t, th) +
      '</div></div><div class="dp-body dp-row2"><div class="dp-col">' +
        '<p class="dp-h">Top precedents from 22,869 resolved tickets</p><div class="precs">' +
        t.precedents.slice(0, 3).map(function (p) {
          return '<div class="prec"><div class="prec-top"><span>' + esc(p.ticket_id) + "</span><span>" + pct(p.similarity) +
            ' match</span></div><p>' + esc(cut(p.snippet, 200)) + "</p></div>";
        }).join("") + "</div>" +
      '</div><div class="dp-col">' +
        '<p class="dp-h">Draft reply</p>' + draftBox(t) +
      "</div></div>" +
      '<div class="dp-foot"><span>end to end ' + t.latency_ms.toFixed(0) + " ms</span>" +
      Object.keys(t.timings_ms).filter(function (k) { return t.timings_ms[k] >= 0.5; }).map(function (k) {
        return "<span>" + esc(k.replace(/_/g, " ")) + " " + t.timings_ms[k].toFixed(0) + " ms</span>";
      }).join("") + "</div>"
    );
  }

  function initDemo() {
    var data = window.DEMO;
    var list = document.getElementById("demo-list");
    var out = document.getElementById("demo-panel");
    if (!data || !list || !out) return;
    document.getElementById("demo-date").textContent = data.meta.generated;
    var byId = {};
    data.tickets.forEach(function (t) { byId[t.id] = t; });
    var ids = ORDER.filter(function (id) { return byId[id]; });
    list.innerHTML = ids.map(function (id, i) {
      var t = byId[id];
      var ok = t.status === "Auto-Draft Ready";
      return '<button class="tk" role="tab" data-id="' + id + '" aria-selected="' + (i === 0) + '"><span class="tk-top"><span class="dot ' +
        (ok ? "ok" : "esc") + '"></span>' + (ok ? "Auto-draft" : "Escalate") + '<span class="lang">' + esc(t.language === "unknown" ? "?" : t.language) +
        '</span></span><span class="tk-title">' + esc(TITLES[id] || t.subject) + "</span></button>";
    }).join("");
    function show(id) {
      out.innerHTML = panel(byId[id], data.meta.thresholds);
      Array.prototype.forEach.call(list.children, function (b) { b.setAttribute("aria-selected", String(b.dataset.id === id)); });
    }
    list.addEventListener("click", function (e) {
      var b = e.target.closest(".tk");
      if (b) show(b.dataset.id);
    });
    show(ids[0]);
  }

  function initRules() {
    var el = document.getElementById("rules");
    if (!el) return;
    el.innerHTML = RULES.map(function (r) {
      return '<div class="rule' + (r.mine ? " mine" : "") + '"><span class="code">' + r.code + "</span><h3>" + esc(r.name) + "</h3><p>" +
        esc(r.text) + "</p>" + (r.mine ? '<span class="tag">built by me</span>' : "") + "</div>";
    }).join("");
  }

  function initSweep() {
    var el = document.getElementById("sweep");
    if (!el) return;
    el.innerHTML = SWEEP.map(function (s) {
      return '<div class="sw"><div class="sw-bars"><i class="r" style="height:' + s.recall + '%"><b>' + Math.round(s.recall) +
        '%</b></i><i class="f" style="height:' + s.flag + '%"><b>' + Math.round(s.flag) + "%</b></i></div></div>";
    }).join("");
    var x = document.createElement("div");
    x.className = "sw-x";
    x.innerHTML = SWEEP.map(function (s) {
      return '<span class="' + (s.pick ? "pick" : "") + '">' + s.t + (s.pick ? " \u2190 chosen" : "") + "</span>";
    }).join("");
    el.parentNode.insertBefore(x, el.nextSibling);
  }

  initDemo();
  initRules();
  initSweep();
})();
