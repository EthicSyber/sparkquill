/*
 * The Academy code runner (runner.html). A classic script, not a module: this page
 * runs in a sandboxed frame with an opaque origin, where module scripts would need CORS.
 *
 * The lesson page posts { sq: 'run', id, kind: 'js' | 'html', code }. The code runs in a
 * nested srcdoc frame (sandbox="allow-scripts allow-modals allow-forms", no same-origin),
 * which inherits this page's CSP: inline code allowed, no network. A small bridge in that
 * frame sends console output, errors and the page height back here, and this page
 * forwards them to the lesson page as { sq: 'out' | 'height', id, … }.
 */
(function () {
  'use strict';

  let inner = null;
  let runId = null;

  const BRIDGE = [
    '(function () {',
    '  var send = function (msg) { parent.postMessage(msg, "*"); };',
    '  function fmt(v, depth) {',
    '    depth = depth || 0;',
    '    if (typeof v === "string") return depth ? JSON.stringify(v) : v;',
    '    if (v === undefined) return "undefined";',
    '    if (typeof v === "function") return "\u0192 " + (v.name || "anonymous") + "()";',
    '    if (typeof v === "bigint") return String(v) + "n";',
    '    if (typeof v === "symbol") return String(v);',
    '    if (v instanceof Error) return v.name + ": " + v.message;',
    '    if (v instanceof Map) return "Map(" + v.size + ") {" + Array.from(v).map(function (e) { return fmt(e[0], 1) + " => " + fmt(e[1], 1); }).join(", ") + "}";',
    '    if (v instanceof Set) return "Set(" + v.size + ") {" + Array.from(v).map(function (x) { return fmt(x, 1); }).join(", ") + "}";',
    '    if (typeof v === "object" && v !== null && depth < 3) {',
    '      if (Array.isArray(v)) return "[" + v.map(function (x) { return fmt(x, depth + 1); }).join(", ") + "]";',
    '      if (typeof Element !== "undefined" && v instanceof Element) return "<" + v.tagName.toLowerCase() + ">";',
    '      var name = v.constructor && v.constructor.name !== "Object" ? v.constructor.name + " " : "";',
    '      var entries = Object.entries(v);',
    '      if (!entries.length) return name + "{}";',
    '      return name + "{ " + entries.map(function (e) { return e[0] + ": " + fmt(e[1], depth + 1); }).join(", ") + " }";',
    '    }',
    '    return String(v);',
    '  }',
    '  ["log", "info", "warn", "error", "debug"].forEach(function (level) {',
    '    var original = console[level];',
    '    console[level] = function () {',
    '      var args = Array.prototype.slice.call(arguments);',
    '      send({ sq: "out", level: level, text: args.map(function (a) { return fmt(a); }).join(" ") });',
    '      original.apply(console, args);',
    '    };',
    '  });',
    '  console.table = function (data) { send({ sq: "out", level: "log", text: fmt(data) }); };',
    '  window.addEventListener("error", function (e) { send({ sq: "out", level: "error", text: "Uncaught " + (e.error ? e.error.name + ": " + e.error.message : e.message) }); });',
    '  window.addEventListener("unhandledrejection", function (e) { send({ sq: "out", level: "error", text: "Uncaught (in promise) " + fmt(e.reason) }); });',
    '  var report = function () { send({ sq: "height", height: Math.ceil(document.documentElement.getBoundingClientRect().height) }); };',
    '  window.addEventListener("load", function () {',
    '    report();',
    '    setTimeout(report, 300);',
    '    if (typeof ResizeObserver !== "undefined") new ResizeObserver(report).observe(document.documentElement);',
    '    send({ sq: "done" });',
    '  });',
    '  window.addEventListener("resize", report);',
    // A srcdoc page has no address of its own, so a link would load the site itself in the preview, and the CSP blocks that.
    '  window.addEventListener("click", function (e) {',
    '    var link = !e.defaultPrevented && e.target instanceof Element ? e.target.closest("a[href]") : null;',
    '    if (!link) return;',
    '    e.preventDefault();',
    '    var href = link.getAttribute("href");',
    '    if (href === "#") window.scrollTo(0, 0);',
    '    else if (href.charAt(0) === "#") location.hash = href;',
    '    else send({ sq: "out", level: "info", text: "This link goes to " + href + ". The preview has only this one page." });',
    '  });',
    '})();',
  ].join('\n');

  function bridgeTag() {
    return '<script>' + BRIDGE + '</script>';
  }

  // The doctype has to stay first, or the browser shows the page in quirks mode.
  function withBridge(code) {
    const doctype = /^\s*<!doctype[^>]*>/i.exec(code);
    const start = doctype ? doctype[0].length : 0;
    return code.slice(0, start) + bridgeTag() + code.slice(start);
  }

  function run(kind, code) {
    if (inner) inner.remove();
    inner = document.createElement('iframe');
    inner.setAttribute('sandbox', 'allow-scripts allow-modals allow-forms');
    inner.setAttribute('title', kind === 'html' ? 'Preview' : 'Code');
    inner.style.border = '0';
    inner.style.width = '100%';
    inner.style.height = '100%';
    inner.style.display = 'block';
    inner.style.background = '#fff';
    const safe = String(code).replace(/<\/script/gi, '<\\/script');
    inner.srcdoc =
      kind === 'html'
        ? withBridge(String(code))
        : '<!doctype html><html><head><meta charset="utf-8"></head><body>' + bridgeTag() + '<script>\n' + safe + '\n</script></body></html>';
    document.body.appendChild(inner);
  }

  window.addEventListener('message', function (e) {
    const data = e.data;
    if (!data || typeof data !== 'object' || typeof data.sq !== 'string') return;
    if (e.source === window.parent && data.sq === 'run') {
      if ((data.kind !== 'js' && data.kind !== 'html') || typeof data.code !== 'string' || data.code.length > 100000) return;
      runId = data.id;
      run(data.kind, data.code);
      return;
    }
    if (inner && e.source === inner.contentWindow && runId !== null) {
      const out = { sq: data.sq, id: runId };
      if (data.sq === 'out') {
        out.level = ['log', 'info', 'warn', 'error', 'debug'].indexOf(data.level) >= 0 ? data.level : 'log';
        out.text = String(data.text).slice(0, 10000);
      } else if (data.sq === 'height') {
        out.height = Number(data.height) || 0;
      } else if (data.sq !== 'done') {
        return;
      }
      window.parent.postMessage(out, '*');
    }
  });

  document.addEventListener('DOMContentLoaded', function () {
    document.documentElement.style.height = '100%';
    document.body.style.margin = '0';
    document.body.style.height = '100%';
    window.parent.postMessage({ sq: 'ready' }, '*');
  });
})();
