const state = {
  resume: null,
  jd: null,
  report: null,
  settings: null,
  themeMode: localStorage.getItem("theme-mode") || "system",
  historyExpanded: false,
  historyHidden: false,
};

const $ = (id) => document.getElementById(id);

function warnMissing(id) {
  console.warn(`Element not found: #${id}`);
}

function setText(id, text) {
  const el = document.getElementById(id);
  if (!el) {
    console.warn(`Element not found: #${id}`);
    return;
  }
  el.textContent = text;
}

function setHtml(id, html) {
  const el = $(id);
  if (!el) {
    warnMissing(id);
    return;
  }
  el.innerHTML = html;
}

function setValue(id, value) {
  const el = $(id);
  if (!el) {
    warnMissing(id);
    return;
  }
  el.value = value;
}

function getValue(id) {
  const el = $(id);
  if (!el) {
    warnMissing(id);
    return "";
  }
  return el.value || "";
}

function setChecked(id, checked) {
  const el = $(id);
  if (!el) {
    warnMissing(id);
    return;
  }
  el.checked = checked;
}

function isChecked(id) {
  const el = $(id);
  if (!el) {
    warnMissing(id);
    return false;
  }
  return Boolean(el.checked);
}

function addClass(id, className) {
  const el = $(id);
  if (!el) {
    warnMissing(id);
    return;
  }
  el.classList.add(className);
}

function removeClass(id, className) {
  const el = $(id);
  if (!el) {
    warnMissing(id);
    return;
  }
  el.classList.remove(className);
}

function setStyleProperty(id, property, value) {
  const el = $(id);
  if (!el) {
    warnMissing(id);
    return;
  }
  el.style.setProperty(property, value);
}

function on(id, eventName, handler) {
  const el = $(id);
  if (!el) {
    warnMissing(id);
    return;
  }
  el.addEventListener(eventName, handler);
}

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function pretty(data) {
  return JSON.stringify(data, null, 2);
}

function setVisible(id, visible) {
  const node = $(id);
  if (!node) {
    warnMissing(id);
    return;
  }
  node.classList.toggle("hidden", !visible);
}

function setLoading(btn, loading, text) {
  if (!btn) return;
  btn.disabled = loading;
  btn.dataset.original = btn.dataset.original || btn.textContent;
  btn.classList.toggle("loading", loading);
  btn.textContent = loading ? text : btn.dataset.original;
}

function validateInputs() {
  const hasResumeFile = Boolean($("resumeFile")?.files?.[0]);
  const hasResumeText = Boolean(getValue("resumeText").trim());
  const hasJdText = Boolean(getValue("jdText").trim());

  if (!hasResumeFile && !hasResumeText) {
    return "请先上传简历或粘贴简历文本";
  }
  if (!hasJdText) {
    return "请先输入岗位 JD";
  }
  return "";
}

function showStatus(message, type = "error") {
  const node = $("statusMessage");
  if (!node) return;
  setText("statusMessage", message);
  node.className = `status-message ${type}`;
}

function clearStatus() {
  const node = $("statusMessage");
  if (!node) return;
  setText("statusMessage", "");
  node.className = "status-message hidden";
}

function hasItems(values) {
  return Array.isArray(values) && values.length > 0;
}

function unique(values) {
  return [...new Set((values || []).filter(Boolean))];
}

async function api(path, options = {}) {
  const res = await fetch(path, options);
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.detail || "请求失败");
  return data;
}

function resolveTheme(theme) {
  if (theme === "system") {
    return window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
  }
  return theme === "dark" ? "dark" : "light";
}

function applyTheme(theme = state.themeMode) {
  state.themeMode = theme;
  const resolved = resolveTheme(theme);
  const root = document.documentElement;
  root.dataset.themeMode = theme;
  root.dataset.theme = resolved;
  root.style.colorScheme = resolved;
  const select = $("themeModeSelect");
  if (select) select.value = theme;
}

function setThemeMode(theme) {
  localStorage.setItem("theme-mode", theme);
  applyTheme(theme);
}

function updateWorkflow(message) {
  setText("workflowStatus", message);
}

function chipList(values, emptyText = "暂无") {
  if (!hasItems(values)) return `<span class="empty-state">${escapeHtml(emptyText)}</span>`;
  return values.map((value) => `<span class="chip">${escapeHtml(value)}</span>`).join("");
}

