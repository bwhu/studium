(function (root) {
  "use strict";

  const PROVIDERS = [
    {
      id: "deepseek",
      name: "DeepSeek",
      baseUrl: "https://api.deepseek.com",
      models: ["deepseek-chat", "deepseek-reasoner"],
      keyUrl: "https://platform.deepseek.com/api_keys",
      note: "接口地址不带 /v1 也能用；流式响应直接返回用量。",
    },
    {
      id: "openai",
      name: "OpenAI",
      baseUrl: "https://api.openai.com/v1",
      models: ["gpt-5", "gpt-4.1", "gpt-4o"],
      keyUrl: "https://platform.openai.com/api-keys",
      note: "需要海外网络；用量在流式响应末尾返回。",
    },
    {
      id: "moonshot",
      name: "Kimi（Moonshot）",
      baseUrl: "https://api.moonshot.cn/v1",
      models: ["kimi-k2-0905-preview", "moonshot-v1-128k"],
      keyUrl: "https://platform.moonshot.cn/console/api-keys",
      note: "国内直连，长上下文模型按 k 数区分。",
    },
    {
      id: "zhipu",
      name: "智谱 GLM",
      baseUrl: "https://open.bigmodel.cn/api/paas/v4",
      models: ["glm-4.6", "glm-4-plus"],
      keyUrl: "https://open.bigmodel.cn/usercenter/apikeys",
      note: "路径是 paas/v4，不是 /v1。",
    },
    {
      id: "qwen",
      name: "通义千问（百炼）",
      baseUrl: "https://dashscope.aliyuncs.com/compatible-mode/v1",
      models: ["qwen3-max", "qwen-plus"],
      keyUrl: "https://bailian.console.aliyun.com/",
      note: "走 compatible-mode 兼容接口。",
    },
    {
      id: "siliconflow",
      name: "硅基流动",
      baseUrl: "https://api.siliconflow.cn/v1",
      models: ["deepseek-ai/DeepSeek-V3", "Qwen/Qwen3-235B-A22B"],
      keyUrl: "https://cloud.siliconflow.cn/account/ak",
      note: "聚合推理平台，模型名带厂商前缀。",
    },
    {
      id: "openrouter",
      name: "OpenRouter",
      baseUrl: "https://openrouter.ai/api/v1",
      models: ["anthropic/claude-sonnet-4.5", "openai/gpt-5"],
      keyUrl: "https://openrouter.ai/keys",
      note: "一个密钥调多家模型，模型名是 厂商/模型 的形式。",
    },
    {
      id: "gemini",
      name: "Google Gemini",
      baseUrl: "https://generativelanguage.googleapis.com/v1beta/openai/",
      models: ["gemini-2.5-pro", "gemini-2.5-flash"],
      keyUrl: "https://aistudio.google.com/app/apikey",
      note: "用 Google 的 OpenAI 兼容层，地址结尾是 openai/。",
    },
    {
      id: "anthropic",
      name: "Anthropic Claude",
      baseUrl: "https://api.anthropic.com/v1/",
      models: ["claude-sonnet-4-5", "claude-opus-4-1"],
      keyUrl: "https://console.anthropic.com/settings/keys",
      note: "官方兼容层，主要供测试；工具调用的 strict 参数会被忽略。",
    },
    {
      id: "xai",
      name: "xAI Grok",
      baseUrl: "https://api.x.ai/v1",
      models: ["grok-4", "grok-3-mini"],
      keyUrl: "https://console.x.ai/",
      note: "需要海外网络。",
    },
    {
      id: "groq",
      name: "Groq",
      baseUrl: "https://api.groq.com/openai/v1",
      models: ["openai/gpt-oss-120b", "llama-3.3-70b-versatile"],
      keyUrl: "https://console.groq.com/keys",
      note: "只支持部分参数，logprobs 一类会直接报错。",
    },
    {
      id: "ollama",
      name: "Ollama（本地）",
      baseUrl: "http://localhost:11434/v1",
      models: ["qwen3:8b", "llama3.2"],
      keyUrl: "https://ollama.com/download",
      note: "本机模型不需要密钥，密钥栏可留空。",
    },
    {
      id: "custom",
      name: "自定义 / 中转",
      baseUrl: "",
      models: [],
      keyUrl: "",
      note: "自建代理、LiteLLM、OneAPI 等，接口地址要写到 /v1 这一层。",
    },
  ];

  function byId(id) {
    return PROVIDERS.find((item) => item.id === id) || null;
  }

  function normalizeBaseUrl(value) {
    return String(value || "")
      .trim()
      .toLowerCase()
      .replace(/\/+$/, "")
      .replace(/\/v1$/, "");
  }

  function matchByBaseUrl(baseUrl) {
    const target = normalizeBaseUrl(baseUrl);
    if (!target) return null;
    const hit = PROVIDERS.find((item) => item.baseUrl && normalizeBaseUrl(item.baseUrl) === target);
    return hit || null;
  }

  root.StudiumProviders = {
    PROVIDERS,
    byId,
    normalizeBaseUrl,
    matchByBaseUrl,
  };
})(typeof globalThis !== "undefined" ? globalThis : this);
