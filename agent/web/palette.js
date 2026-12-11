(function (root) {
  "use strict";

  function parseHex(hex) {
    const text = hex.slice(1);
    const full = text.length === 3 ? text.split("").map((c) => c + c).join("") : text;
    return {
      r: Number.parseInt(full.slice(0, 2), 16),
      g: Number.parseInt(full.slice(2, 4), 16),
      b: Number.parseInt(full.slice(4, 6), 16),
    };
  }

  function channel(value) {
    return Math.max(0, Math.min(255, Math.round(value))).toString(16).padStart(2, "0");
  }

  function mix(a, b, t) {
    const left = parseHex(a);
    const right = parseHex(b);
    return `#${channel(left.r + (right.r - left.r) * t)}${channel(left.g + (right.g - left.g) * t)}${channel(left.b + (right.b - left.b) * t)}`;
  }

  function alpha(hex, value) {
    const base = parseHex(hex);
    return `#${channel(base.r)}${channel(base.g)}${channel(base.b)}${channel(value * 255)}`;
  }

  function luminance(hex) {
    const { r, g, b } = parseHex(hex);
    const linear = (value) => {
      const scaled = value / 255;
      return scaled <= 0.03928 ? scaled / 12.92 : ((scaled + 0.055) / 1.055) ** 2.4;
    };
    return 0.2126 * linear(r) + 0.7152 * linear(g) + 0.0722 * linear(b);
  }

  function contrast(a, b) {
    const first = luminance(a);
    const second = luminance(b);
    return (Math.max(first, second) + 0.05) / (Math.min(first, second) + 0.05);
  }

  const DEFAULT_BAND = { text: [9, 15], secondary: [5, 9.5], tertiary: 3.5, code: 6, accent: 3 };

  const PALETTES = [
    {
      id: "default",
      name: "默认",
      note: "纯黑白灰，不带冷暖偏向，界面只用明度分层",
      paper: false,
      band: DEFAULT_BAND,
      light: {
        s0: "#ffffff", s1: "#fafafa", s2: "#f1f1f1", s3: "#e7e7e7", sidebar: "#f6f6f6",
        text: "#2b2b2b", dim: "#555555", faint: "#767676", accent: "#1a1a1a", link: "#444444",
        code: "#f0f0f0", add: "#2b2b2b", del: "#1a1a1a", warn: "#666666",
      },
      dark: {
        s0: "#121212", s1: "#191919", s2: "#202020", s3: "#2a2a2a", sidebar: "#161616",
        text: "#e0e0e0", dim: "#a4a4a4", faint: "#777777", accent: "#ededed", link: "#c4c4c4",
        code: "#0b0b0b", add: "#e0e0e0", del: "#ffffff", warn: "#9c9c9c",
      },
    },
    {
      id: "paper",
      name: "纸白",
      note: "偏暖纸白，黄调明确，接近旧书书页，叠一层纸纹",
      paper: true,
      band: DEFAULT_BAND,
      light: {
        s0: "#f8f2e4", s1: "#fdf8ed", s2: "#f1ead9", s3: "#e8e0ca", sidebar: "#f4eedd",
        text: "#3a3528", dim: "#66604c", faint: "#7d7660", accent: "#6b6452", link: "#4e5a60",
        code: "#efe7d5", add: "#506c4b", del: "#905550", warn: "#8a6a2f",
      },
      dark: {
        s0: "#211d15", s1: "#29251a", s2: "#332d20", s3: "#3e3728", sidebar: "#252117",
        text: "#e6e4dd", dim: "#b7b2a4", faint: "#a09a8b", accent: "#b0a996", link: "#aab5bb",
        code: "#1a1811", add: "#97b592", del: "#bf8c88", warn: "#dabb81",
      },
    },
    {
      id: "warm-ink",
      name: "暖墨",
      note: "偏暖纸墨，深色端压暗，界面不出现纯白",
      paper: false,
      band: DEFAULT_BAND,
      light: {
        s0: "#f4efe6", s1: "#faf6ef", s2: "#ebe4d7", s3: "#e3dbc9", sidebar: "#f0eade",
        text: "#322f29", dim: "#66604c", faint: "#7d7660", accent: "#96652c", link: "#4a5a63",
        code: "#ece5d6", add: "#4f6b4a", del: "#8f534d", warn: "#8a6a2f",
      },
      dark: {
        s0: "#211c15", s1: "#29241a", s2: "#322c21", s3: "#3e3628", sidebar: "#252018",
        text: "#e6e3dd", dim: "#b7b1a4", faint: "#9f988c", accent: "#d3a773", link: "#a7b6be",
        code: "#1a1711", add: "#97b592", del: "#c08c86", warn: "#dabb81",
      },
    },
    {
      id: "fog-pine",
      name: "雾松",
      note: "灰绿底，低饱和，正文带一点绿",
      paper: false,
      band: DEFAULT_BAND,
      light: {
        s0: "#eef0e9", s1: "#f4f6f0", s2: "#e6e9e1", s3: "#dde1d7", sidebar: "#eaede5",
        text: "#2b322b", dim: "#5e675c", faint: "#78816f", accent: "#537553", link: "#44615a",
        code: "#e4e8dd", add: "#466b4a", del: "#8a5b53", warn: "#7d6a34",
      },
      dark: {
        s0: "#1c1e18", s1: "#23251e", s2: "#2b2e25", s3: "#35382e", sidebar: "#1f211b",
        text: "#dee5de", dim: "#a6b5a6", faint: "#8e9c8e", accent: "#93b493", link: "#a4c1ba",
        code: "#171813", add: "#8fb793", del: "#bb928b", warn: "#d2bf88",
      },
    },
    {
      id: "clay",
      name: "豆沙",
      note: "暖红褐底，接近陶土",
      paper: false,
      band: DEFAULT_BAND,
      light: {
        s0: "#f5eeea", s1: "#fbf5f2", s2: "#ece3de", s3: "#e3d7d1", sidebar: "#f1e9e5",
        text: "#342b27", dim: "#6d6059", faint: "#877a72", accent: "#9c5f4c", link: "#4f5f66",
        code: "#ede3dd", add: "#4f6b4a", del: "#93514a", warn: "#93602c",
      },
      dark: {
        s0: "#201916", s1: "#28201b", s2: "#322721", s3: "#3d3029", sidebar: "#241c18",
        text: "#e6e0dd", dim: "#b7aaa4", faint: "#a0918b", accent: "#c49282", link: "#a8b6bd",
        code: "#1a1511", add: "#97b592", del: "#c38983", warn: "#daae81",
      },
    },
    {
      id: "celadon",
      name: "青瓷",
      note: "极浅青绿底，冷暖平衡",
      paper: false,
      band: DEFAULT_BAND,
      light: {
        s0: "#eef1ef", s1: "#f4f7f5", s2: "#e5eae7", s3: "#dce2de", sidebar: "#eaeeeb",
        text: "#29322f", dim: "#5c6663", faint: "#77817d", accent: "#467672", link: "#3f6663",
        code: "#e3e8e5", add: "#466b52", del: "#8c5450", warn: "#7c6a35",
      },
      dark: {
        s0: "#191c1a", s1: "#202321", s2: "#272c29", s3: "#303632", sidebar: "#1c201e",
        text: "#dde6e3", dim: "#a4b7b1", faint: "#8c9f98", accent: "#8bbcb8", link: "#a0c5c3",
        code: "#151715", add: "#8fb79c", del: "#bd8c89", warn: "#d1bf89",
      },
    },
    {
      id: "sky",
      name: "天青",
      note: "淡蓝底，冷色但不刺眼",
      paper: false,
      band: DEFAULT_BAND,
      light: {
        s0: "#eaf1f7", s1: "#f2f7fb", s2: "#e1eaf2", s3: "#d7e2ec", sidebar: "#e6eef5",
        text: "#2b3540", dim: "#5b6673", faint: "#75808d", accent: "#4a7ba8", link: "#366a94",
        code: "#dfe8ef", add: "#456a52", del: "#8b5450", warn: "#7b6a35",
      },
      dark: {
        s0: "#151b21", s1: "#1a2229", s2: "#202a33", s3: "#28343e", sidebar: "#171f25",
        text: "#dde1e6", dim: "#a4adb7", faint: "#8b95a0", accent: "#7ea5c9", link: "#90b6d5",
        code: "#11161a", add: "#8fb89d", del: "#bd8d89", warn: "#d1c08a",
      },
    },
  ];

  function schemeOf(s, isDark) {
    const hover = isDark ? 0.05 : 0.045;
    const active = isDark ? 0.09 : 0.08;
    const cream = mix(s.text, "#ffffff", 0.12);
    const done = parseHex(s.add);
    const isNeutral = Math.max(done.r, done.g, done.b) - Math.min(done.r, done.g, done.b) < 4;
    const doneColor = isNeutral ? s.text : isDark ? s.add : mix(s.add, s.s0, 0.1);
    return {
      "--bg": s.s0,
      "--panel": s.s1,
      "--panel-2": s.s2,
      "--panel-3": s.s3,
      "--sidebar": s.sidebar,
      "--code-bg": s.code,
      "--text": s.text,
      "--muted": s.dim,
      "--faint": s.faint,
      "--accent": s.accent,
      "--accent-soft": mix(s.s1, s.accent, isDark ? 0.16 : 0.12),
      "--accent-line": alpha(s.accent, isDark ? 0.38 : 0.32),
      "--link": s.link,
      "--line": alpha(s.text, isDark ? 0.10 : 0.09),
      "--line-strong": alpha(s.text, isDark ? 0.20 : 0.14),
      "--hover": mix(s.s0, s.text, hover),
      "--active": mix(s.s0, s.text, active),
      "--ok": s.add,
      "--mastery-done": doneColor,
      "--warn": s.warn,
      "--bad": s.del,
      "--danger-bg": mix(s.s1, s.del, isDark ? 0.11 : 0.09),
      "--danger-line": alpha(s.del, 0.42),
      "--danger-text": isDark ? mix(s.del, "#ffffff", 0.45) : mix(s.del, s.text, 0.3),
      "--user-bg": mix(s.s0, s.accent, isDark ? 0.14 : 0.10),
      "--user-line": alpha(s.accent, isDark ? 0.30 : 0.24),
      "--btn-fill": isDark ? cream : s.text,
      "--btn-text": s.s0,
      "--focus": alpha(s.link, 0.62),
      "--scroll": alpha(s.text, isDark ? 0.16 : 0.14),
      "--scroll-hover": alpha(s.text, isDark ? 0.26 : 0.22),
      "--shadow": isDark ? alpha("#000000", 0.45) : alpha(s.text, 0.16),
      "--overlay": isDark ? alpha(s.s0, 0.72) : alpha(s.s0, 0.66),
    };
  }

  const STORAGE = { appearance: "studium.appearance", palette: "studium.palette" };
  const APPEARANCES = ["system", "light", "dark"];
  const DEFAULT_PALETTE = "paper";

  const PAPER_FIBER = `url("data:image/svg+xml,${encodeURIComponent(
    '<svg xmlns="http://www.w3.org/2000/svg" width="200" height="200">' +
      '<filter id="f">' +
      '<feTurbulence type="fractalNoise" baseFrequency="0.06 0.19" numOctaves="4" seed="7" stitchTiles="stitch"/>' +
      '<feColorMatrix type="saturate" values="0"/>' +
      '<feComponentTransfer><feFuncA type="linear" slope="0.38" intercept="0"/></feComponentTransfer>' +
      "</filter>" +
      '<rect width="200" height="200" filter="url(#f)"/>' +
      "</svg>",
  )}")`;

  const PAPER_GRAIN = `url("data:image/svg+xml,${encodeURIComponent(
    '<svg xmlns="http://www.w3.org/2000/svg" width="160" height="160">' +
      '<filter id="n"><feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="3" stitchTiles="stitch"/>' +
      '<feColorMatrix type="saturate" values="0"/></filter>' +
      '<rect width="160" height="160" filter="url(#n)" opacity="0.6"/>' +
      "</svg>",
  )}")`;

  function paletteById(id) {
    return PALETTES.find((item) => item.id === id) || PALETTES.find((item) => item.id === DEFAULT_PALETTE);
  }

  function systemIsDark() {
    return window.matchMedia("(prefers-color-scheme: dark)").matches;
  }

  function resolveAppearance(preference) {
    if (preference === "light" || preference === "dark") return preference;
    return systemIsDark() ? "dark" : "light";
  }

  function readStored(key) {
    try {
      return localStorage.getItem(key);
    } catch {
      return null;
    }
  }

  function writeStored(key, value) {
    try {
      localStorage.setItem(key, value);
    } catch {
      // 隐私模式或存储被禁用时写入会被拒绝，本次会话内仍然生效
    }
  }

  function readPreference() {
    const stored = readStored(STORAGE.appearance);
    return APPEARANCES.includes(stored) ? stored : "system";
  }

  function readPaletteId() {
    const stored = readStored(STORAGE.palette);
    return PALETTES.some((item) => item.id === stored) ? stored : DEFAULT_PALETTE;
  }

  let current = { preference: "system", paletteId: DEFAULT_PALETTE };

  function paint(preference, paletteId) {
    const palette = paletteById(paletteId);
    const appearance = resolveAppearance(preference);
    const html = document.documentElement;
    const scheme = schemeOf(palette[appearance], appearance === "dark");
    for (const [key, value] of Object.entries(scheme)) html.style.setProperty(key, value);
    html.dataset.appearance = appearance;
    html.dataset.palette = palette.id;
    html.style.colorScheme = appearance;
    if (palette.paper) {
      html.style.setProperty("--paper-fiber", PAPER_FIBER);
      html.style.setProperty("--paper-grain", PAPER_GRAIN);
      html.dataset.paper = "";
    } else {
      html.removeAttribute("data-paper");
    }
    const meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.setAttribute("content", palette[appearance].s0);
  }

  function apply(preference, paletteId) {
    current = { preference, paletteId: paletteById(paletteId).id };
    writeStored(STORAGE.appearance, current.preference);
    writeStored(STORAGE.palette, current.paletteId);
    paint(current.preference, current.paletteId);
    return current;
  }

  function boot() {
    const preference = readPreference();
    const paletteId = readPaletteId();
    current = { preference, paletteId };
    paint(preference, paletteId);
    window.matchMedia("(prefers-color-scheme: dark)").addEventListener("change", () => {
      if (current.preference === "system") paint(current.preference, current.paletteId);
    });
  }

  root.StudiumPalette = {
    PALETTES,
    DEFAULT_BAND,
    STORAGE,
    APPEARANCES,
    DEFAULT_PALETTE,
    parseHex,
    mix,
    alpha,
    luminance,
    contrast,
    schemeOf,
    paletteById,
    resolveAppearance,
    readPreference,
    readPaletteId,
    apply,
    boot,
    get current() {
      return { ...current };
    },
  };

  if (typeof document !== "undefined") boot();
})(typeof globalThis !== "undefined" ? globalThis : this);
