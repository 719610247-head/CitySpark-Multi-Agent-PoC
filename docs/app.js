"use strict";

const number = (value) => Number(value).toFixed(1);

function configureSourceLink() {
  const link = document.querySelector("#source-link");
  if (window.location.hostname.endsWith(".github.io")) {
    const owner = window.location.hostname.split(".")[0];
    link.href = `https://github.com/${owner}/CitySpark-Multi-Agent-PoC`;
    link.textContent = "GitHub 源码";
  }
}

function renderResult(result) {
  document.querySelector("#potential-score").textContent = number(result.potential_score);
  document.querySelector("#capacity-score").textContent = number(result.carrying_capacity_score);
  document.querySelector("#risk-score").textContent = number(result.overload_risk_score);
  document.querySelector("#city-stage").textContent = result.city_stage;
  document.querySelector("#final-decision").textContent = result.final_decision;
  document.querySelector("#run-meta").textContent = `${result.city} · ${result.data_type} · ${result.version}`;

  const flags = document.querySelector("#flags");
  flags.replaceChildren(...result.conflict_flags.map((flag) => {
    const item = document.createElement("span");
    item.className = "flag";
    item.title = flag.explanation;
    item.textContent = `${flag.code} · ${flag.explanation}`;
    return item;
  }));

  const evidence = document.querySelector("#evidence-chain");
  evidence.replaceChildren(...result.evidence_chain.map((step) => {
    const item = document.createElement("li");
    const agent = document.createElement("strong");
    agent.textContent = `${step.agent} · `;
    item.append(agent, document.createTextNode(step.finding));
    return item;
  }));

  const scenarios = document.querySelector("#scenario-grid");
  scenarios.replaceChildren(...result.scenario_analysis.map((scenario) => {
    const card = document.createElement("article");
    card.className = `scenario-card ${scenario.scenario_id}`;
    card.innerHTML = `
      <h3>${scenario.scenario_name}</h3>
      <div class="scenario-numbers">
        <div><strong>${number(scenario.adjusted_potential)}</strong><span>调整后潜力</span></div>
        <div><strong>${number(scenario.adjusted_carrying_pressure)}</strong><span>承载压力</span></div>
        <div><strong>${number(scenario.overload_risk)}</strong><span>过载风险</span></div>
      </div>
      <p>${scenario.recommendation}</p>
    `;
    return card;
  }));
}

function renderBacktest(result) {
  document.querySelector("#case-count").textContent = result.case_count;
  document.querySelector("#stage-agreement").textContent = `${number(result.stage_agreement)}%`;
  document.querySelector("#potential-mae").textContent = number(result.potential_mae);
}

async function loadData() {
  const [resultResponse, backtestResponse] = await Promise.all([
    fetch("data/result.json"),
    fetch("data/backtest_result.json"),
  ]);
  if (!resultResponse.ok || !backtestResponse.ok) {
    throw new Error("无法读取 docs/data 下的结构化结果");
  }
  renderResult(await resultResponse.json());
  renderBacktest(await backtestResponse.json());
}

configureSourceLink();
loadData().catch((error) => {
  document.querySelector("#run-meta").textContent = `数据加载失败：${error.message}`;
  console.error(error);
});
