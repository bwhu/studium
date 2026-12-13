const state = {
  courseId: null,
  conceptId: null,
  sessionId: null,
  outline: null,
  sessions: [],
  settings: null,
  streaming: false,
  abort: null,
};

const SOURCE_LABEL = {
  database: "数据库",
  environment: "环境变量",
  config: "程序内注入",
  none: "未配置",
};

const $ = (id) => document.getElementById(id);

async function api(path, options = {}) {
  const response = await fetch(path, {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });
  if (!response.ok) {
    const text = await response.text();
    throw new Error(text || response.statusText);
  }
  return response.json();
}

function escapeHtml(value) {
  return value
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

const markdown = window.markdownit({ html: false, linkify: false, breaks: true });

function renderRich(text, options = {}) {
  if (!text) return "";
  const plain = options.plain === true;
  const stash = [];
  const keep = (html) => {
    const token = `\uE000BLOCK${stash.length}\uE000`;
    stash.push(html);
    return token;
  };
  const formula = (value, display) => {
    try {
      return katex.renderToString(value, { displayMode: display, throwOnError: false, strict: false });
    } catch {
      return `<code>${escapeHtml(value)}</code>`;
    }
  };
  let source = text.replace(/\r\n/g, "\n");
  if (!plain) {
    source = source.replace(/```[^\n]*\n([\s\S]*?)```/g, (_, code) => keep(`<pre><code>${escapeHtml(code.replace(/\n$/, ""))}</code></pre>`));
    source = source.replace(/`([^`\n]+)`/g, (_, code) => keep(`<code>${escapeHtml(code)}</code>`));
  }
  source = source.replace(/\$\$([\s\S]+?)\$\$/g, (_, value) => keep(formula(value, true)));
  source = source.replace(/\\\[([\s\S]+?)\\\]/g, (_, value) => keep(formula(value, true)));
  source = source.replace(/\$((?:\\\$|[^$\n])+?)\$/g, (_, value) => keep(formula(value.replace(/\\\$/g, "$"), false)));
  source = source.replace(/\\\(([\s\S]+?)\\\)/g, (_, value) => keep(formula(value, false)));
  if (!plain) {
    // CommonMark 要求闭合的 ** 后面是空白或标点、或者前面不是标点。中文句号后直接接汉字
    // 时这条不成立，**定义。**消元 会被当成普通字符。成对的 ** 先摘出来直接生成 strong。
    source = source.replace(/\*\*(?=\S)([^\n]*?\S)\*\*/g, (_, inner) => keep(`<strong>${escapeHtml(inner)}</strong>`));
  }
  let html = plain ? escapeHtml(source).replace(/\n/g, "<br>") : markdown.render(source);
  let pending = true;
  while (pending) {
    pending = false;
    stash.forEach((value, index) => {
      const token = `\uE000BLOCK${index}\uE000`;
      const wrapped = `<p>${token}</p>`;
      if (html.includes(wrapped)) {
        html = html.split(wrapped).join(value);
        pending = true;
      }
      if (html.includes(token)) {
        html = html.split(token).join(value);
        pending = true;
      }
    });
  }
  return html;
}

function setStatus(text = "") {
  const el = $("stream-state");
  el.textContent = text;
  el.classList.toggle("hidden", !text);
}

const COPY_BLOCKS = new Set(["P", "DIV", "LI", "TR", "H1", "H2", "H3", "H4", "H5", "H6", "PRE", "BLOCKQUOTE", "DL", "DT", "DD"]);

function texSource(node) {
  const annotation = node.querySelector('annotation[encoding="application/x-tex"]');
  return annotation ? annotation.textContent.trim() : "";
}

function buildCopySource(node) {
  const clone = node.cloneNode(true);
  for (const formula of Array.from(clone.querySelectorAll(".katex"))) {
    const tex = texSource(formula);
    if (!tex) continue;
    const display = Boolean(formula.closest(".katex-display"));
    const holder = document.createElement(display ? "div" : "span");
    holder.textContent = display ? `$$${tex}$$` : `$${tex}$`;
    formula.replaceWith(holder);
  }
  return clone;
}

function plainTextOf(node) {
  const out = [];
  const walk = (current) => {
    if (current.nodeType === Node.TEXT_NODE) {
      out.push(current.nodeValue);
      return;
    }
    if (current.nodeType !== Node.ELEMENT_NODE) return;
    const tag = current.tagName;
    if (tag === "BR") {
      out.push("\n");
      return;
    }
    for (const child of current.childNodes) walk(child);
    if (COPY_BLOCKS.has(tag)) out.push("\n");
  };
  walk(node);
  return out
    .join("")
    .replace(/[ \t]+\n/g, "\n")
    .replace(/^[ \t]+/gm, "")
    .replace(/\n{3,}/g, "\n\n")
    .trim();
}

function copySelection(event) {
  const selection = window.getSelection();
  if (!selection || selection.isCollapsed || !selection.rangeCount) return;
  const anchor = selection.anchorNode;
  const element = anchor && anchor.nodeType === Node.ELEMENT_NODE ? anchor : anchor && anchor.parentElement;
  if (!element || !element.closest("#messages, #concept-panel")) return;
  const holder = document.createElement("div");
  holder.append(selection.getRangeAt(0).cloneContents());
  const cleaned = buildCopySource(holder);
  event.clipboardData.setData("text/plain", plainTextOf(cleaned));
  event.clipboardData.setData("text/html", cleaned.innerHTML);
  event.preventDefault();
}

function setStreaming(value) {
  state.streaming = value;
  $("send").disabled = value;
  $("stop-turn").classList.toggle("hidden", !value);
}

let confirmResolve = null;
let confirmReturn = null;

function closeConfirm(result) {
  $("confirm-modal").classList.add("hidden");
  if (confirmReturn && confirmReturn.focus) confirmReturn.focus();
  confirmReturn = null;
  if (!confirmResolve) return;
  const resolve = confirmResolve;
  confirmResolve = null;
  resolve(result);
}

function askConfirm(options) {
  const title = options.title || "确认操作";
  $("confirm-title").textContent = title;
  $("confirm-text").textContent = options.text || "";
  $("confirm-ok").textContent = options.okLabel || "确认";
  $("confirm-modal").classList.remove("hidden");
  confirmReturn = document.activeElement;
  $("confirm-ok").focus();
  return new Promise((resolve) => {
    confirmResolve = resolve;
  });
}

function scrollBottom() {
  const box = $("messages");
  box.scrollTop = box.scrollHeight;
}

const TOOL_LABEL = {
  course_list: "课程列表",
  course_outline: "课程大纲",
  concept_get: "概念正文",
  concept_prereq_chain: "前置链",
  lesson_plan: "备课清单",
  lesson_round: "轮次交接",
  concept_search: "概念检索",
  source_locate: "原文定位",
  problem_pick: "取题",
  problem_grade: "判分",
  verify_compute: "算例核验",
  progress_get: "读取进度",
  progress_update: "更新进度",
  session_note: "记录备注",
  study_notes_get: "读取备注",
  attempts_recent: "作答记录",
};

function appendMessage(role, content = "", options = {}) {
  const empty = $("messages").querySelector(".empty-state");
  if (empty) empty.remove();
  const wrap = document.createElement("div");
  wrap.className = `msg ${role}`;
  const label = document.createElement("div");
  label.className = "role";
  label.textContent = role === "user" ? "你" : "教师";
  const body = document.createElement("div");
  body.className = "content";
  if (options.raw) body.textContent = content;
  else body.innerHTML = renderRich(content, { plain: role === "user" });
  wrap.append(label, body);
  $("messages").append(wrap);
  scrollBottom();
  return { wrap, body };
}

const TOOL_HINT_KEYS = ["concept_id", "problem_id", "query", "note", "state", "name", "expr"];

function toolArgsHint(args) {
  if (!args || typeof args !== "object") return "";
  const pick = (value) => {
    if (typeof value !== "string" || !value.trim()) return "";
    const text = value.trim();
    return text.length > 22 ? `${text.slice(0, 22)}…` : text;
  };
  for (const key of TOOL_HINT_KEYS) {
    const text = pick(args[key]);
    if (text) return text;
  }
  for (const [key, value] of Object.entries(args)) {
    if (key === "course_id") continue;
    if (typeof value === "number") return String(value);
    const text = pick(value);
    if (text) return text;
  }
  return "";
}

function toolLabel(name) {
  return TOOL_LABEL[name] || name;
}

function createTurn(options = {}) {
  const liveTurn = options.live !== false;
  const traceMode = window.StudiumPrefs ? window.StudiumPrefs.current.trace : "expanded";
  const empty = $("messages").querySelector(".empty-state");
  if (empty) empty.remove();

  const wrap = document.createElement("div");
  wrap.className = "msg assistant turn";

  const role = document.createElement("div");
  role.className = "role";
  role.textContent = "教师";

  const trace = document.createElement("div");
  trace.className = "trace hidden";
  const head = document.createElement("div");
  head.className = "trace-head";
  const title = document.createElement("span");
  title.className = "trace-title";
  title.textContent = "工具调用";
  const timer = document.createElement("span");
  timer.className = "trace-time";
  const inspect = document.createElement("button");
  inspect.type = "button";
  inspect.className = "trace-inspect";
  inspect.textContent = "过程";
  inspect.title = "查看这一轮的思考、调用与返回";
  inspect.addEventListener("click", (event) => {
    event.stopPropagation();
    openTraceModal(card, title.textContent, timer.textContent);
  });
  const tools = document.createElement("span");
  tools.className = "trace-tools";
  tools.append(timer, inspect);
  head.append(title, tools);
  head.title = "展开或收起工具调用步骤";
  head.addEventListener("click", () => {
    if (document.documentElement.dataset.trace !== "folded") return;
    trace.classList.toggle("open");
  });
  const steps = document.createElement("div");
  steps.className = "trace-steps";
  const live = document.createElement("div");
  live.className = "trace-live hidden";
  live.innerHTML =
    '<span class="loop-dots"><i></i><i></i><i></i></span><span class="live-text"></span><span class="live-meta"></span>';
  steps.append(live);
  trace.append(head, steps);

  const content = document.createElement("div");
  content.className = "content";
  wrap.append(role, trace, content);
  $("messages").append(wrap);

  const started = Date.now();
  const chips = new Map();
  const timeline = [];
  let active = null;
  let count = 0;
  let clock = null;
  let closed = false;

  const pushSegment = (segment) => {
    timeline.push(segment);
    return segment;
  };
  const lastOf = (type) => (timeline.length && timeline[timeline.length - 1].type === type ? timeline[timeline.length - 1] : null);
  let traceTimer = null;
  const touchTrace = () => {
    if (traceSource !== card) return;
    clearTimeout(traceTimer);
    traceTimer = setTimeout(renderTraceBody, 300);
  };

  const stamp = () => {
    title.textContent = count ? `工具调用 ${count} 次` : "工具调用";
    if (!liveTurn) return;
    const seconds = Math.round((Date.now() - started) / 1000);
    timer.textContent = count ? `${seconds}s` : "";
  };
  const reveal = () => {
    trace.classList.remove("hidden");
    if (liveTurn && !clock) clock = setInterval(stamp, 1000);
    stamp();
  };

  const card = {
    wrap,
    timeline,
    status(message) {
      if (traceMode !== "folded" && traceMode !== "hidden") reveal();
      live.classList.remove("hidden");
      live.querySelector(".live-text").textContent = message;
      live.querySelector(".live-meta").textContent = `${Math.round((Date.now() - started) / 1000)}s`;
      scrollBottom();
    },
    think(delta) {
      let segment = lastOf("reasoning");
      if (!segment) segment = pushSegment({ type: "reasoning", content: "" });
      segment.content += delta;
      touchTrace();
    },
    text(delta) {
      if (!active) {
        active = { el: document.createElement("div"), raw: "" };
        active.el.className = "segment streaming";
        content.append(active.el);
        pushSegment({ type: "text", content: "", el: active });
      }
      active.raw += delta;
      active.el.textContent = active.raw;
      touchTrace();
      scrollBottom();
    },
    flushText() {
      if (!active) return;
      active.el.classList.remove("streaming");
      active.el.innerHTML = renderRich(active.raw);
      const segment = timeline.find((item) => item.type === "text" && item.el === active);
      if (segment) {
        segment.content = active.raw;
        delete segment.el;
      }
      active = null;
    },
    toolStart(event) {
      reveal();
      card.flushText();
      count += 1;
      const row = document.createElement("div");
      row.className = "trace-step running";
      row.dataset.callId = event.id;
      const hint = toolArgsHint(event.args);
      row.innerHTML =
        `<span class="step-no">${count}</span>` +
        `<span class="step-main"><span class="step-label">${escapeHtml(toolLabel(event.name))}</span>` +
        `<code>${escapeHtml(event.name)}</code>` +
        (hint ? `<span class="step-hint">${escapeHtml(hint)}</span>` : "") +
        "</span>" +
        '<span class="step-note">执行中</span>';      steps.insertBefore(row, live);
      chips.set(event.id, row);
      pushSegment({
        type: "tool",
        id: event.id,
        no: count,
        name: event.name,
        label: toolLabel(event.name),
        args: event.args || {},
        status: "running",
      });
      touchTrace();
      stamp();
      scrollBottom();
    },
    toolEnd(event, isError, result) {
      const row = chips.get(event.id);
      if (row) {
        row.classList.remove("running");
        row.classList.add(isError ? "error" : "done");
        row.querySelector(".step-note").textContent = isError ? "失败" : "✓";
      }
      const segment = timeline
        .slice()
        .reverse()
        .find((item) => item.type === "tool" && item.id === event.id);
      if (segment) {
        segment.status = isError ? "error" : "ok";
        if (typeof result === "string") segment.result = result;
        if (event.result_truncated) segment.result_truncated = true;
      }
      touchTrace();
      scrollBottom();
    },
    notice(message) {
      const note = document.createElement("div");
      note.className = "turn-note";
      note.textContent = message;
      content.append(note);
      scrollBottom();
    },
    finish() {
      if (closed) return;
      closed = true;
      card.flushText();
      if (clock) clearInterval(clock);
      clock = null;
      live.remove();
      for (const row of chips.values()) {
        if (!row.classList.contains("running")) continue;
        row.classList.remove("running");
        row.classList.add("aborted");
        row.querySelector(".step-note").textContent = "已中断";
      }
      for (const item of timeline) {
        if (item.type === "tool" && item.status === "running") item.status = "aborted";
      }
      if (count) stamp();
      else trace.classList.add("hidden");
      if (traceSource === card) renderTraceBody();
      scrollBottom();
    },
  };
  return card;
}

function renderTurn(turn) {
  const card = createTurn({ live: false });
  for (const segment of turn.segments || []) {
    if (segment.type === "reasoning") {
      card.think(segment.content);
    } else if (segment.type === "text") {
      card.text(segment.content);
    } else if (segment.type === "tool") {
      card.toolStart({ id: segment.id, name: segment.name, args: segment.args });
      card.toolEnd({ id: segment.id, result_truncated: segment.result_truncated }, segment.status === "error", segment.result);
    }
  }
  card.finish();
  return card;
}

let traceSource = null;

function prettyPayload(value) {
  if (value === undefined || value === null) return "";
  if (typeof value === "string") {
    const text = value.trim();
    if ((text.startsWith("{") && text.endsWith("}")) || (text.startsWith("[") && text.endsWith("]"))) {
      try {
        return JSON.stringify(JSON.parse(text), null, 2);
      } catch {
        return value;
      }
    }
    return value;
  }
  try {
    return JSON.stringify(value, null, 2);
  } catch {
    return String(value);
  }
}

function traceNode(segment, index) {
  const item = document.createElement("section");
  item.className = `tl-item ${segment.type}`;
  const axis = document.createElement("div");
  axis.className = "tl-axis";
  const node = document.createElement("span");
  node.className = "tl-node";
  node.textContent = segment.type === "tool" ? String(segment.no || index + 1) : segment.type === "reasoning" ? "思" : "答";
  axis.append(node);
  const body = document.createElement("div");
  body.className = "tl-body";
  item.append(axis, body);

  if (segment.type === "reasoning") {
    body.innerHTML = '<div class="tl-head"><span class="tl-tag">思考</span></div>';
    const text = document.createElement("p");
    text.className = "tl-prose";
    text.textContent = segment.content;
    body.append(text);
    return item;
  }
  if (segment.type === "text") {
    body.innerHTML = '<div class="tl-head"><span class="tl-tag">回复</span></div>';
    const text = document.createElement("div");
    text.className = "tl-prose markdown";
    text.innerHTML = renderRich(segment.content);
    body.append(text);
    return item;
  }

  const state = segment.status === "ok" ? "完成" : segment.status === "error" ? "失败" : segment.status === "aborted" ? "已中断" : "执行中";
  const head = document.createElement("div");
  head.className = "tl-head";
  head.innerHTML =
    `<span class="tl-tag">调用</span>` +
    `<span class="tl-name">${escapeHtml(segment.label || segment.name)}</span>` +
    `<code>${escapeHtml(segment.name)}</code>` +
    `<span class="tl-state ${escapeHtml(segment.status || "running")}">${state}</span>`;
  body.append(head);

  const args = document.createElement("div");
  args.className = "tl-block";
  args.innerHTML = '<div class="tl-block-head">参数</div>';
  const argsPre = document.createElement("pre");
  argsPre.textContent = prettyPayload(segment.args) || "{}";
  args.append(argsPre);
  body.append(args);

  const result = document.createElement("div");
  result.className = "tl-block";
  result.innerHTML = `<div class="tl-block-head">返回${segment.result_truncated ? "（已截断）" : ""}</div>`;
  const resultPre = document.createElement("pre");
  resultPre.textContent =
    typeof segment.result === "string" && segment.result
      ? prettyPayload(segment.result)
      : segment.status === "running"
        ? "等待返回"
        : "";
  result.append(resultPre);
  body.append(result);
  return item;
}

function renderTraceBody() {
  const body = $("trace-body");
  if (!body) return;
  body.innerHTML = "";
  const timeline = traceSource ? traceSource.timeline : [];
  if (!timeline.length) {
    body.innerHTML = '<p class="muted">这一轮没有调用工具，也没有可展开的思考记录。</p>';
    return;
  }
  timeline.forEach((segment, index) => body.append(traceNode(segment, index)));
}

function openTraceModal(card, titleText, timeText) {
  traceSource = card;
  const count = card.timeline.filter((item) => item.type === "tool").length;
  const parts = [titleText || `${count} 次工具调用`];
  if (timeText) parts.push(`用时 ${timeText}`);
  $("trace-title").textContent = "这一轮的过程";
  $("trace-meta").textContent = parts.join(" · ");
  $("trace-modal").classList.remove("hidden");
  renderTraceBody();
  $("trace-close").focus();
}

function closeTraceModal() {
  $("trace-modal").classList.add("hidden");
  traceSource = null;
}

async function loadCourses() {
  const data = await api("/api/courses");
  if (!data.courses.length) throw new Error("没有可用课程");
  state.courseId = data.courses[0].id;
  $("course-status").textContent = `${data.courses[0].title} · ${data.courses[0].status === "ready" ? "已发布" : "草稿"}`;
}

async function loadOutline() {
  state.outline = await api(`/api/courses/${state.courseId}/outline`);
  const root = $("outline");
  root.innerHTML = "";
  for (const module of state.outline.modules) {
    const wrap = document.createElement("div");
    wrap.className = "module";
    const title = document.createElement("div");
    title.className = "module-title";
    title.textContent = module.title;
    wrap.append(title);
    for (const concept of module.concepts) {
      const item = document.createElement("div");
      item.className = "concept-item";
      item.dataset.id = concept.id;
      const dot = document.createElement("span");
      dot.className = `dot ${concept.state}`;
      const name = document.createElement("span");
      name.textContent = concept.name;
      item.append(dot, name);
      item.addEventListener("click", () => loadConcept(concept.id));
      wrap.append(item);
    }
    root.append(wrap);
  }
}

function formatSessionTime(value) {
  if (!value) return "";
  const time = new Date(value);
  if (Number.isNaN(time.getTime())) return "";
  const now = new Date();
  const pad = (n) => String(n).padStart(2, "0");
  const clock = `${pad(time.getHours())}:${pad(time.getMinutes())}`;
  const sameDay =
    time.getFullYear() === now.getFullYear() &&
    time.getMonth() === now.getMonth() &&
    time.getDate() === now.getDate();
  if (sameDay) return `今天 ${clock}`;
  const yesterday = new Date(now);
  yesterday.setDate(now.getDate() - 1);
  const isYesterday =
    time.getFullYear() === yesterday.getFullYear() &&
    time.getMonth() === yesterday.getMonth() &&
    time.getDate() === yesterday.getDate();
  if (isYesterday) return `昨天 ${clock}`;
  return `${pad(time.getMonth() + 1)}-${pad(time.getDate())} ${clock}`;
}

function sessionMeta(session) {
  const parts = [formatSessionTime(session.started_at)];
  const count = Number(session.turn_count ?? session.message_count ?? 0);
  parts.push(count ? `${count} 轮` : "空会话");
  return parts.filter(Boolean).join(" · ");
}

let sessionsRequest = 0;

async function loadSessions() {
  const token = ++sessionsRequest;
  const courseId = state.courseId;
  const data = await api(`/api/sessions?course_id=${encodeURIComponent(courseId)}`);
  if (token !== sessionsRequest) return state.sessions;
  state.sessions = data.sessions;
  const root = $("session-list");
  root.innerHTML = "";
  if (!state.sessions.length) {
    root.innerHTML = '<p class="empty-hint">还没有会话，点「新建」开始一段学习。</p>';
    return state.sessions;
  }
  for (const session of state.sessions) {
    const row = document.createElement("div");
    row.className = "session-row";
    const button = document.createElement("button");
    button.className = `session-item${session.id === state.sessionId ? " active" : ""}`;
    button.dataset.sessionId = session.id;
    button.title = "双击修改标题";
    const name = document.createElement("span");
    name.className = "session-name";
    name.textContent = session.title || session.id;
    const meta = document.createElement("span");
    meta.className = "session-meta";
    meta.textContent = sessionMeta(session);
    button.append(name, meta);
    let clickTimer = null;
    button.addEventListener("click", () => {
      clearTimeout(clickTimer);
      clickTimer = setTimeout(() => selectSession(session.id), 200);
    });
    button.addEventListener("dblclick", (event) => {
      event.preventDefault();
      clearTimeout(clickTimer);
      startRenameSession(session, button, name);
    });
    const remove = document.createElement("button");
    remove.className = "session-remove";
    remove.type = "button";
    remove.title = "删除会话";
    remove.setAttribute("aria-label", `删除会话 ${session.title || session.id}`);
    remove.textContent = "×";
    remove.addEventListener("click", (event) => {
      event.stopPropagation();
      deleteSession(session.id);
    });
    row.append(button, remove);
    root.append(row);
  }
  return state.sessions;
}

function startRenameSession(session, button, name) {
  if (button.querySelector(".session-rename")) return;
  const input = document.createElement("input");
  input.className = "session-rename";
  input.type = "text";
  input.maxLength = 80;
  input.value = session.title || "";
  input.setAttribute("aria-label", "会话标题");
  name.replaceWith(input);
  input.focus();
  input.select();
  let done = false;
  const finish = async (commit) => {
    if (done) return;
    done = true;
    const value = input.value.trim();
    input.replaceWith(name);
    if (!commit || !value || value === (session.title || "")) return;
    try {
      const updated = await api(`/api/sessions/${session.id}`, {
        method: "PATCH",
        body: JSON.stringify({ title: value }),
      });
      session.title = updated.title;
      name.textContent = updated.title;
      if (state.sessionId === session.id) $("session-title").textContent = updated.title;
      setStatus("会话标题已更新");
    } catch (error) {
      setStatus(`改名失败：${error.message}`);
    }
  };
  input.addEventListener("keydown", (event) => {
    if (event.key === "Enter") {
      event.preventDefault();
      finish(true);
    } else if (event.key === "Escape") {
      event.preventDefault();
      finish(false);
    }
  });
  input.addEventListener("blur", () => finish(true));
  input.addEventListener("click", (event) => event.stopPropagation());
  input.addEventListener("dblclick", (event) => event.stopPropagation());
}

async function deleteSession(sessionId) {
  if (state.streaming) {
    setStatus("回合进行中，先停止再删除");
    return;
  }
  const target = state.sessions.find((item) => item.id === sessionId);
  const title = (target && target.title) || sessionId;
  const confirmed = await askConfirm({
    title: "删除会话",
    text: `删除「${title}」？对话消息会一并删除，作答记录、学习备注与计费记录保留。`,
    okLabel: "删除",
  });
  if (!confirmed) return;
  try {
    await api(`/api/sessions/${sessionId}`, { method: "DELETE" });
  } catch (error) {
    setStatus(`删除失败：${error.message}`);
    return;
  }
  if (state.sessionId === sessionId) {
    state.sessionId = null;
    $("session-title").textContent = "未选择会话";
    $("session-meta").textContent = "创建会话后开始学习";
    $("messages").innerHTML = `<div class="empty-state"><h3>从一个概念开始</h3><p>选择左侧概念，或者直接告诉教师你想学什么。</p></div>`;
  }
  const sessions = await loadSessions();
  if (!state.sessionId && sessions.length) await selectSession(sessions[0].id);
  setStatus("会话已删除");
}

function markActiveSession() {
  document.querySelectorAll(".session-item").forEach((item) => {
    const active = item.dataset.sessionId === state.sessionId;
    item.classList.toggle("active", active);
    if (active) item.scrollIntoView({ block: "nearest" });
  });
}

async function createSession() {
  const empty = state.sessions.find((item) => !Number(item.message_count || 0));
  if (empty) {
    await selectSession(empty.id);
    $("input").focus();
    return;
  }
  const session = await api("/api/sessions", {
    method: "POST",
    body: JSON.stringify({ course_id: state.courseId }),
  });
  state.sessionId = session.id;
  await loadSessions();
  await selectSession(session.id);
  $("input").focus();
}

let sessionRequest = 0;

async function selectSession(sessionId) {
  const token = ++sessionRequest;
  state.sessionId = sessionId;
  const data = await api(`/api/sessions/${sessionId}/messages`);
  if (token !== sessionRequest) return;
  $("session-title").textContent = data.session.title || "学习会话";
  $("session-meta").textContent = `会话 ${sessionId.slice(0, 8)} · ${data.session.started_at.slice(0, 10)}`;
  $("messages").innerHTML = "";
  if (!data.messages.length) {
    $("messages").innerHTML = `<div class="empty-state"><h3>从一个概念开始</h3><p>选择左侧概念，或者直接告诉教师你想学什么。</p></div>`;
  }
  for (const message of data.messages) {
    if (message.role === "assistant") renderTurn(message);
    else appendMessage(message.role, message.content);
  }
  markActiveSession();
  await loadSessions();
}

let conceptRequest = 0;

const NOTEBOOK_SAVE_DELAY = 900;
const notebook = {
  entries: [],
  current: null,
  dirty: false,
  saving: false,
  timer: null,
  preview: false,
  request: 0,
};

function notebookConcept() {
  if (!state.conceptId) return null;
  for (const module of (state.outline && state.outline.modules) || []) {
    for (const concept of module.concepts) {
      if (concept.id === state.conceptId) return concept;
    }
  }
  return null;
}

function notebookTime(value) {
  if (!value) return "";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "";
  const pad = (value) => String(value).padStart(2, "0");
  const clock = `${pad(date.getHours())}:${pad(date.getMinutes())}`;
  const today = new Date();
  return date.toDateString() === today.toDateString()
    ? clock
    : `${pad(date.getMonth() + 1)}-${pad(date.getDate())} ${clock}`;
}

function renderNotebookList() {
  const concept = notebookConcept();
  $("nb-scope").textContent = concept ? concept.name : "全部笔记";
  const list = $("nb-entries");
  list.innerHTML = "";
  $("nb-empty").classList.toggle("hidden", notebook.entries.length > 0);
  for (const entry of notebook.entries) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "nb-entry" + (notebook.current && notebook.current.id === entry.id ? " active" : "");
    const title = entry.title || "未命名笔记";
    const excerpt = entry.excerpt || "空白草稿";
    button.innerHTML =
      `<span class="nb-entry-title">${escapeHtml(title)}</span>` +
      `<span class="nb-entry-excerpt">${escapeHtml(excerpt)}</span>` +
      `<span class="nb-entry-meta">${escapeHtml(notebookTime(entry.updated_at))}` +
      (entry.chars ? ` · ${entry.chars} 字` : "") +
      "</span>";
    button.addEventListener("click", () => openNotebookEntry(entry.id));
    list.append(button);
  }
}

async function loadNotebook() {
  if (!state.courseId) return;
  const token = ++notebook.request;
  const query = new URLSearchParams({ course_id: state.courseId, limit: "60" });
  if (state.conceptId) query.set("concept_id", state.conceptId);
  try {
    const data = await api(`/api/notebook?${query.toString()}`);
    if (token !== notebook.request) return;
    notebook.entries = data.entries;
    renderNotebookList();
  } catch (error) {
    setStatus(`笔记载入失败：${error.message}`);
  }
}

function updateNotebookStats() {
  const text = $("nb-body").value;
  const lines = text ? text.split("\n").length : 0;
  $("nb-stats").textContent = `${text.length} 字 · ${lines} 行`;
}

function renderNotebookPreview() {
  const text = $("nb-body").value;
  $("nb-preview").innerHTML = text.trim() ? renderRich(text) : '<p class="muted">还没有内容。</p>';
}

function showNotebookEditor() {
  $("nb-list").classList.add("hidden");
  $("nb-editor").classList.remove("hidden");
}

function showNotebookList() {
  notebook.current = null;
  $("nb-editor").classList.add("hidden");
  $("nb-list").classList.remove("hidden");
  renderNotebookList();
}

async function openNotebookEntry(entryId) {
  await flushNotebook();
  try {
    const entry = await api(`/api/notebook/${entryId}`);
    notebook.current = entry;
    notebook.dirty = false;
    notebook.preview = false;
    $("nb-title").value = entry.title || "";
    $("nb-body").value = entry.body || "";
    $("nb-preview").classList.add("hidden");
    $("nb-body").classList.remove("hidden");
    $("nb-preview-toggle").textContent = "预览";
    $("nb-state").textContent = `已保存 ${notebookTime(entry.updated_at)}`;
    updateNotebookStats();
    showNotebookEditor();
    $("nb-body").focus();
  } catch (error) {
    setStatus(`打开笔记失败：${error.message}`);
  }
}

async function newNotebookEntry() {
  if (!state.courseId) return;
  await flushNotebook();
  try {
    const entry = await api("/api/notebook", {
      method: "POST",
      body: JSON.stringify({
        course_id: state.courseId,
        concept_id: state.conceptId || null,
        session_id: state.sessionId || null,
        title: "",
        body: "",
      }),
    });
    notebook.entries.unshift(entry);
    await openNotebookEntry(entry.id);
    renderNotebookList();
  } catch (error) {
    setStatus(`新建笔记失败：${error.message}`);
  }
}

function markNotebookDirty() {
  if (!notebook.current) return;
  notebook.dirty = true;
  $("nb-state").textContent = "未保存";
  updateNotebookStats();
  if (notebook.preview) renderNotebookPreview();
  clearTimeout(notebook.timer);
  notebook.timer = setTimeout(() => flushNotebook(), NOTEBOOK_SAVE_DELAY);
}

async function flushNotebook() {
  clearTimeout(notebook.timer);
  notebook.timer = null;
  if (!notebook.current || !notebook.dirty || notebook.saving) return;
  const entryId = notebook.current.id;
  const title = $("nb-title").value.trim();
  const body = $("nb-body").value;
  notebook.saving = true;
  $("nb-state").textContent = "保存中…";
  try {
    const entry = await api(`/api/notebook/${entryId}`, {
      method: "PATCH",
      body: JSON.stringify({ title, body }),
    });
    const unchanged = $("nb-title").value.trim() === title && $("nb-body").value === body;
    if (notebook.current && notebook.current.id === entryId) {
      notebook.current = entry;
      notebook.dirty = !unchanged;
      $("nb-state").textContent = unchanged ? `已保存 ${notebookTime(entry.updated_at)}` : "未保存";
    }
    const index = notebook.entries.findIndex((item) => item.id === entry.id);
    if (index >= 0) notebook.entries[index] = entry;
    else notebook.entries.unshift(entry);
    renderNotebookList();
  } catch (error) {
    $("nb-state").textContent = "保存失败";
    setStatus(`笔记保存失败：${error.message}`);
  } finally {
    notebook.saving = false;
    if (notebook.dirty && notebook.timer === null) {
      notebook.timer = setTimeout(() => flushNotebook(), 400);
    }
  }
}

function toggleNotebookPreview() {
  notebook.preview = !notebook.preview;
  $("nb-preview-toggle").textContent = notebook.preview ? "编辑" : "预览";
  $("nb-body").classList.toggle("hidden", notebook.preview);
  $("nb-preview").classList.toggle("hidden", !notebook.preview);
  if (notebook.preview) renderNotebookPreview();
  else $("nb-body").focus();
}

async function backToNotebookList() {
  await flushNotebook();
  showNotebookList();
}

async function deleteNotebookEntry() {
  const entry = notebook.current;
  if (!entry) return;
  const confirmed = await askConfirm({
    title: "删除这条笔记",
    text: "这条笔记会立刻删除，无法恢复。",
    okLabel: "删除",
  });
  if (!confirmed) return;
  try {
    await api(`/api/notebook/${entry.id}`, { method: "DELETE" });
    notebook.entries = notebook.entries.filter((item) => item.id !== entry.id);
    notebook.dirty = false;
    clearTimeout(notebook.timer);
    notebook.timer = null;
    showNotebookList();
    setStatus("笔记已删除");
  } catch (error) {
    setStatus(`删除失败：${error.message}`);
  }
}

function activateTab(name) {
  for (const tab of document.querySelectorAll(".tab")) {
    tab.classList.toggle("active", tab.dataset.tab === name);
  }
  $("concept-panel").classList.toggle("hidden", name !== "concept");
  $("notebook-panel").classList.toggle("hidden", name !== "notebook");
  $("usage-panel").classList.toggle("hidden", name !== "usage");
  if (name === "notebook") loadNotebook();
  else flushNotebook();
}

const MASTERY_ORDER = ["untouched", "heard", "solve", "prove", "transfer"];
const MASTERY_LABEL = {
  untouched: "未开始",
  heard: "已讲解",
  solve: "能解题",
  prove: "能证明",
  transfer: "能迁移",
};

function conceptState(conceptId) {
  for (const module of (state.outline && state.outline.modules) || []) {
    for (const concept of module.concepts) {
      if (concept.id === conceptId) return concept.state;
    }
  }
  return "untouched";
}

function conceptName(conceptId) {
  for (const module of (state.outline && state.outline.modules) || []) {
    for (const concept of module.concepts) {
      if (concept.id === conceptId) return concept.name;
    }
  }
  return conceptId;
}

function closeResetMenu() {
  const menu = $("state-menu");
  if (menu) menu.remove();
}

function openResetMenu(button, conceptId, currentState) {
  closeResetMenu();
  const targets = MASTERY_ORDER.slice(0, MASTERY_ORDER.indexOf(currentState));
  if (!targets.length) return;
  const menu = document.createElement("div");
  menu.className = "state-menu";
  menu.id = "state-menu";
  for (const target of targets) {
    const item = document.createElement("button");
    item.type = "button";
    item.textContent = `回退到「${MASTERY_LABEL[target]}」`;
    item.addEventListener("click", () => resetMastery(conceptId, target, currentState, button));
    menu.append(item);
  }
  button.parentElement.append(menu);
  menu.querySelector("button").focus();
}

async function resetMastery(conceptId, target, currentState, trigger) {
  closeResetMenu();
  if (state.streaming) {
    setStatus("回合进行中，先停止再回退");
    return;
  }
  const name = conceptName(conceptId);
  const confirmed = await askConfirm({
    title: "回退掌握状态",
    text: `把「${name}」从${MASTERY_LABEL[currentState]}回退到${MASTERY_LABEL[target]}。回退之前的作答记录不再作为升级证据，需要重新做题才能再升级。`,
    okLabel: "回退",
  });
  if (!confirmed) return;
  try {
    await api(`/api/courses/${state.courseId}/concepts/${conceptId}/mastery/reset`, {
      method: "POST",
      body: JSON.stringify({ state: target }),
    });
    await loadOutline();
    await loadConcept(conceptId);
    setStatus(`「${name}」已回退到${MASTERY_LABEL[target]}`);
  } catch (error) {
    setStatus(`回退失败：${error.message}`);
  }
}

async function loadConcept(conceptId) {
  const token = ++conceptRequest;
  state.conceptId = conceptId;
  activateTab("concept");
  const data = await api(`/api/courses/${state.courseId}/concepts/${conceptId}`);
  if (token !== conceptRequest) return;
  const panel = $("concept-panel");
  const sources = data.sources
    .map((source) => {
      const parts = [source.resource];
      if (source.lecture) parts.push(`讲 ${source.lecture}`);
      if (source.page) parts.push(`页 ${source.page}`);
      if (source.start) parts.push(source.start);
      return `<div class="source">${escapeHtml(parts.join(" · "))}</div>`;
    })
    .join("");
  const mastery = conceptState(conceptId);
  panel.innerHTML = `<div class="concept-head">
      <span class="concept-state"><span class="dot ${mastery}"></span>${MASTERY_LABEL[mastery]}</span>
      ${mastery === "untouched" ? "" : `<button type="button" class="ghost small" id="concept-reset">回退</button>`}
    </div>
    <h3>${escapeHtml(data.name)}</h3>
    <p class="muted">${escapeHtml(data.name_en || "")}</p>
    <h4>正文</h4>
    <div class="content">${renderRich(data.body)}</div>
    <h4>来源</h4>
    ${sources || '<p class="muted">这个草稿概念还没有来源。</p>'}`;
  const reset = $("concept-reset");
  if (reset) reset.addEventListener("click", () => openResetMenu(reset, conceptId, mastery));
  $("detail").classList.remove("hidden");
  document.querySelector(".app").classList.remove("detail-hidden");
}

function formatTokens(value) {
  return Number(value || 0).toLocaleString("zh-CN");
}

async function loadUsage() {
  const usage = await api("/api/costs");
  $("usage-calls").textContent = `${formatTokens(usage.calls)} 次`;
  $("usage-tokens-in").textContent = formatTokens(usage.tokens_in);
  $("usage-tokens-out").textContent = formatTokens(usage.tokens_out);
  const estimated = Number(usage.estimated_calls || 0);
  const hint = $("usage-hint");
  hint.textContent = estimated
    ? `其中 ${formatTokens(estimated)} 次调用没有拿到用量，按字符数折算。`
    : "";
  hint.classList.toggle("hidden", estimated === 0);
}

function fillProviderOptions() {
  const select = $("set-provider");
  const providers = window.StudiumProviders ? window.StudiumProviders.PROVIDERS : [];
  select.innerHTML = "";
  for (const item of providers) {
    const option = document.createElement("option");
    option.value = item.id;
    option.textContent = item.name;
    select.append(option);
  }
}

function syncProviderDetail(providerId) {
  const provider = window.StudiumProviders ? window.StudiumProviders.byId(providerId) : null;
  $("provider-note").textContent = provider ? provider.note : "";
  const link = $("provider-key-link");
  if (provider && provider.keyUrl) {
    link.href = provider.keyUrl;
    link.textContent = `到 ${provider.name} 取密钥`;
    link.classList.remove("hidden");
  } else {
    link.removeAttribute("href");
    link.textContent = "";
    link.classList.add("hidden");
  }
  const list = $("set-model-list");
  list.innerHTML = "";
  for (const model of provider ? provider.models : []) {
    const option = document.createElement("option");
    option.value = model;
    list.append(option);
  }
}

function chooseProvider(providerId) {
  const provider = window.StudiumProviders ? window.StudiumProviders.byId(providerId) : null;
  if (provider) {
    $("set-base-url").value = provider.baseUrl;
    if (provider.models.length) $("set-model").value = provider.models[0];
  }
  syncProviderDetail(providerId);
}

function applySettings(data) {
  state.settings = data;
  const provider = window.StudiumProviders ? window.StudiumProviders.matchByBaseUrl(data.base_url) : null;
  $("set-provider").value = provider ? provider.id : "custom";
  $("set-model").value = data.model;
  $("set-base-url").value = data.base_url;
  syncProviderDetail($("set-provider").value);
  $("set-api-key").value = "";
  $("set-api-key").placeholder = data.configured
    ? `当前 ${data.api_key_masked}，留空表示不修改`
    : "sk-...";
  $("settings-state").textContent = data.configured
    ? `已配置，来源：${SOURCE_LABEL[data.source] || data.source}，当前密钥 ${data.api_key_masked}`
    : "尚未配置密钥，对话入口不可用";
}

async function loadSettings() {
  const data = await api("/api/settings");
  applySettings(data);
  return data;
}

async function saveSettings() {
  const body = {
    model: $("set-model").value.trim(),
    base_url: $("set-base-url").value.trim(),
  };
  const key = $("set-api-key").value.trim();
  if (key) body.api_key = key;
  try {
    const data = await api("/api/settings", { method: "PUT", body: JSON.stringify(body) });
    applySettings(data);
    return true;
  } catch (error) {
    $("settings-state").textContent = `保存失败：${error.message}`;
    return false;
  }
}

async function clearKey() {
  try {
    const data = await api("/api/settings", {
      method: "PUT",
      body: JSON.stringify({ clear_api_key: true }),
    });
    applySettings(data);
  } catch (error) {
    $("settings-state").textContent = `清除失败：${error.message}`;
  }
}

function parseSSEBlock(block) {
  const line = block.split("\n").find((item) => item.startsWith("data:"));
  if (!line) return null;
  try {
    return JSON.parse(line.slice(5).trim());
  } catch {
    return null;
  }
}

async function sendMessage(text) {
  if (state.streaming) return;
  setStreaming(true);
  setStatus();
  let turn = null;
  try {
    if (!state.sessionId) await createSession();
    appendMessage("user", text);
    turn = createTurn();
    turn.status("正在准备");
    const controller = new AbortController();
    state.abort = controller;
    const response = await fetch("/api/chat/stream", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ session_id: state.sessionId, text }),
      signal: controller.signal,
    });
    if (!response.ok) throw new Error(await response.text());
    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";
    let finished = false;
    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      const blocks = buffer.split("\n\n");
      buffer = blocks.pop() || "";
      for (const block of blocks) {
        const event = parseSSEBlock(block);
        if (!event) continue;
        if (event.type === "text_delta") {
          turn.text(event.content);
        } else if (event.type === "reasoning_delta") {
          turn.think(event.content || "");
          turn.status("正在推理");
        } else if (event.type === "tool_call") {
          if (event.phase === "end") {
            turn.toolEnd(event, Boolean(event.is_error), event.result);
            turn.status(event.is_error ? `${toolLabel(event.name)}失败` : `${toolLabel(event.name)}完成`);
          } else {
            turn.toolStart(event);
            turn.status(`正在调用 ${toolLabel(event.name)}`);
          }
        } else if (event.type === "step") {
          turn.flushText();
          turn.status("继续思考");
        } else if (event.type === "done") {
          finished = true;
          turn.finish();
        } else if (event.type === "error") {
          finished = true;
          turn.finish();
          turn.notice(`请求失败：${event.message}`);
          setStatus("请求失败");
        }
      }
    }
    if (!finished) turn.finish();
    await Promise.all([loadOutline(), loadSessions(), loadUsage()]);
    const active = state.sessions.find((item) => item.id === state.sessionId);
    if (active && active.title) $("session-title").textContent = active.title;
  } catch (error) {
    if (turn) turn.finish();
    if (error.name !== "AbortError") {
      if (turn) turn.notice(`请求失败：${error.message}`);
      setStatus("请求失败");
    }
  } finally {
    if (turn) turn.finish();
    setStreaming(false);
    state.abort = null;
  }
}

async function submit() {
  const input = $("input");
  const text = input.value.trim();
  if (!text || state.streaming) return;
  input.value = "";
  await sendMessage(text);
}

const LAYOUT_KEY = "learning-agent.layout";
const COLUMN_LIMITS = { left: { min: 170, max: 520 }, right: { min: 260, max: 900 } };

function readLayout() {
  try {
    const raw = JSON.parse(localStorage.getItem(LAYOUT_KEY) || "{}");
    return raw && typeof raw === "object" ? raw : {};
  } catch {
    return {};
  }
}

function writeLayout(layout) {
  try {
    localStorage.setItem(LAYOUT_KEY, JSON.stringify(layout));
  } catch {
    // 存储不可用时只影响记忆，不影响当前布局
  }
}

function columnWidth(element) {
  return Math.round(element.getBoundingClientRect().width);
}

function applyColumnWidth(app, side, width) {
  app.style.setProperty(side === "left" ? "--col-left" : "--col-right", `${Math.round(width)}px`);
}

function clampColumnWidth(side, width) {
  const limits = COLUMN_LIMITS[side];
  if (side === "left") return Math.min(Math.max(width, limits.min), limits.max);
  const left = columnWidth(document.querySelector(".sidebar"));
  const room = window.innerWidth - left - 12 - 380;
  return Math.min(Math.max(width, limits.min), Math.max(limits.min, Math.min(limits.max, room)));
}

function bindSplitters() {
  const app = document.querySelector(".app");
  const sidebar = document.querySelector(".sidebar");
  const detail = $("detail");
  const saved = readLayout();
  if (saved.left) applyColumnWidth(app, "left", clampColumnWidth("left", saved.left));
  if (saved.right) applyColumnWidth(app, "right", clampColumnWidth("right", saved.right));

  const dragging = new Map();

  const persist = () => {
    const layout = {};
    const left = columnWidth(sidebar);
    const right = columnWidth(detail);
    if (left > 0) layout.left = left;
    if (right > 0) layout.right = right;
    writeLayout(layout);
  };

  const attach = (element, side) => {
    const target = side === "left" ? sidebar : detail;
    element.addEventListener("pointerdown", (event) => {
      if (event.button !== 0) return;
      dragging.set(side, { x: event.clientX, width: columnWidth(target) });
      element.setPointerCapture(event.pointerId);
      element.classList.add("dragging");
      event.preventDefault();
    });
    element.addEventListener("pointermove", (event) => {
      const start = dragging.get(side);
      if (!start) return;
      const delta = side === "left" ? event.clientX - start.x : start.x - event.clientX;
      applyColumnWidth(app, side, clampColumnWidth(side, start.width + delta));
    });
    const finish = (event) => {
      if (!dragging.has(side)) return;
      dragging.delete(side);
      element.classList.remove("dragging");
      if (element.hasPointerCapture(event.pointerId)) element.releasePointerCapture(event.pointerId);
      persist();
    };
    element.addEventListener("pointerup", finish);
    element.addEventListener("pointercancel", finish);
    element.addEventListener("dblclick", () => {
      app.style.removeProperty(side === "left" ? "--col-left" : "--col-right");
      const layout = readLayout();
      delete layout[side];
      writeLayout(layout);
    });
    element.addEventListener("keydown", (event) => {
      if (event.key !== "ArrowLeft" && event.key !== "ArrowRight") return;
      const step = event.shiftKey ? 40 : 12;
      const forward = event.key === "ArrowRight" ? step : -step;
      const next = columnWidth(target) + (side === "left" ? forward : -forward);
      applyColumnWidth(app, side, clampColumnWidth(side, next));
      persist();
      event.preventDefault();
    });
  };

  attach(document.querySelector(".splitter-left"), "left");
  attach(document.querySelector(".splitter-right"), "right");

  window.addEventListener("resize", () => {
    const left = columnWidth(sidebar);
    const right = columnWidth(detail);
    if (left > 0) applyColumnWidth(app, "left", clampColumnWidth("left", left));
    if (right > 0) applyColumnWidth(app, "right", clampColumnWidth("right", right));
  });
}

function renderPaletteSwatches() {
  const box = $("palette-swatches");
  if (!box) return;
  const scheme = window.StudiumPalette;
  const facing = document.documentElement.dataset.appearance === "light" ? "light" : "dark";
  box.innerHTML = "";
  for (const item of scheme.PALETTES) {
    const spec = item[facing];
    const button = document.createElement("button");
    button.type = "button";
    button.className = "swatch";
    button.dataset.palette = item.id;
    button.title = item.note;
    button.setAttribute("aria-pressed", "false");
    button.innerHTML =
      '<span class="swatch-chip" aria-hidden="true">' +
      `<i style="background:${spec.s0}"></i><i style="background:${spec.s1}"></i>` +
      `<i style="background:${spec.text}"></i><i style="background:${spec.accent}"></i>` +
      "</span>" +
      `<span class="swatch-name"><span>${item.name}</span><span class="pick">选中</span></span>`;
    box.append(button);
  }
  syncPaletteSwatches();
}

function syncAppearanceButtons() {
  const preference = window.StudiumPalette.current.preference;
  for (const button of document.querySelectorAll(".seg-btn[data-appearance]")) {
    const active = button.dataset.appearance === preference;
    button.classList.toggle("active", active);
    button.setAttribute("aria-pressed", String(active));
  }
}

function syncPaletteSwatches() {
  const activeId = window.StudiumPalette.current.paletteId;
  const box = $("palette-swatches");
  if (!box) return;
  for (const button of box.querySelectorAll(".swatch")) {
    const active = button.dataset.palette === activeId;
    button.classList.toggle("active", active);
    button.setAttribute("aria-pressed", String(active));
  }
}

function chooseAppearance(preference) {
  const scheme = window.StudiumPalette;
  scheme.apply(preference, scheme.current.paletteId);
  syncAppearanceButtons();
  renderPaletteSwatches();
}

function choosePalette(paletteId) {
  const scheme = window.StudiumPalette;
  scheme.apply(scheme.current.preference, paletteId);
  syncPaletteSwatches();
}

function markSegGroup(selector, key, value) {
  for (const button of document.querySelectorAll(selector)) {
    const active = button.dataset[key] === value;
    button.classList.toggle("active", active);
    button.setAttribute("aria-pressed", String(active));
  }
}

function syncSendHint() {
  const mode = window.StudiumPrefs.current.sendKey;
  $("input").placeholder =
    mode === "enter"
      ? "输入问题或答案。Enter 发送，Shift+Enter 换行。"
      : "输入问题或答案。Ctrl+Enter 发送，Enter 换行。";
}

function syncPrefButtons() {
  const prefs = window.StudiumPrefs.current;
  markSegGroup(".seg-btn[data-reading]", "reading", prefs.reading);
  markSegGroup(".seg-btn[data-motion-choice]", "motionChoice", prefs.motion);
  markSegGroup(".seg-btn[data-trace-choice]", "traceChoice", prefs.trace);
  markSegGroup(".seg-btn[data-sendkey-choice]", "sendkeyChoice", prefs.sendKey);
  syncAppearanceButtons();
}

function applyPref(patch) {
  window.StudiumPrefs.update(patch);
  syncPrefButtons();
  syncSendHint();
}

function resetGeneral() {
  window.StudiumPrefs.update(window.StudiumPrefs.DEFAULTS);
  const scheme = window.StudiumPalette;
  scheme.apply("system", scheme.DEFAULT_PALETTE);
  renderPaletteSwatches();
  syncPrefButtons();
  syncSendHint();
  setStatus("通用设置已恢复默认");
}

function bindSettingsTabs() {
  for (const tab of document.querySelectorAll(".settings-tab")) {
    tab.addEventListener("click", () => {
      for (const item of document.querySelectorAll(".settings-tab")) {
        const active = item === tab;
        item.classList.toggle("active", active);
        item.setAttribute("aria-selected", String(active));
      }
      const target = `settings-${tab.dataset.settingsTab}`;
      for (const panel of document.querySelectorAll(".settings-panel")) {
        panel.classList.toggle("hidden", panel.id !== target);
      }
    });
  }
}

function renderAbout(version) {
  $("about-version").textContent = version ? `v${version}` : "—";
  const outline = state.outline;
  if (!outline) return;
  $("about-course").textContent = `${outline.title}（${outline.status === "ready" ? "已发布" : "草稿"}）`;
  const concepts = outline.modules.reduce((sum, module) => sum + module.concepts.length, 0);
  $("about-scale").textContent = `${outline.modules.length} 个模块 · ${concepts} 个概念`;
}

function bind() {
  bindSplitters();
  bindSettingsTabs();
  fillProviderOptions();
  $("confirm-ok").addEventListener("click", () => closeConfirm(true));
  $("confirm-cancel").addEventListener("click", () => closeConfirm(false));
  $("confirm-modal").addEventListener("click", (event) => {
    if (event.target.id === "confirm-modal") closeConfirm(false);
  });
  $("trace-close").addEventListener("click", closeTraceModal);
  $("trace-modal").addEventListener("click", (event) => {
    if (event.target.id === "trace-modal") closeTraceModal();
  });
  $("nb-new").addEventListener("click", newNotebookEntry);
  $("nb-back").addEventListener("click", backToNotebookList);
  $("nb-delete").addEventListener("click", deleteNotebookEntry);
  $("nb-preview-toggle").addEventListener("click", toggleNotebookPreview);
  $("nb-title").addEventListener("input", markNotebookDirty);
  $("nb-body").addEventListener("input", markNotebookDirty);
  $("nb-body").addEventListener("keydown", (event) => {
    if (event.key !== "Tab" || event.ctrlKey || event.altKey || event.shiftKey) return;
    event.preventDefault();
    const body = $("nb-body");
    const start = body.selectionStart;
    const end = body.selectionEnd;
    body.value = `${body.value.slice(0, start)}  ${body.value.slice(end)}`;
    body.selectionStart = start + 2;
    body.selectionEnd = start + 2;
    markNotebookDirty();
  });
  document.addEventListener("visibilitychange", () => {
    if (document.visibilityState === "hidden") flushNotebook();
  });
  document.addEventListener("copy", copySelection);
  document.addEventListener("click", (event) => {
    if ($("state-menu") && !event.target.closest(".concept-head")) closeResetMenu();
  });
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && $("state-menu")) closeResetMenu();
    if (event.key === "Escape" && !$("trace-modal").classList.contains("hidden")) closeTraceModal();
    if (event.key === "Escape" && !$("confirm-modal").classList.contains("hidden")) closeConfirm(false);
  });
  $("composer").addEventListener("submit", (event) => {
    event.preventDefault();
    submit();
  });
  const input = $("input");
  input.addEventListener("keydown", (event) => {
    if (event.key !== "Enter") return;
    if (event.isComposing || event.keyCode === 229) return;
    const mode = window.StudiumPrefs.current.sendKey;
    const modified = event.shiftKey || event.ctrlKey || event.metaKey;
    const sends =
      mode === "enter"
        ? !modified
        : (event.ctrlKey || event.metaKey) && !event.shiftKey;
    if (!sends) {
      event.preventDefault();
      const start = input.selectionStart;
      const end = input.selectionEnd;
      input.value = `${input.value.slice(0, start)}\n${input.value.slice(end)}`;
      input.selectionStart = start + 1;
      input.selectionEnd = start + 1;
      return;
    }
    event.preventDefault();
    submit();
  });
  $("new-session").addEventListener("click", createSession);
  $("stop-turn").addEventListener("click", async () => {
    if (state.abort) state.abort.abort();
    if (!state.sessionId) return;
    try {
      const result = await api(`/api/sessions/${state.sessionId}/stop`, { method: "POST" });
      setStatus(result && result.stopped ? "已停止" : "");
    } catch (error) {
      setStatus(`停止失败：${error.message}`);
    }
  });
  $("toggle-detail").addEventListener("click", () => {
    const hidden = $("detail").classList.toggle("hidden");
    document.querySelector(".app").classList.toggle("detail-hidden", hidden);
  });
  $("open-settings").addEventListener("click", async () => {
    $("settings-modal").classList.remove("hidden");
    syncAppearanceButtons();
    renderPaletteSwatches();
    syncPrefButtons();
    syncSendHint();
    await loadSettings();
  });
  $("set-provider").addEventListener("change", () => chooseProvider($("set-provider").value));
  $("close-settings").addEventListener("click", () => {
    $("settings-modal").classList.add("hidden");
  });
  $("settings-modal").addEventListener("click", (event) => {
    if (event.target.id === "settings-modal") $("settings-modal").classList.add("hidden");
  });
  $("save-settings").addEventListener("click", async () => {
    if (await saveSettings()) setStatus("设置已保存");
  });
  $("clear-key").addEventListener("click", async () => {
    await clearKey();
    setStatus("密钥已清除");
  });
  for (const button of document.querySelectorAll(".seg-btn[data-appearance]")) {
    button.addEventListener("click", () => chooseAppearance(button.dataset.appearance));
  }
  for (const button of document.querySelectorAll(".seg-btn[data-reading]")) {
    button.addEventListener("click", () => applyPref({ reading: button.dataset.reading }));
  }
  for (const button of document.querySelectorAll(".seg-btn[data-motion-choice]")) {
    button.addEventListener("click", () => applyPref({ motion: button.dataset.motionChoice }));
  }
  for (const button of document.querySelectorAll(".seg-btn[data-trace-choice]")) {
    button.addEventListener("click", () => applyPref({ trace: button.dataset.traceChoice }));
  }
  for (const button of document.querySelectorAll(".seg-btn[data-sendkey-choice]")) {
    button.addEventListener("click", () => applyPref({ sendKey: button.dataset.sendkeyChoice }));
  }
  $("reset-general").addEventListener("click", resetGeneral);
  $("palette-swatches").addEventListener("click", (event) => {
    const button = event.target.closest(".swatch");
    if (button) choosePalette(button.dataset.palette);
  });
  document.querySelectorAll(".tab").forEach((tab) => {
    tab.addEventListener("click", () => activateTab(tab.dataset.tab));
  });
}

async function init() {
  bind();
  syncAppearanceButtons();
  renderPaletteSwatches();
  syncPrefButtons();
  syncSendHint();
  try {
    await loadCourses();
    await loadOutline();
    const sessions = await loadSessions();
    const recent = sessions.find((item) => Number(item.message_count || 0) > 0) || sessions[0];
    if (recent) await selectSession(recent.id);
    await loadUsage();
    const settings = await loadSettings();
    const health = await (await fetch("/health")).json();
    $("app-version").textContent = `v${health.version}`;
    renderAbout(health.version);
    setStatus(settings.configured ? "" : "尚未配置密钥，点左下角「设置」填写");
  } catch (error) {
    setStatus(`初始化失败：${error.message}`);
    $("messages").innerHTML = `<div class="empty-state"><h3>无法载入课程</h3><p>${escapeHtml(error.message)}</p></div>`;
  }
}

init();
