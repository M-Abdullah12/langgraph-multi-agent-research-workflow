const form = document.querySelector("#workflow-form");
const textarea = document.querySelector("#query");
const submitButton = document.querySelector("#submit");
const statusText = document.querySelector("#status");
const workspace = document.querySelector("#workspace");
const timeline = document.querySelector("#timeline");
const outputs = document.querySelector("#agent-outputs");
const finalCard = document.querySelector("#final-card");
const finalResponse = document.querySelector("#final-response");
const references = document.querySelector("#references");
const cycleCount = document.querySelector("#cycle-count");

const agentNames = {
  research: "Research Agent",
  analysis: "Analysis Agent",
  critic: "Critic Agent",
  writer: "Writer Agent",
};
let sourceUrls = new Set();
let activeActivities = new Map();

function renderText(text) {
  return String(text || "");
}

function createActivity(agent, message, className) {
  const item = document.createElement("li");
  item.className = className;
  const dot = document.createElement("span");
  dot.className = "dot";
  const content = document.createElement("div");
  const title = document.createElement("strong");
  title.textContent = agentNames[agent] || agent;
  const description = document.createElement("p");
  description.textContent = message || "Completed.";
  content.append(title, description);
  item.append(dot, content);
  timeline.append(item);
  return { item, description };
}

function startActivity(agent) {
  const activity = createActivity(agent, "Working…", "active");
  activeActivities.set(agent, activity);
  statusText.textContent = `${agentNames[agent] || agent} is working…`;
}

function finishActivity(agent, message) {
  const activity = activeActivities.get(agent);
  if (!activity) {
    createActivity(agent, message || "Completed.", "done");
    return;
  }
  activity.description.textContent = message || "Completed.";
  activity.item.className = "done";
  activeActivities.delete(agent);
}

function setOutput(agent, text) {
  if (!text) return;
  let card = document.querySelector(`[data-agent="${agent}"]`);
  if (!card) {
    card = document.createElement("article");
    card.className = "agent-card";
    card.dataset.agent = agent;
    const heading = document.createElement("h3");
    heading.textContent = agentNames[agent] || agent;
    const body = document.createElement("p");
    card.append(heading, body);
    outputs.append(card);
  }
  card.querySelector("p").textContent = renderText(text);
}

function updateSources(sources) {
  if (!Array.isArray(sources)) return;
  for (const source of sources) {
    if (!source.url || sourceUrls.has(source.url)) continue;
    sourceUrls.add(source.url);
    const link = document.createElement("a");
    link.href = source.url;
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    link.textContent = source.title || source.url;
    references.append(link);
  }
}

function handleNode(event) {
  if (event.type === "agent_started") {
    startActivity(event.agent);
    return;
  }
  const agent = event.node;
  const data = event[agent] || event;
  const logs = data.logs || [];
  let message = logs.length ? logs[logs.length - 1].message : "Completed.";
  if (agent === "critic") {
    if (data.critic_action && data.critic_action !== "approve") {
      message += ` (handoff → ${data.critic_action.replace("request_", "")})`;
    } else {
      message += " (approved)";
    }
    cycleCount.textContent = `${data.revision_count || 0} revision${data.revision_count === 1 ? "" : "s"}`;
  }
  finishActivity(agent, message);
  if (agent === "research") {
    setOutput("research", data.research_findings);
    updateSources(data.sources);
  } else if (agent === "analysis") {
    setOutput("analysis", data.analysis);
  } else if (agent === "critic") {
    setOutput("critic", data.criticism);
  } else if (agent === "writer") {
    finalResponse.textContent = renderText(data.final_response);
    finalCard.hidden = false;
  }
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (!form.reportValidity()) return;
  timeline.replaceChildren();
  outputs.replaceChildren();
  references.replaceChildren();
  finalCard.hidden = true;
  sourceUrls = new Set();
  activeActivities = new Map();
  workspace.hidden = false;
  submitButton.disabled = true;
  statusText.textContent = "Agents are collaborating…";
  try {
    const response = await fetch("/api/workflow", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ query: textarea.value }),
    });
    if (!response.ok) {
      const error = await response.json().catch(() => ({}));
      throw new Error(error.detail || `Request failed (${response.status})`);
    }
    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";
    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split("\n");
      buffer = lines.pop();
      for (const line of lines) {
        if (!line.trim()) continue;
        const eventData = JSON.parse(line);
        if (eventData.node === "error") throw new Error(eventData.message);
        if (eventData.node === "complete") continue;
        handleNode(eventData);
      }
    }
    statusText.textContent = "Workflow complete";
  } catch (error) {
    statusText.textContent = `Workflow stopped: ${error.message}`;
    createActivity("error", error.message, "done");
  } finally {
    submitButton.disabled = false;
  }
});
