const state = {
  catalog: null,
  providers: {},
  provider: "copilot",
  group: "__all__",
  topics: [],
  index: 0,
  progress: {topics: {}, quiz: {}}
};

const byId = (id) => document.getElementById(id);

async function request(path, options = {}) {
  const response = await fetch(path, options);
  if (!response.ok) throw new Error((await response.text()) || response.statusText);
  return response.json();
}

function toast(message) {
  const element = byId("toast");
  element.textContent = message;
  element.classList.add("show");
  setTimeout(() => element.classList.remove("show"), 1800);
}

function filteredTopics() {
  const query = byId("search").value.trim().toLowerCase();
  return state.catalog.topics.filter(topic =>
    topic.provider === state.provider &&
    (state.group === "__all__" || topic.group === state.group) &&
    (!query || `${topic.title} ${topic.group} ${topic.concept} ${topic.usage}`.toLowerCase().includes(query))
  );
}

function renderTopicList() {
  state.topics = filteredTopics();
  state.index = Math.min(state.index, Math.max(0, state.topics.length - 1));
  const list = byId("topics");
  list.replaceChildren(...state.topics.map((topic, index) => {
    const button = document.createElement("button");
    const key = `${topic.provider}:${topic.id}`;
    button.className = `topic ${index === state.index ? "active" : ""}`;
    button.textContent = `${state.progress.topics[key] ? "✓ " : ""}${topic.title}`;
    button.onclick = () => {
      state.index = index;
      renderTopicList();
    };
    return button;
  }));
  const studied = state.topics.filter(topic => state.progress.topics[`${topic.provider}:${topic.id}`]).length;
  byId("progress-summary").textContent = `${studied}/${state.topics.length} studied in this view`;
  renderLesson();
}

function renderLesson() {
  const topic = state.topics[state.index];
  if (!topic) {
    byId("empty-state").hidden = false;
    byId("lesson-content").hidden = true;
    byId("topic-position").textContent = "No results";
    document.title = "No matching topic — AI Certification Academy";
    byId("example").textContent = "";
    return;
  }
  byId("empty-state").hidden = true;
  byId("lesson-content").hidden = false;
  const provider = state.providers[topic.provider];
  byId("level").textContent = topic.level;
  byId("provider-pill").textContent = provider.title.split(" - ")[0];
  byId("topic-position").textContent = `Topic ${state.index + 1} of ${state.topics.length}`;
  document.title = `${topic.title} — AI Certification Academy`;
  byId("group-title").textContent = topic.group;
  byId("title").textContent = topic.title;
  byId("concept").textContent = topic.concept;
  byId("usage").textContent = topic.usage;
  byId("scenario").textContent = topic.scenario;
  byId("exam-tip").textContent = topic.examTip;
  byId("example").textContent = topic.example;
  byId("official-source").href = topic.source;
  byId("official-source").textContent = `Official source: ${topic.sourceTitle}`;
  byId("previous").disabled = state.index === 0;
  byId("next").disabled = state.index >= state.topics.length - 1;
  renderQuiz(topic);
}

function renderQuiz(topic) {
  const quiz = topic.quiz;
  byId("question").textContent = quiz.question;
  byId("feedback").textContent = "";
  byId("answers").replaceChildren(...quiz.answers.map((answer, index) => {
    const button = document.createElement("button");
    button.className = "answer";
    button.textContent = answer;
    button.onclick = async () => {
      const result = await request("/api/quiz", {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify({provider: topic.provider, topicId: topic.id, selected: index})
      });
      [...byId("answers").children].forEach((node, position) => {
        node.disabled = true;
        if (position === quiz.correctIndex) node.classList.add("correct");
      });
      if (!result.correct) byId("answers").children[index].classList.add("wrong");
      byId("feedback").textContent = `${result.correct ? "Correct." : "Review."} ${result.rationale}`;
    };
    return button;
  }));
}

function updateGroups() {
  const groups = [...new Set(state.catalog.topics.filter(topic => topic.provider === state.provider).map(topic => topic.group))];
  byId("group").replaceChildren(...[["__all__", "All domains"], ...groups.map(group => [group, group])].map(([value, label]) => {
    const option = document.createElement("option");
    option.value = value;
    option.textContent = label;
    return option;
  }));
  state.group = "__all__";
  state.index = 0;
}

async function start() {
  const [catalog, progress] = await Promise.all([request("/api/catalog"), request("/api/progress")]);
  state.catalog = catalog;
  state.providers = catalog.providers;
  state.progress = progress;
  byId("provider").replaceChildren(...Object.entries(state.providers).map(([id, provider]) => {
    const option = document.createElement("option");
    option.value = id;
    option.textContent = provider.title;
    return option;
  }));
  updateProviderNote();
  updateGroups();
  renderTopicList();
}

function updateProviderNote() {
  const provider = state.providers[state.provider];
  byId("track-note").textContent = `${provider.kind}. ${provider.outline}`;
}