function listItems(values, emptyText = "暂无") {
  if (!hasItems(values)) return `<div class="empty-state">${escapeHtml(emptyText)}</div>`;
  return `<ul>${values.map((item) => `<li>${escapeHtml(item)}</li>`).join("")}</ul>`;
}

function renderOptionalChips(cardId, contentId, values) {
  setVisible(cardId, hasItems(values));
  if (hasItems(values)) setHtml(contentId, chipList(values));
}

function renderOptionalList(cardId, contentId, values) {
  setVisible(cardId, hasItems(values));
  if (hasItems(values)) setHtml(contentId, listItems(values));
}

function copyText(text, success = "已复制") {
  navigator.clipboard.writeText(text).then(() => {
    showStatus(success, "warning");
    setTimeout(clearStatus, 1600);
  }).catch(() => alert("复制失败，请手动选择文本复制"));
}

function section(title, body) {
  return `<section class="sub-card"><h4>${escapeHtml(title)}</h4>${body}</section>`;
}

function pickEducation(resume) {
  const first = resume?.education?.[0];
  if (!first) return "未识别";
  return [first.school, first.major, first.degree].filter(Boolean).join(" / ") || "未识别";
}

function normalizeModelName(model) {
  if (!model) return "规则引擎";
  if (model.toLowerCase() === "kimi-k2.5") return "Kimi K2.5";
  return model;
}

function limitTechForResume(skills = []) {
  const frameworks = ["FastAPI", "Flask", "Django", "Spring Boot", "Express", "Vue", "React"];
  const databases = ["MySQL", "SQLite", "PostgreSQL", "MongoDB", "Redis"];
  const tools = ["Docker", "Git", "Linux", "RESTful API", "LangChain"];
  const picked = [];
  const framework = skills.find((item) => frameworks.some((fw) => String(item).toLowerCase() === fw.toLowerCase()));
  const database = skills.find((item) => databases.some((db) => String(item).toLowerCase() === db.toLowerCase()));
  const aux = skills.filter((item) => tools.some((tool) => String(item).toLowerCase() === tool.toLowerCase())).slice(0, 2);
  if (framework) picked.push(framework);
  if (database && !picked.includes(database)) picked.push(database);
  aux.forEach((item) => {
    if (!picked.includes(item)) picked.push(item);
  });
  return picked;
}

function existingRelevantSkills(report, project) {
  const resumeSkills = new Set((report.resume?.skills || []).map((item) => String(item).toLowerCase()));
  const projectSkills = new Set((project?.tech_stack || []).map((item) => String(item).toLowerCase()));
  const jdSkills = [...(report.jd?.required_skills || []), ...(report.jd?.bonus_skills || [])];
  const matched = jdSkills.filter((skill) => {
    const key = String(skill).toLowerCase();
    return resumeSkills.has(key) || projectSkills.has(key);
  });
  return limitTechForResume(unique([...(project?.tech_stack || []), ...matched, ...(report.matched_keywords || [])]));
}

function rewriteSentence(report, item, index) {
  const project = report.resume?.projects?.[index];
  const skills = existingRelevantSkills(report, project);
  const skillText = skills.length ? `，使用 ${skills.join("、")}` : "";
  const name = project?.name || "项目";
  const original = item?.original || project?.description?.[0] || "参与项目开发。";
  const improved = project
    ? `负责${name}中与个人职责相关的功能开发${skillText}，完成需求拆解、核心实现、联调测试和问题修复，并用功能数量、接口数量或上线结果补充产出。`
    : "如果没有相关经历，建议先补充一个真实课程项目或个人项目，再写清技术栈、个人职责、实现模块和可验证结果。";
  return {
    original,
    improved,
    reason: item?.reason || "保留真实经历，只增强职责、动作和结果，不把未做过的技术写进经历。",
  };
}

