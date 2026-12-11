// spec: cockpit/cockpit-calendario v0.9 — critérios 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17 e 18
// spec: consultor/consultor v2.65 — respostas parciais preservadas, timeout e cancelamento local
import { stateMarkup } from "./dom-utils.js";
import { runLocalConsultor } from "./webllm-client.js?v=192";
export function registerConsultorView({
  elements,
  api,
  formatMoney,
  formatDate,
  escapeHtml,
  emptyState,
  onNavigateToTransaction,
  onNavigateToPortfolio,
}) {
  const {
    cockpitCalendarPanel,
    cockpitCalendarMeta,
    consultorTabs,
    consultorAnalysesPanel,
    consultorHistoryPanel,
    consultorStatus,
    consultorCardGrid,
    consultorOutput,
    consultorHistoryList,
    consultorHistoryFilter,
    consultorHistoryRefreshButton,
    overdueReceivablesList,
    overduePayablesList,
    maturity30DaysList,
    maturity60DaysList,
  } = elements;
  let requestId = 0;
  let currentData = null;
  let consultorConfig = null;
  let consultorHistory = [];
  let consultorLoading = false;
  let runningAnalysisId = "";
  let localRunController = null;
  let selectedAnalysisId = "";
  let selectedPeriodWindow = "3m";
  let macroResearch = null;
  let activeConsultorTab = "analyses";
  let historyFilter = "";
  let loading = false;
  let error = "";

  function renderCalendar(force = false) {
    if (!cockpitCalendarPanel) {
      return;
    }
    if (!currentData || force) {
      loadCalendar();
    }
    if (!consultorConfig || force) {
      loadConsultor();
    }
    render();
  }

  async function loadConsultor() {
    consultorLoading = true;
    renderConsultor();
    try {
      const [config, history] = await Promise.all([
        api("/api/consultor/config"),
        api("/api/consultor/history?limit=20"),
      ]);
      consultorConfig = config;
      consultorHistory = history.history || [];
    } catch (err) {
      consultorConfig = { available: false, blocked_reason: "load_error", cards: [] };
      consultorHistory = [];
      if (consultorStatus) {
        consultorStatus.innerHTML = stateMarkup(err.message || "Falha ao carregar o Consultor.", { kind: "error" });
      }
    } finally {
      consultorLoading = false;
      renderConsultor();
    }
  }

  async function loadCalendar() {
    const callId = ++requestId;
    loading = true;
    error = "";
    render();
    try {
      const response = await api("/api/cockpit/calendar");
      if (callId !== requestId) {
        return;
      }
      currentData = response;
      loading = false;
    } catch (err) {
      if (callId !== requestId) {
        return;
      }
      loading = false;
      error = err.message || "Falha ao carregar dados do calendário.";
    }
    render();
  }

  function render() {
    if (!cockpitCalendarPanel) {
      return;
    }
    renderAIActiveBadge();
    renderConsultor();
    if (!currentData) {
      if (error) {
        setAllContainers(emptyState(error, true));
        return;
      }
      setAllContainers(emptyState("Consultando vencimentos e contas em atraso.", true, "loading"));
      return;
    }
    const cards = [
      {
        container: overdueReceivablesList,
        items: currentData.overdue_receivables || [],
        empty: "Nenhuma conta a receber atrasada.",
        totalsKey: "overdue_receivables_cents",
        renderItem: (item) => renderOverdueItem(item, "receivable"),
      },
      {
        container: overduePayablesList,
        items: currentData.overdue_payables || [],
        empty: "Nenhuma conta a pagar atrasada.",
        totalsKey: "overdue_payables_cents",
        renderItem: (item) => renderOverdueItem(item, "payable"),
      },
      {
        container: maturity30DaysList,
        items: currentData.maturity_30_days || [],
        empty: "Nenhum vencimento em 30 dias.",
        totalsKey: "maturity_30_days_cents",
        renderItem: (item) => renderMaturityItem(item),
      },
      {
        container: maturity60DaysList,
        items: currentData.maturity_60_days || [],
        empty: "Nenhum vencimento em 60 dias.",
        totalsKey: "maturity_60_days_cents",
        renderItem: (item) => renderMaturityItem(item),
      },
    ];
    cards.forEach((card) => {
      try {
        renderCalendarCard(card);
      } catch (err) {
        if (card.container) {
          card.container.innerHTML = "";
          card.container.append(emptyState(card.empty, true));
          const totalsEl = card.container.closest(".calendar-card")?.querySelector(".calendar-card-totals");
          if (totalsEl) {
            totalsEl.innerHTML = "";
          }
        }
      }
    });
  }

  function renderConsultor() {
    if (!consultorCardGrid || !consultorStatus) {
      return;
    }
    if (consultorLoading && !consultorConfig) {
      consultorStatus.innerHTML = stateMarkup("Preparando análises e calendário financeiro.", { kind: "loading" });
      consultorCardGrid.innerHTML = "";
      renderConsultorHistory();
      return;
    }
    const config = consultorConfig || {};
    consultorStatus.innerHTML = renderConsultorStatus(config);
    if (!config.available) {
      consultorCardGrid.innerHTML = "";
      if (consultorOutput) {
        consultorOutput.hidden = true;
        consultorOutput.innerHTML = "";
      }
      renderConsultorHistory();
      return;
    }
    const cards = config.cards || [];
    if (!cards.some((card) => card.analysis_id === selectedAnalysisId)) {
      selectedAnalysisId = cards[0]?.analysis_id || "";
    }
    const initialCard = cards.find((card) => card.analysis_id === selectedAnalysisId);
    if (initialCard?.requires_period_window) {
      const options = getPeriodWindowOptions(initialCard);
      const currentIsAllowed = options.some((option) => option.value === selectedPeriodWindow);
      if (!currentIsAllowed && options.length) {
        selectedPeriodWindow = options[0].value;
      }
    }
    consultorCardGrid.innerHTML = renderAnalysisSelector(cards);
    consultorCardGrid.querySelector("[data-consultor-analysis]")?.addEventListener("change", (event) => {
      selectedAnalysisId = event.target.value || "";
      const newCard = (consultorConfig?.cards || []).find((item) => item.analysis_id === selectedAnalysisId);
      const options = newCard?.requires_period_window ? getPeriodWindowOptions(newCard) : [];
      selectedPeriodWindow = options.length ? options[0].value : "3m";
      renderConsultor();
    });
    consultorCardGrid.querySelector("[data-consultor-period]")?.addEventListener("change", (event) => {
      selectedPeriodWindow = event.target.value || "3m";
    });
    consultorCardGrid.querySelectorAll("[data-consultor-run]").forEach((button) => {
      button.addEventListener("click", () => runAnalysis());
    });
    consultorCardGrid.querySelector("[data-consultor-cancel]")?.addEventListener("click", cancelAnalysis);
    renderConsultorHistory();
  }

  function setConsultorTab(tab) {
    const nextTab = tab === "history" ? "history" : "analyses";
    if (nextTab === activeConsultorTab) return;
    transitionView(() => {
      activeConsultorTab = nextTab;
      renderConsultorTabs();
    });
  }

  function renderConsultorTabs() {
    syncRovingTabState(consultorTabs, activeConsultorTab, (button) => button.dataset.consultorTab);
    if (consultorAnalysesPanel) {
      consultorAnalysesPanel.hidden = activeConsultorTab !== "analyses";
    }
    if (consultorHistoryPanel) {
      consultorHistoryPanel.hidden = activeConsultorTab !== "history";
    }
  }

  function renderConsultorStatus(config) {
    if (config.available) {
      return "";
    }
    const messages = {
      ai_not_configured: "Configure e ative a IA em Preferências > APIs para usar o Consultor.",
      consultor_disabled: "Ative o Consultor em Preferências > APIs para liberar as análises.",
      consent_required: "Aceite o consentimento de dados em Preferências > APIs para usar o Consultor.",
      load_error: "Não foi possível carregar o Consultor agora.",
    };
    return stateMarkup(messages[config.blocked_reason] || "Consultor indisponível.", { kind: "info" });
  }

  function renderAnalysisSelector(cards) {
    // spec: consultor/consultor v2.65 — critérios 8, 9 e 14
    // (o catálogo permanece fechado; a interface concentra a escolha em um
    // seletor e renderiza as opções de período declaradas pelo backend para
    // cada card que exige período — ralos usa 3/6/12/YTD; evolução do score
    // usa apenas 6/12 meses)
    const card = cards.find((item) => item.analysis_id === selectedAnalysisId);
    if (!card) {
      return stateMarkup("Ative ou configure o Consultor para disponibilizar análises.", { kind: "empty" });
    }
    const isRunning = runningAnalysisId === card.analysis_id;
    const periodOptions = card.requires_period_window ? getPeriodWindowOptions(card) : [];
    const period = periodOptions.length
      ? `<label class="consultor-period-select">Período
          <select data-consultor-period>
            ${periodOptions.map((option) => `<option value="${escapeHtml(option.value)}" ${selectedPeriodWindow === option.value ? "selected" : ""}>${escapeHtml(option.label)}</option>`).join("")}
          </select>
        </label>`
      : "";
    return `
      <section class="consultor-analysis-selector" aria-label="Gerar análise">
        <div class="consultor-analysis-controls">
          <label class="consultor-analysis-select">Análise
            <select data-consultor-analysis>
              ${cards.map((item) => `<option value="${escapeHtml(item.analysis_id)}" ${item.analysis_id === selectedAnalysisId ? "selected" : ""}>${escapeHtml(`${item.category || "Análises"} — ${item.title || "Análise"}`)}</option>`).join("")}
            </select>
          </label>
          ${period}
        </div>
        <p class="consultor-analysis-description">${escapeHtml(card.short_description || "")}</p>
        <div class="consultor-run-actions">
          <button class="primary consultor-run-button" type="button" data-consultor-run ${isRunning ? "disabled" : ""}>
            ${isRunning ? "Preparando..." : "Gerar"}
          </button>
          ${isRunning ? '<button class="ghost consultor-cancel-button" type="button" data-consultor-cancel>Cancelar</button>' : ""}
        </div>
      </section>
    `;
  }

  function getPeriodWindowOptions(card) {
    const labels = {
      "3m": "3 meses",
      "6m": "6 meses",
      "12m": "12 meses",
      "ytd": "YTD",
    };
    const allowed = Array.isArray(card?.period_window_options) ? card.period_window_options : ["3m", "6m", "12m", "ytd"];
    return allowed.map((value) => ({ value, label: labels[value] || value }));
  }

  function renderAnalysisState(message, kind = "loading") {
    if (consultorOutput) {
      consultorOutput.hidden = false;
      consultorOutput.innerHTML = stateMarkup(message, { kind });
    }
  }

  function cancelAnalysis() {
    if (!localRunController) return;
    localRunController.abort();
    renderAnalysisState("Cancelando a execução local…");
  }

  function appendRetryAction() {
    if (!consultorOutput) return;
    const button = document.createElement("button");
    button.type = "button";
    button.className = "ghost consultor-retry-button";
    button.textContent = "Tentar novamente";
    button.addEventListener("click", () => runAnalysis());
    consultorOutput.append(button);
  }

  async function runAnalysis() {
    const analysisId = selectedAnalysisId;
    if (!analysisId || runningAnalysisId) {
      return;
    }
    runningAnalysisId = analysisId;
    localRunController = new AbortController();
    const localSignal = localRunController.signal;
    macroResearch = null;
    renderConsultor();
    let localFailure = "";
    const card = (consultorConfig?.cards || []).find((item) => item.analysis_id === analysisId);
    const body = { analysis_id: analysisId };
    if (card?.requires_period_window) {
      body.period_window = selectedPeriodWindow;
    }
    const order = consultorConfig?.order || ["local", "deterministica"];
    try {
      let result;
      for (const source of order) {
        if (source === "deterministica" || result) break;
        if (source === "local") {
          try {
            renderAnalysisState("Tentando a IA local. Preparando o contexto desta análise…");
            const prepared = await api("/api/consultor/prepare-local", { method: "POST", body });
            macroResearch = prepared.macro_research || null;
            renderAnalysisState("IA local selecionada. Carregando o modelo ou reutilizando o cache…");
            const output = await runLocalConsultor(prepared.messages, prepared, (progress) => {
              renderAnalysisState(`IA local: ${progress}`);
            }, localSignal);
            renderAnalysisState("IA local concluiu a geração. Validando a análise…");
            result = await api("/api/consultor/complete-local", { method: "POST", body: { ...body, output } });
          } catch (localError) {
            localFailure = localError.message || "A IA local não está disponível neste dispositivo.";
            if (localSignal.aborted) throw localError;
            if (!order.includes("remota")) throw localError;
          }
        }
        if (source === "remota") {
          renderAnalysisState(
            localFailure
              ? "A IA local não concluiu. Tentando a IA remota…"
              : "Tentando a IA remota…",
          );
          result = await api("/api/consultor/analyze", { method: "POST", body });
          macroResearch = result.macro_research || macroResearch;
        }
      }
      if (!result) throw new Error("Nenhuma fonte de IA está disponível para esta configuração.");
      renderAnalysisOutput(result, localFailure, macroResearch);
      await loadConsultor();
    } catch (err) {
      if (consultorOutput) {
        consultorOutput.hidden = false;
        if (localSignal.aborted) {
          consultorOutput.innerHTML = stateMarkup("A execução foi cancelada. Nenhuma chamada remota foi feita.", { kind: "empty" });
          appendRetryAction();
          return;
        }
        const remoteFailure = err.message || "O Consultor está indisponível no momento.";
        const remoteWasAllowed = order.includes("remota");
        const errorMessage = localFailure && remoteWasAllowed
          ? `A IA local não concluiu a análise: ${localFailure} O fallback remoto também falhou: ${remoteFailure}`
          : localFailure
            ? `A IA local não concluiu a análise: ${localFailure}`
            : remoteFailure;
        consultorOutput.innerHTML = stateMarkup(errorMessage, { kind: "error" });
        appendRetryAction();
      }
    } finally {
      runningAnalysisId = "";
      localRunController = null;
      renderConsultor();
    }
  }

  function renderAnalysisOutput(result, localFailure = "", research = null) {
    if (!consultorOutput) {
      return;
    }
    consultorOutput.hidden = false;
    consultorOutput.innerHTML = `
      <div class="calendar-card-heading">
        <h3>${escapeHtml(analysisTitle(result.analysis_id))}</h3>
        <span>${escapeHtml(result.created_at || "")}</span>
      </div>
      <div class="consultor-response">${formatConsultorText(result.output || "")}</div>
      ${renderPartialOutputNotice(result.missing_sections)}
      <p class="form-help consultor-generation-source">Gerada com ${escapeHtml(result.provider === "webllm" ? "IA local" : "IA remota")}.</p>
      ${localFailure && result.provider !== "webllm" ? `<p class="form-help">${escapeHtml(localFailure)} Foi usado o fallback remoto.</p>` : ""}
      ${renderMacroResearchSources(research)}
    `;
  }

  function renderPartialOutputNotice(missingSections) {
    const sections = Array.isArray(missingSections)
      ? missingSections.filter((section) => typeof section === "string" && section.trim())
      : [];
    if (!sections.length) {
      return "";
    }
    const sectionLabels = {
      "Resumo": "Resumo",
      "Analise de Dados": "Análise de Dados",
      "Pontos de Atencao (Riscos)": "Pontos de Atenção (Riscos)",
      "Plano de Acao (Educacional)": "Plano de Ação (Educacional)",
    };
    const labels = sections.map((section) => escapeHtml(sectionLabels[section] || section)).join(", ");
    return `<aside class="consultor-partial-warning" role="status">
      <strong>Resposta parcial preservada</strong>
      <p>Não identificamos no formato esperado: ${labels}.</p>
      <p>O conteúdo original foi mantido e nenhuma informação foi preenchida automaticamente.</p>
    </aside>`;
  }

  function renderMacroResearchSources(research) {
    if (!research) {
      return "";
    }
    if (research.status !== "available" || !Array.isArray(research.sources) || !research.sources.length) {
      return '<p class="form-help">Pesquisa macroeconômica atual não disponível; a análise foi gerada sem esse enriquecimento.</p>';
    }
    const sources = research.sources
      .filter((source) => typeof source?.url === "string" && source.url.startsWith("https://"))
      .map((source) => `<li>[${escapeHtml(source.id || "")}] <a href="${escapeHtml(source.url)}" target="_blank" rel="noopener noreferrer">${escapeHtml(source.title || source.url)}</a></li>`)
      .join("");
    if (!sources) {
      return '<p class="form-help">Pesquisa macroeconômica atual não disponível; a análise foi gerada sem esse enriquecimento.</p>';
    }
    return `<div class="form-help consultor-macro-sources"><strong>Fontes do cenário (consulta em ${escapeHtml(research.researched_at || "")})</strong><ul>${sources}</ul></div>`;
  }

  function renderConsultorHistory() {
    if (!consultorHistoryList) {
      return;
    }
    const filteredHistory = filteredConsultorHistory();
    if (!consultorHistory.length) {
      consultorHistoryList.innerHTML = stateMarkup("Escolha uma análise para iniciar o histórico do Consultor.", { kind: "empty" });
      return;
    }
    if (!filteredHistory.length) {
      consultorHistoryList.innerHTML = stateMarkup("Remova ou altere o filtro para visualizar outras análises.", { kind: "empty" });
      return;
    }
    consultorHistoryList.innerHTML = filteredHistory.map((item) => `
      <button class="consultor-history-item" type="button" data-consultor-history-id="${escapeHtml(String(item.analysis_execution_id))}">
        <strong>${escapeHtml(analysisTitle(item.analysis_id))}</strong>
        <small>${escapeHtml(item.created_at || "")}</small>
      </button>
    `).join("");
    consultorHistoryList.querySelectorAll("[data-consultor-history-id]").forEach((button) => {
      button.addEventListener("click", () => {
        const item = consultorHistory.find((entry) => String(entry.analysis_execution_id) === button.dataset.consultorHistoryId);
        if (item) {
          renderAnalysisOutput({
            analysis_id: item.analysis_id,
            output: item.analysis_output,
            missing_sections: item.missing_sections,
            created_at: item.created_at,
          });
          setConsultorTab("analyses");
        }
      });
    });
  }

  function filteredConsultorHistory() {
    const query = normalizeSearch(historyFilter);
    if (!query) {
      return consultorHistory;
    }
    return consultorHistory.filter((item) => {
      const haystack = normalizeSearch([
        analysisTitle(item.analysis_id),
        item.analysis_id,
        item.period_window,
        item.created_at,
        item.analysis_output,
      ].join(" "));
      return haystack.includes(query);
    });
  }

  function normalizeSearch(value) {
    return String(value || "")
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "")
      .toLowerCase()
      .trim();
  }

  function analysisTitle(analysisId) {
    const card = (consultorConfig?.cards || []).find((item) => item.analysis_id === analysisId);
    return card?.title || analysisId || "Análise";
  }

  function formatConsultorText(text) {
    const escaped = escapeHtml(String(text || ""));
    const lines = escaped.split("\n");
    let html = "";
    let tableRows = [];
    const flushTable = () => {
      if (!tableRows.length) {
        return;
      }
      html += `<div class="report-table-wrap"><table class="report-table consultor-table">${tableRows
        .map((cells, index) => {
          const tag = index === 0 ? "th" : "td";
          return `<tr>${cells.map((cell) => `<${tag}>${cell}</${tag}>`).join("")}</tr>`;
        })
        .join("")}</table></div>`;
      tableRows = [];
    };
    for (const line of lines) {
      if (/^\|.*\|$/.test(line)) {
        const cells = line.slice(1, -1).split("|").map((cell) => cell.trim());
        if (cells.every((cell) => /^:?-+:?$/.test(cell))) {
          continue;
        }
        tableRows.push(cells);
        continue;
      }
      flushTable();
      html += line + "\n";
    }
    flushTable();
    return html
      .replace(/https:\/\/[^\s<>"']+/g, (url) => {
        const cleanUrl = url.replace(/[),.;!?]+$/, "");
        const suffix = url.slice(cleanUrl.length);
        return `<a href="${cleanUrl}" target="_blank" rel="noopener noreferrer">${cleanUrl}</a>${suffix}`;
      })
      .replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>")
      .replace(/\n{2,}/g, "</p><p>")
      .replace(/\n/g, "<br>")
      .replace(/^/, "<p>")
      .replace(/$/, "</p>");
  }

  function renderAIActiveBadge() {
    if (!cockpitCalendarMeta) {
      return;
    }
    const active = currentData && currentData.ia_ativa === true;
    cockpitCalendarMeta.innerHTML = active
      ? '<span class="trends-ai-badge">IA ativa</span>'
      : "";
  }

  function setAllContainers(element) {
    [overdueReceivablesList, overduePayablesList, maturity30DaysList, maturity60DaysList].forEach((container) => {
      if (container) {
        container.innerHTML = "";
        container.append(element.cloneNode(true));
        const totalsEl = container.closest(".calendar-card")?.querySelector(".calendar-card-totals");
        if (totalsEl) {
          totalsEl.innerHTML = "";
        }
      }
    });
  }

  function renderCalendarCard({ container, items, empty, totalsKey, renderItem }) {
    if (!container) {
      return;
    }
    const totals = buildTotalsByCurrency(currentData, totalsKey);
    const totalsEl = container.closest(".calendar-card")?.querySelector(".calendar-card-totals");
    if (totalsEl) {
      totalsEl.innerHTML = totals.size
        ? [...totals.entries()].map(([currency, amount]) => `<span>${escapeHtml(currency)}: <strong>${formatMoney(amount, currency)}</strong></span>`).join("")
        : "";
    }
    if (!items.length) {
      container.innerHTML = "";
      container.append(emptyState(empty, true));
      return;
    }
    container.innerHTML = `
      <div class="calendar-card-items">${items.map((item) => renderItem(item)).join("")}</div>
    `;
    container.querySelectorAll("[data-calendar-transaction-id]").forEach((button) => {
      button.addEventListener("click", () => {
        if (typeof onNavigateToTransaction === "function") {
          onNavigateToTransaction(
            button.dataset.calendarTransactionId,
            button.dataset.calendarAccountId,
            button.dataset.calendarTransactionDate,
          );
        }
      });
    });
    container.querySelectorAll("[data-calendar-position-id]").forEach((button) => {
      button.addEventListener("click", () => onNavigateToPortfolio(button.dataset.calendarPositionId));
    });
  }

  function buildTotalsByCurrency(payload, totalsKey) {
    const totalsByCurrency = new Map();
    for (const item of payload.totals_by_currency || []) {
      const amount = Number(item[totalsKey] || 0);
      if (amount === 0) {
        continue;
      }
      totalsByCurrency.set(item.currency || "BRL", amount / 100);
    }
    return totalsByCurrency;
  }

  function renderOverdueItem(item, kind) {
    const label = kind === "receivable" ? "Receber" : "Pagar";
    const description = item.description || "Sem descrição";
    const detail = `${formatDate(item.date)} · ${item.account_name || "Conta"} · ${item.days_overdue} dias de atraso`;
    return `
      <button class="calendar-item-row" type="button" data-calendar-transaction-id="${escapeHtml(String(item.id))}" data-calendar-account-id="${escapeHtml(String(item.account_id || ""))}" data-calendar-transaction-date="${escapeHtml(String(item.date || ""))}">
        <div>
          <strong>${escapeHtml(description)}</strong>
          <small>${escapeHtml(detail)}</small>
        </div>
        <div>
          <span>${escapeHtml(label)}</span>
          <strong>${formatMoney(Number(item.amount_cents || 0) / 100, item.currency || "BRL")}</strong>
        </div>
      </button>
    `;
  }

  function renderMaturityItem(item) {
    const description = item.asset_name || item.asset_identifier || "Ativo sem identificação";
    const detail = `${formatDate(item.maturity_date)} · ${item.account_name || "Carteira"} · ${item.days_to_maturity} dias`;
    return `
      <button class="calendar-item-row" type="button" data-calendar-position-id="${escapeHtml(String(item.position_id))}">
        <div>
          <strong>${escapeHtml(description)}</strong>
          <small>${escapeHtml(detail)}</small>
        </div>
        <div>
          <span>Valor</span>
          <strong>${formatMoney(Number(item.current_value_cents || 0) / 100, item.currency || "BRL")}</strong>
        </div>
      </button>
    `;
  }

  function invalidateCalendar() {
    requestId += 1;
    currentData = null;
    loading = false;
    error = "";
    consultorConfig = null;
    consultorHistory = [];
    runningAnalysisId = "";
    localRunController = null;
  }

  if (consultorHistoryRefreshButton) {
    consultorHistoryRefreshButton.addEventListener("click", loadConsultor);
  }
  bindRovingTablist(consultorTabs, {
    valueFor: (button) => button.dataset.consultorTab,
    onSelect: setConsultorTab,
  });
  consultorHistoryFilter?.addEventListener("input", () => {
    historyFilter = consultorHistoryFilter.value || "";
    renderConsultorHistory();
  });
  window.addEventListener("consultor:settings-changed", () => {
    invalidateCalendar();
    loadConsultor();
  });
  renderConsultorTabs();

  return {
    renderCalendar,
    invalidateCalendar,
  };
}
import { bindRovingTablist, syncRovingTabState, transitionView } from "./tab-utils.js";