byId("provider").onchange = event => {
  state.provider = event.target.value;
  updateProviderNote();
  updateGroups();
  renderTopicList();
};
byId("group").onchange = event => { state.group = event.target.value; state.index = 0; renderTopicList(); };
byId("search").oninput = () => { state.index = 0; renderTopicList(); };
function clearFilters() {
  byId("search").value = "";
  state.group = "__all__";
  byId("group").value = "__all__";
  state.index = 0;
  renderTopicList();
}
byId("clear-filters").onclick = clearFilters;
byId("empty-clear").onclick = clearFilters;
byId("previous").onclick = () => { if (state.index > 0) { state.index--; renderTopicList(); } };
byId("next").onclick = () => { if (state.index < state.topics.length - 1) { state.index++; renderTopicList(); } };
byId("copy").onclick = async () => {
  const topic = state.topics[state.index];
  if (!topic) return;
  await navigator.clipboard.writeText(topic.example);
  toast("Example copied");
};
byId("studied").onclick = async () => {
  const topic = state.topics[state.index];
  if (!topic) return;
  state.progress = await request("/api/studied", {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify({provider: topic.provider, topicId: topic.id})
  });
  renderTopicList();
  toast("Studied progress recorded");
};
byId("quiz-reset").onclick = () => {
  const topic = state.topics[state.index];
  if (topic) renderQuiz(topic);
};
byId("sources").onclick = async () => {
  const dialog = byId("source-dialog");
  await renderSources(await request("/api/sources"));
  dialog.showModal();
};
byId("close-sources").onclick = () => byId("source-dialog").close();
byId("refresh-sources").onclick = async () => {
  byId("refresh-sources").disabled = true;
  byId("refresh-sources").textContent = "Checking…";
  try { await renderSources(await request("/api/refresh-sources", {method: "POST"})); }
  finally {
    byId("refresh-sources").disabled = false;
    byId("refresh-sources").textContent = "Refresh official URLs";
  }
};

async function renderSources(items) {
  const nodes = items.map(item => {
    const element = document.createElement("div");
    element.className = "source-row";
    const link = document.createElement("a");
    link.href = item.url;
    link.target = "_blank";
    link.rel = "noopener";
    link.textContent = item.title;
    const status = document.createElement("small");
    status.textContent = item.reachable === false
      ? ` — unavailable (${item.error})`
      : item.httpStatus
        ? ` — HTTP ${item.httpStatus}`
        : ` — reviewed ${item.lastReviewed}`;
    element.append(link, status);
    return element;
  });
  byId("source-results").replaceChildren(...nodes);
}


function renderLatestUpdates(items) {
  const cards = items.map(item => {
    const card = document.createElement("article");
    card.className = `latest-card ${item.online ? "online" : "fallback"}`;
    const heading = document.createElement("h3");
    const link = document.createElement("a");
    link.href = item.url; link.target = "_blank"; link.rel = "noopener"; link.textContent = item.title;
    heading.append(link);
    const status = document.createElement("strong");
    status.textContent = item.online ? "ONLINE" : "FALLBACK";
    const checked = document.createElement("p");
    checked.textContent = `Checked at: ${item.checkedAt || "not checked yet"}${item.fallbackSource ? ` · ${item.fallbackSource}` : ""}`;
    const changed = document.createElement("p");
    changed.textContent = `What changed: ${item.whatChanged || "No update signal available."}`;
    const why = document.createElement("p");
    why.textContent = `Why it matters: ${item.why}`;
    const next = document.createElement("p");
    next.textContent = `Learn next: ${item.learnNext}`;
    card.append(heading, status, checked, changed, why, next);
    if (item.error) { const error = document.createElement("small"); error.textContent = `Fallback detail: ${item.error}`; card.append(error); }
    if (item.limitation) { const limit = document.createElement("small"); limit.textContent = item.limitation; card.append(limit); }
    return card;
  });
  byId("latest-results").replaceChildren(...cards);
}

byId("latest-updates").onclick = async () => {
  const dialog = byId("latest-dialog");
  try { renderLatestUpdates(await request("/api/latest-updates")); dialog.showModal(); }
  catch (error) { toast(error.message); }
};
byId("close-latest").onclick = () => byId("latest-dialog").close();
byId("refresh-latest").onclick = async () => {
  const button = byId("refresh-latest");
  button.disabled = true; button.textContent = "Checking…";
  try { renderLatestUpdates(await request("/api/latest-updates/refresh", {method:"POST", headers:{"Content-Type":"application/json"}, body:"{}"})); }
  catch (error) { toast(error.message); }
  finally { button.disabled = false; button.textContent = "Check official URLs"; }
};

byId("quit").onclick = async () => {
  try { await request("/api/quit", {method: "POST"}); } catch (_) {}
  document.body.innerHTML = "<main style='display:block;padding:10vh;text-align:center'><h1>Academy closed</h1><p>You can close this tab.</p></main>";
};

start().catch(error => toast(error.message));