function buildResumeBullets(report) {
  const projects = report.resume?.projects || [];
  if (!projects.length) {
    return [
      "建议补充 1 个真实课程项目或个人项目，围绕岗位要求完成可运行功能，并保留 GitHub、截图或部署地址。",
      "项目描述中写清个人负责的模块、使用的真实技术、遇到的问题和最终结果，避免写成“参与开发”。",
      "如果岗位要求某项技术但自己没有做过，先通过小项目补齐实践，再写入简历。",
    ];
  }
  const bullets = [];
  projects.slice(0, 2).forEach((project) => {
    const skills = existingRelevantSkills(report, project);
    const skillText = skills.length ? `，使用 ${skills.join("、")}` : "";
    const name = project.name || "项目";
    bullets.push(`负责${name}的核心功能开发${skillText}，完成需求拆解、模块实现、接口联调和问题修复。`);
    bullets.push(`围绕${name}整理业务流程和数据结构，补充测试记录、部署方式或运行截图，提升项目可信度。`);
  });
  const missing = report.missing_keywords || [];
  if (missing.length) {
    bullets.push(`针对岗位仍缺少的 ${missing.slice(0, 3).join("、")}，建议通过真实练习项目补齐后再写入简历。`);
  }
  return unique(bullets).slice(0, 5);
}

function classifyMissingKeywords(report) {
  const missing = report.missing_keywords || [];
  const required = new Set((report.jd?.required_skills || []).map((item) => String(item).toLowerCase()));
  const bonus = new Set((report.jd?.bonus_skills || []).map((item) => String(item).toLowerCase()));
  const backend = ["fastapi", "flask", "django", "spring boot", "express"];
  const database = ["mysql", "sqlite", "postgresql", "mongodb"];
  const priority = [];
  const optional = [];
  const later = [];

  missing.forEach((item) => {
    const key = String(item).toLowerCase();
    if (required.has(key)) priority.push(item);
    else if (bonus.has(key)) optional.push(item);
    else if (backend.includes(key) || database.includes(key)) later.push(`${item}（同类技术二选一即可）`);
    else optional.push(item);
  });

  return { priority: priority.slice(0, 5), optional: optional.slice(0, 5), later: later.slice(0, 5) };
}

function renderKeywordTiers(report) {
  const tiers = classifyMissingKeywords(report);
  setHtml("missingKeywordsTiers", [
    ["优先补充", tiers.priority],
    ["可选补充", tiers.optional],
    ["暂时不急", tiers.later],
  ].map(([title, values]) => `
    <div class="keyword-tier">
      <h4>${title}</h4>
      <div class="chip-list">${chipList(values, "暂无")}</div>
    </div>
  `).join(""));
}

function buildResultParts(report) {
  const matched = report.matched_keywords || [];
  const missing = report.missing_keywords || [];
  const weaknesses = report.complete_report?.major_weaknesses || [];
  const level = report.delivery_level || "等待分析";
  const reason = [
    matched.length ? `已命中 ${matched.slice(0, 5).join("、")} 等关键词` : "岗位关键词命中较少",
    weaknesses.length ? weaknesses[0] : "",
    missing.length ? `主要缺口是 ${missing.slice(0, 4).join("、")}` : "暂未发现明显关键词缺口",
  ].filter(Boolean).join("；");
  const nextStep = missing.length
    ? `先补充 ${missing.slice(0, 3).join("、")} 的真实项目证据，再投递更稳。`
    : "优先优化项目结果表达，补充可验证数据后再投递。";
  return { conclusion: level, reason, nextStep };
}

function renderResumeCards(resume) {
  if (!resume) return;
  setHtml("resumeCards", `
    <div class="sub-card">
      <h4>简历摘要</h4>
      <p>姓名：${escapeHtml(resume.name || "未识别")}</p>
      <p>学历：${escapeHtml(pickEducation(resume))}</p>
      <p>技能数：${resume.skills?.length || 0} 项</p>
      <p>项目数：${resume.projects?.length || 0} 个</p>
      <p>实习经历：${resume.internships?.length ? `${resume.internships.length} 段` : "未识别"}</p>
    </div>
    <div class="sub-card">
      <h4>技能关键词</h4>
      <div class="chip-list">${chipList(resume.skills, "未识别到技能")}</div>
    </div>
  `);
  setText("resumeJson", pretty(resume));
}

