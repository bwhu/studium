(function (root) {
  "use strict";

  const STORAGE_KEY = "studium.prefs";

  const OPTIONS = {
    reading: ["compact", "normal", "roomy"],
    motion: ["system", "reduced"],
    trace: ["expanded", "folded", "hidden"],
    sendKey: ["enter", "ctrl-enter"],
  };

  const DEFAULTS = {
    reading: "normal",
    motion: "system",
    trace: "expanded",
    sendKey: "enter",
  };

  function normalize(raw) {
    const source = raw && typeof raw === "object" ? raw : {};
    const out = {};
    for (const [key, allowed] of Object.entries(OPTIONS)) {
      out[key] = allowed.includes(source[key]) ? source[key] : DEFAULTS[key];
    }
    return out;
  }

  function read() {
    let raw = null;
    try {
      raw = JSON.parse(localStorage.getItem(STORAGE_KEY) || "null");
    } catch {
      raw = null;
    }
    return normalize(raw);
  }

  function apply(prefs) {
    const html = document.documentElement;
    for (const key of Object.keys(OPTIONS)) html.dataset[key] = prefs[key];
    return prefs;
  }

  let current = normalize(null);

  function boot() {
    current = read();
    apply(current);
    return current;
  }

  function update(patch) {
    current = normalize({ ...current, ...patch });
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(current));
    } catch {
      // 隐私模式下写入可能被拒绝，当前会话内仍然生效
    }
    apply(current);
    return { ...current };
  }

  root.StudiumPrefs = {
    STORAGE_KEY,
    OPTIONS,
    DEFAULTS,
    normalize,
    read,
    update,
    boot,
    get current() {
      return { ...current };
    },
  };

  if (typeof document !== "undefined") boot();
})(typeof globalThis !== "undefined" ? globalThis : this);