function renderJdCards(jd) {
  if (!jd) return;
  setHtml("jdCards", `
    <div class="sub-card">
      <h4>岗位摘要</h4>
      <p>岗位名称：${escapeHtml(jd.job_title || "目标岗位")}</p>
      <p>学历要求：${escapeHtml(jd.education_requirement || "未明确")}</p>
      <p>必备技能：${jd.required_skills?.length || 0} 项</p>
      <p>加分技能：${jd.bonus_skills?.length || 0} 项</p>
      <p>经验要求：${jd.project_requirements?.length ? "已识别" : "未明确"}</p>
    </div>
    <div class="sub-card"><h4>必备技能</h4><div class="chip-list">${chipList(jd.required_skills, "未识别到必备技能")}</div></div>
    <div class="sub-card"><h4>加分技能</h4><div class="chip-list">${chipList(jd.bonus_skills, "未识别到加分技能")}</div></div>
  `);
  setText("jdJson", pretty(jd));
}

function renderSuggestions(report) {
  const rewriteRows = (report.sentence_rewrites || []).map((item, index) => rewriteSentence(report, item, index));
  const rewriteHtml = rewriteRows.map((item, index) => {
    const copyPayload = `原句：${item.original}\n优化后：${item.improved}\n优化原因：${item.reason}`;
    return `
      <article class="rewrite-card">
        <div class="rewrite-head">
          <strong>修改建议 ${index + 1}</strong>
          <button class="btn copy-one-btn" data-copy="${escapeHtml(copyPayload)}">复制该条</button>
        </div>
        <div class="rewrite-block"><h4>原句</h4><p>${escapeHtml(item.original)}</p></div>
        <div class="rewrite-block"><h4>优化后</h4><p class="improved">${escapeHtml(item.improved)}</p></div>
        <div class="rewrite-block"><h4>优化原因</h4><p class="muted">${escapeHtml(item.reason)}</p></div>
      </article>
    `;
  }).join("");

  setHtml("sentenceRewrites", rewriteHtml
    ? `<div class="rewrite-list">${rewriteHtml}</div>`
    : `<div class="empty-state">暂无可改写句子。建议先补充项目经历或职责描述。</div>`);

  document.querySelectorAll(".copy-one-btn").forEach((btn) => {
    btn.addEventListener("click", () => copyText(btn.dataset.copy || "", "该条建议已复制"));
  });

  setHtml("suggestions", (report.suggestions || []).map((item) => `
    <article class="sub-card">
      <h4>${escapeHtml(item.category || "修改建议")}</h4>
      ${item.problem ? `<p>${escapeHtml(item.problem)}</p>` : ""}
      ${item.suggestion ? `<p>${escapeHtml(item.suggestion)}</p>` : ""}
      ${item.example ? `<p class="muted">${escapeHtml(item.example)}</p>` : ""}
    </article>
  `).join(""));

  const bullets = buildResumeBullets(report);
  setVisible("optimizedCard", bullets.length > 0);
  setHtml("optimized", `<ul>${bullets.map((item) => `<li>${escapeHtml(item)}</li>`).join("")}</ul>`);
}

function renderCompleteReport(report) {
  const full = report.complete_report || {};
  setText("reportLevelBadge", report.delivery_level || "未生成");
  setHtml("completeReport", `
    <details open><summary>岗位匹配总评</summary><div class="report-panel"><p>${escapeHtml(full.overall_review || report.summary || "暂无总评")}</p></div></details>
    <details><summary>简历优势</summary><div class="report-panel">${listItems(full.resume_strengths)}</div></details>
    <details><summary>主要短板</summary><div class="report-panel">${listItems(full.major_weaknesses)}</div></details>
    <details><summary>修改建议</summary><div class="report-panel">${listItems(full.project_rewrite_suggestions || buildResumeBullets(report))}</div></details>
    <details><summary>技能补强路线</summary><div class="report-panel">${listItems(full.skill_improvement_plan)}</div></details>
    <details><summary>投递建议</summary><div class="report-panel">${listItems(full.delivery_advice)}</div></details>
  `);
}

function renderReport(report) {
  state.report = report;
  setVisible("preAnalysisHint", false);
  setVisible("resultSection", true);
  setVisible("analysisSection", true);
  setVisible("suggestionSection", true);
  setVisible("primaryReportActions", true);

  renderResumeCards(report.resume);
  renderJdCards(report.jd);

  setText("totalScore", report.score?.total_score ?? "--");
  setStyleProperty("scoreRing", "--score", report.score?.total_score ?? 0);
  setText("skillScore", report.score?.skill_score ?? "--");
  setText("projectScore", report.score?.project_score ?? "--");
  setText("internScore", report.score?.internship_score ?? "--");
  setText("educationScore", report.score?.education_score ?? "--");
  setText("exprScore", report.score?.expression_score ?? "--");
  setText("deliveryLevel", report.delivery_level || "--");
  const resultParts = buildResultParts(report);
  setText("resultConclusion", resultParts.conclusion);
  setText("resultReason", resultParts.reason);
  setText("resultNextStep", resultParts.nextStep);

  renderOptionalList("majorWeaknessesCard", "majorWeaknesses", report.complete_report?.major_weaknesses);
  renderOptionalChips("matchedKeywordsCard", "matchedKeywords", report.matched_keywords);
  renderOptionalChips("missingKeywordsCard", "missingKeywords", report.missing_keywords);
  renderKeywordTiers(report);
  renderSuggestions(report);
  renderCompleteReport(report);
}

async function parseResume() {
  const file = $("resumeFile")?.files?.[0];
  if (file) {
    const form = new FormData();
    form.append("file", file);
    try {
      state.resume = await api("/api/resume/parse", { method: "POST", body: form });
    } catch (err) {
      throw new Error(`文件解析失败：${err.message}`);
    }
  } else {
    const text = getValue("resumeText").trim();
    if (!text) throw new Error("未上传简历或未粘贴简历文本");
    const form = new FormData();
    form.append("resume_text", text);
    state.resume = await api("/api/resume/parse-text", { method: "POST", body: form });
  }
  renderResumeCards(state.resume);
}

async function analyzeJd() {
  const text = getValue("jdText").trim();
  if (!text) throw new Error("未输入 JD");
  const form = new FormData();
  form.append("jd_text", text);
  state.jd = await api("/api/jd/analyze", { method: "POST", body: form });
  renderJdCards(state.jd);
}

async function match() {
  const btn = $("matchBtn");
  clearStatus();

  const validationMessage = validateInputs();
  if (validationMessage) {
    updateWorkflow(validationMessage);
    showStatus(validationMessage, "error");
    setLoading(btn, false);
    return;
  }

  setLoading(btn, true, "正在生成报告...");
  setVisible("preAnalysisHint", true);
  setVisible("resultSection", false);
  setVisible("analysisSection", false);
  setVisible("suggestionSection", false);
  setVisible("primaryReportActions", false);
  try {
    if (state.settings && !state.settings.has_api_key) {
      showStatus("API Key 未配置：当前将使用规则引擎生成报告。如需模型增强，请在设置中填写 API Key。", "warning");
    }
    updateWorkflow("AI 正在分析简历与岗位匹配度，请稍候...");
    await parseResume();
    await analyzeJd();
    const report = await api("/api/analyze", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ resume: state.resume, jd: state.jd }),
    });
    renderReport(report);
    await loadHistory();
    updateWorkflow("分析完成，已生成匹配报告。");
    showStatus("分析完成，已生成匹配报告。", "success");
  } catch (err) {
    const message = err.message || "模型调用失败，请检查模型、URL 或 API Key 设置。";
    const friendly = message.includes("Failed to fetch") || message.includes("NetworkError")
      ? "模型调用失败，请检查接口 URL、API Key 或网络连接。"
      : message;
    updateWorkflow("分析失败，请检查输入内容或 API 设置。");
    showStatus(friendly, "error");
  } finally {
    setLoading(btn, false);
  }
}

function fillSamples() {
  setValue("resumeText", `张三
13800000000 | demo@example.com
教育经历
某某大学 软件工程 本科 2022-2026
专业课程：数据结构、数据库系统、计算机网络、操作系统
专业技能：Python、FastAPI、Vue、MySQL、SQLite、Git、Linux
项目经历
校园二手交易平台
负责后端接口开发，使用 FastAPI 实现商品发布、用户登录、订单管理等 RESTful API。
使用 SQLite 设计用户表、商品表和订单表，并完成接口测试。
使用 Docker 部署后端服务，配合 Vue 前端完成联调。
AI 简历优化系统
负责简历解析、岗位 JD 分析和固定公式评分模块，使用 Python + FastAPI 开发接口。
自我评价
喜欢 Web 后端开发，能够独立完成课程项目，重视接口设计、数据库建模和部署实践。`);
}

function fillJdSample() {
  setValue("jdText", `后端开发实习生
岗位职责：
1. 参与 Web 后端服务开发，负责接口设计、数据库表设计和业务逻辑实现。
2. 与前端协作完成 RESTful API 联调，参与测试和部署。
任职要求：
1. 本科及以上学历，计算机相关专业优先。
2. 熟悉 Python，了解 FastAPI / Flask / Django 任一框架。
3. 熟悉 SQL，能够使用 MySQL 或 PostgreSQL 完成基本数据建模。
4. 熟悉 Git、Linux 基础命令。
加分项：
1. 有 Docker、Redis、LangChain 或 AI 应用开发经验。
2. 有完整 Web 项目或开源项目经验。`);
}

async function loadSettings() {
  const settings = await api("/api/settings");
  state.settings = settings;
  setValue("settingModel", settings.model || "");
  setValue("settingBaseUrl", settings.base_url || "");
  setValue("settingApiKey", "");
  setChecked("clearApiKey", false);
  setText("apiKeyHint", settings.has_api_key
    ? `已保存：${settings.api_key_masked}`
    : "当前未保存 API Key，不配置时使用规则引擎。");
  applyTheme(state.themeMode);
}

async function saveSettings() {
  const btn = $("saveSettingsBtn");
  setLoading(btn, true, "保存中...");
  try {
    const settings = await api("/api/settings", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        model: getValue("settingModel").trim(),
        base_url: getValue("settingBaseUrl").trim(),
        api_key: getValue("settingApiKey").trim(),
        theme: state.themeMode,
        clear_api_key: isChecked("clearApiKey"),
      }),
    });
    state.settings = settings;
    addClass("settingsModal", "hidden");
    await loadSettings();
    await health();
  } catch (err) {
    alert(err.message);
  } finally {
    setLoading(btn, false);
  }
}

async function health() {
  try {
    const data = await api("/api/health");
    setText("health", data.ai_enabled ? normalizeModelName(data.model) : "规则引擎");
  } catch {
    setText("health", "未连接");
  }
}

function mergeHistory(items) {
  const map = new Map();
  items.forEach((item) => {
    const key = `${item.job_title || "目标岗位"}|${item.total_score}|${item.delivery_level || ""}`;
    const existing = map.get(key);
    if (existing) {
      existing.count += 1;
      if ((item.created_at || "") > (existing.created_at || "")) {
        existing.id = item.id;
        existing.created_at = item.created_at;
      }
    } else {
      map.set(key, { ...item, count: 1 });
    }
  });
  return [...map.values()].sort((a, b) => String(b.created_at || "").localeCompare(String(a.created_at || "")));
}

async function loadHistory() {
  try {
    if (state.historyHidden) {
      setHtml("historyList", `<div class="empty-state">历史记录已在本页隐藏，刷新页面后可重新加载。</div>`);
      return;
    }
    const data = await api(`/api/reports?limit=${state.historyExpanded ? 100 : 20}`);
    const merged = mergeHistory(data.items || []);
    const items = state.historyExpanded ? merged : merged.slice(0, 3);
    setHtml("historyList", items.length
      ? `
        <table class="history-table">
          <thead><tr><th>岗位名称</th><th>总分</th><th>投递等级</th><th>最近时间</th><th>次数</th><th>查看报告</th></tr></thead>
          <tbody>
            ${items.map((item) => `
              <tr>
                <td>${escapeHtml(item.job_title || "目标岗位")}</td>
                <td>${escapeHtml(item.total_score)} 分</td>
                <td>${escapeHtml(item.delivery_level || "未评级")}</td>
                <td>${escapeHtml(item.created_at || "")}</td>
                <td>${item.count || 1}</td>
                <td><button class="btn view-report-btn" data-id="${escapeHtml(item.id)}">查看</button></td>
              </tr>
            `).join("")}
          </tbody>
        </table>
      `
      : `<div class="empty-state">暂无历史记录</div>`);
    document.querySelectorAll(".view-report-btn").forEach((btn) => {
      btn.addEventListener("click", () => viewHistoryReport(btn.dataset.id));
    });
  } catch {
    setHtml("historyList", `<div class="empty-state">历史记录加载失败</div>`);
  }
}

async function viewHistoryReport(id) {
  try {
    const report = await api(`/api/reports/${id}`);
    renderReport(report);
    updateWorkflow("已载入历史报告");
  } catch (err) {
    alert(err.message);
  }
}

function reportToMarkdown(report) {
  if (!report) return "";
  const full = report.complete_report || {};
  const lines = [
    "# JobFit AI 简历岗位匹配报告",
    "",
    `- 岗位：${report.jd?.job_title || "目标岗位"}`,
    `- 总分：${report.score?.total_score ?? "--"}`,
    `- 投递等级：${report.delivery_level || "--"}`,
    "",
    "## 匹配度总评",
    full.overall_review || report.summary || "",
    "",
    "## 主要短板",
    ...(full.major_weaknesses || []).map((x) => `- ${x}`),
    "",
    "## 命中关键词",
    (full.matched_keywords || report.matched_keywords || []).join("、"),
    "",
    "## 缺失关键词",
    (full.missing_keywords || report.missing_keywords || []).join("、"),
    "",
    "## 推荐简历写法",
    ...buildResumeBullets(report).map((x) => `- ${x}`),
    "",
    "## 技能补强路线",
    ...(full.skill_improvement_plan || []).map((x) => `- ${x}`),
    "",
    "## 投递建议",
    ...(full.delivery_advice || []).map((x) => `- ${x}`),
  ];
  return lines.join("\n");
}

function downloadText(filename, content, type) {
  if (!content) {
    alert("请先生成分析报告");
    return;
  }
  const blob = new Blob([content], { type });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}

function exportMarkdown() {
  downloadText("jobfit-ai-report.md", reportToMarkdown(state.report), "text/markdown;charset=utf-8");
}

function exportJson() {
  downloadText("jobfit-ai-report.json", state.report ? pretty(state.report) : "", "application/json;charset=utf-8");
}

async function copyReport() {
  const content = reportToMarkdown(state.report);
  if (!content) {
    alert("请先生成分析报告");
    return;
  }
  await navigator.clipboard.writeText(content);
  alert("建议内容已复制");
}

function openFullReport() {
  const details = $("advancedDetails");
  if (details) {
    details.open = true;
    $("completeReport")?.scrollIntoView({ behavior: "smooth", block: "start" });
  }
}

function initDebugVisibility() {
  const enabled = new URLSearchParams(location.search).get("debug") === "1" || localStorage.getItem("debug-mode") === "1";
  setVisible("debugArea", enabled);
}

window.matchMedia("(prefers-color-scheme: dark)").addEventListener("change", () => {
  if (state.themeMode === "system") applyTheme("system");
});

on("themeModeSelect", "change", (event) => setThemeMode(event.target.value));
on("matchBtn", "click", match);
on("sampleResumeBtn", "click", fillSamples);
on("sampleJdBtn", "click", fillJdSample);
on("openSettingsBtn", "click", () => removeClass("settingsModal", "hidden"));
on("closeSettingsBtn", "click", () => addClass("settingsModal", "hidden"));
on("settingsModal", "click", (event) => {
  if (event.target.id === "settingsModal") addClass("settingsModal", "hidden");
});
on("saveSettingsBtn", "click", saveSettings);
on("debugToggle", "change", (event) => {
  const panel = $("debugPanel");
  if (!panel) {
    warnMissing("debugPanel");
    return;
  }
  panel.classList.toggle("hidden", !event.target.checked);
});
on("refreshHistoryBtn", "click", () => {
  state.historyHidden = false;
  loadHistory();
});
on("showAllHistoryBtn", "click", () => {
  state.historyExpanded = true;
  loadHistory();
});
on("clearHistoryBtn", "click", async () => {
  if (!confirm("确定清空全部历史记录吗？")) return;
  await api("/api/reports", { method: "DELETE" });
  state.historyHidden = false;
  state.historyExpanded = false;
  await loadHistory();
});
on("copyReportBtn", "click", copyReport);
on("exportMarkdownBtn", "click", exportMarkdown);
on("exportJsonBtn", "click", exportJson);
on("viewFullReportBtn", "click", openFullReport);

applyTheme(state.themeMode);
initDebugVisibility();
loadSettings().catch(() => applyTheme(state.themeMode));
health();
