import { stateMarkup } from "./dom-utils.js";
import {
  centeredMonthlyAxis,
  centeredMonthlyPoints,
  chartToken,
  continuousAreaFill,
  renderChart,
} from "./chart-adapter.js";
import { renderBankLogo, renderCardNetworkLogo, attachBankLogoFallbacks } from "./bank-logos.js";
import { createClassificationSuggestion } from "./classification-suggestion.js";
import { renderCollectionRows } from "./virtual-list.js";

export function registerCardsView({
  state,
  elements,
  api,
  formData,
  setFormBusy,
  setMessage,
  emptyState,
  escapeHtml,
  normalizeSearch,
  formatMoney,
  formatDate,
  formatMonthLabel,
  formatMonthShortLabel,
  formatShortMonthName,
  currentMonthValue,
  shiftMonth,
  todayLocalDateValue,
  isValidMonthValue,
  moneyInputValue,
  isInstallmentTransaction,
  cardTransactionTypeLabel,
  transactionSeriesLabel,
  cardCategoryPath,
  launchActionButton,
  decisionModal,
  deleteSeriesScope,
  openMonthPicker,
  onCreditCardsChanged = async () => {},
  onCardTransactionsChanged = () => {},
  onInvoicePaid = async () => {},
}) {
  const {
    creditCardForm,
    creditCardFormTitle,
    creditCardPreferredPaymentAccount,
    creditCardMessage,
    creditCardList,
    archivedCreditCardList,
    cancelCreditCardEditButton,
    cardInvoiceCard,
    cardInvoiceDestinationLogo,
    cardInvoiceDestinationNetwork,
    cardInvoiceDestinationName,
    cardInvoiceDestinationMeta,
    cardInvoiceMonthLabel,
    previousCardInvoiceButton,
    todayCardInvoiceButton,
    nextCardInvoiceButton,
    cardInvoiceHistoryChart,
    cardInvoiceTotal,
    cardInvoiceReconciledTotal,
    cardInvoiceClosingDate,
    cardInvoiceDueDate,
    cardInvoicePaymentForm,
    cardPaymentAccount,
    cardPaymentDate,
    payCardInvoiceButton,
    payPartialCardInvoiceButton,
    cardInvoiceMessage,
    cardInvoiceOpenCount,
    cardInvoiceSearch,
    cardInvoiceStatusFilterButtons,
    cardTransactionForm,
    cardTransactionFormDrawerController,
    openCardTransactionFormButton,
    cardTransactionFormTitle,
    cardTransactionType,
    cardTransactionCard,
    cardTransactionDestinationLogo,
    cardTransactionDestinationNetwork,
    cardTransactionDestinationName,
    cardTransactionDestinationMeta,
    cardTransactionCategory,
    cardTransactionSubcategory,
    cardClassificationSuggestion,
    cardTransactionTagOptions,
    cardSeriesKind,
    cardInstallmentCount,
    cardInstallmentCountLabel,
    cardRecurrenceFields,
    cardRecurrenceFrequency,
    cardRecurrenceAverageFields,
    cardUseAverage,
    cardInvoiceList,
    cancelCardTransactionEditButton,
  } = elements;
  const classificationSuggestion = createClassificationSuggestion({
    api,
    form: cardTransactionForm,
    typeInput: cardTransactionType,
    categoryInput: cardTransactionCategory,
    subcategoryInput: cardTransactionSubcategory,
    messageElement: cardClassificationSuggestion,
    renderSubcategories: renderCardTransactionSubcategories,
    sourceType: "credit_card",
    getSourceId: () => cardTransactionForm.elements.credit_card_id.value,
  });

  creditCardForm.addEventListener("submit", handleCreditCardSubmit);
  creditCardForm.elements.currency.addEventListener("change", renderCreditCardPreferredPaymentAccounts);
  cardInvoiceCard.addEventListener("change", handleCardInvoiceCardChange);
  cardTransactionCard?.addEventListener("change", () => {
    if (!cardInvoiceCard || cardTransactionCard.value === cardInvoiceCard.value) return;
    cardInvoiceCard.value = cardTransactionCard.value;
    void handleCardInvoiceCardChange();
  });
  cardInvoiceList.addEventListener("click", handleCardInvoiceListClick);
  if (cardInvoiceSearch) {
    cardInvoiceSearch.addEventListener("input", () => {
      state.cardInvoiceSearch = cardInvoiceSearch.value;
      renderCardInvoiceList(selectedCreditCard());
    });
  }
  cardInvoiceStatusFilterButtons.forEach((button) => {
    button.addEventListener("click", () => {
      state.cardInvoiceStatusFilter = button.dataset.cardInvoiceStatusFilter || "all";
      renderCardInvoiceFilters();
      renderCardInvoiceList(selectedCreditCard());
    });
  });
  if (cardInvoiceHistoryChart) {
    cardInvoiceHistoryChart.addEventListener("click", handleCardInvoiceHistoryClick);
  }
  previousCardInvoiceButton.addEventListener("click", () => shiftCardInvoiceMonth(-1));
  todayCardInvoiceButton.addEventListener("click", () => setCardInvoiceMonth(currentMonthValue()));
  cardInvoiceMonthLabel.addEventListener("click", (event) => {
    event.stopPropagation();
    openMonthPicker(event.currentTarget, state.cardInvoiceMonth, setCardInvoiceMonth);
  });
  nextCardInvoiceButton.addEventListener("click", () => shiftCardInvoiceMonth(1));
  cardInvoicePaymentForm.addEventListener("submit", handleCardInvoicePaymentSubmit);
  payPartialCardInvoiceButton.addEventListener("click", handlePartialCardInvoicePayment);
  cardPaymentAccount.addEventListener("change", renderCardInvoice);
  cardTransactionForm.addEventListener("submit", handleCardTransactionSubmit);
  cardTransactionType.addEventListener("change", () => {
    renderCardTransactionCategories();
    classificationSuggestion.schedule();
  });
  cardTransactionCategory.addEventListener("change", () => {
    classificationSuggestion.markSelectionTouched();
    renderCardTransactionSubcategories();
  });
  cardTransactionSubcategory.addEventListener("change", () => {
    classificationSuggestion.markSelectionTouched();
  });
  cardTransactionForm.elements.description.addEventListener("input", classificationSuggestion.schedule);
  cardSeriesKind.addEventListener("change", updateCardSeriesState);
  cancelCreditCardEditButton.addEventListener("click", resetCreditCardForm);
  openCardTransactionFormButton?.addEventListener("click", () => {
    resetCardTransactionForm();
    cardTransactionFormDrawerController?.open();
  });
  cancelCardTransactionEditButton.addEventListener("click", () => {
    resetCardTransactionForm();
    cardTransactionFormDrawerController?.close();
  });


  async function loadCreditCards() {
    const response = await api("/api/credit-cards");
    state.creditCards = response.cards;
    ensureSelectedCreditCard();
    await Promise.all([loadArchivedCreditCards(), loadCardInvoice()]);
    state.cardDataLoaded = true;
  }

  async function loadArchivedCreditCards() {
    const response = await api("/api/credit-cards?status=archived");
    state.archivedCreditCards = response.cards;
  }

  async function loadCardInvoice() {
    const requestId = ++state.cardInvoiceRequestId;
    const cardId = String(state.selectedCreditCardId || "");
    const month = state.cardInvoiceMonth;
    if (!state.selectedCreditCardId) {
      state.cardInvoiceTransactions = [];
      state.cardInvoicePayments = [];
      state.cardInvoiceHistory = [];
      return;
    }
    const response = await api(`/api/credit-card-invoice?card_id=${encodeURIComponent(cardId)}&month=${encodeURIComponent(month)}`);
    if (
      requestId !== state.cardInvoiceRequestId
      || month !== state.cardInvoiceMonth
      || cardId !== String(state.selectedCreditCardId || "")
    ) {
      return;
    }
    state.cardInvoiceTransactions = response.transactions || [];
    state.cardInvoicePayments = response.payments || [];
    state.cardInvoiceHistory = response.history || [];
  }

  function ensureSelectedCreditCard() {
    if (state.creditCards.some((card) => String(card.id) === String(state.selectedCreditCardId))) {
      return;
    }
    state.selectedCreditCardId = state.creditCards[0] ? String(state.creditCards[0].id) : "";
  }

  async function handleCreditCardSubmit(event) {
    event.preventDefault();
    setMessage(creditCardMessage, "");
    const data = formData(creditCardForm);
    const isEditing = Boolean(data.id);
    setFormBusy(creditCardForm, true);
    try {
      await api(isEditing ? `/api/credit-cards/${data.id}` : "/api/credit-cards", {
        method: isEditing ? "PUT" : "POST",
        body: data,
      });
      resetCreditCardForm();
      await loadCreditCards();
      await onCreditCardsChanged();
      setMessage(creditCardMessage, "Cartão salvo.", "success");
    } catch (error) {
      setMessage(creditCardMessage, error.message, "error");
    } finally {
      setFormBusy(creditCardForm, false);
    }
  }

  async function handleCardInvoiceCardChange() {
    state.selectedCreditCardId = cardInvoiceCard.value;
    cardTransactionForm.elements.credit_card_id.value = state.selectedCreditCardId;
    classificationSuggestion.schedule();
    setMessage(cardInvoiceMessage, "");
    await loadCardInvoice();
    renderCreditCards();
  }

  async function handleCardTransactionSubmit(event) {
    event.preventDefault();
    setMessage(cardInvoiceMessage, "");
    if (!state.selectedCreditCardId) {
      setMessage(cardInvoiceMessage, "Cadastre um cartão antes de lançar na fatura.", "error");
      return;
    }
    const data = formData(cardTransactionForm);
    setFormBusy(cardTransactionForm, true);
    data.credit_card_id = state.selectedCreditCardId;
    data.invoice_month = state.cardInvoiceMonth;
    const isEditing = Boolean(data.id);
    const editingCardTransaction = isEditing
      ? state.cardInvoiceTransactions.find((entry) => String(entry.id) === String(data.id))
      : null;
    const averageChanged = Boolean(
      editingCardTransaction && editingCardTransaction.series_kind === "recurring" && cardUseAverage
        && Boolean(editingCardTransaction.use_average) !== cardUseAverage.checked,
    );
    if (editingCardTransaction && editingCardTransaction.series_kind === "recurring" && cardUseAverage) {
      // spec: cartoes/cartoes v2.30 — critério 33
      // (ao editar recorrente, o estado do checkbox de média é enviado explicitamente)
      data.use_average = cardUseAverage.checked ? "1" : "0";
    }
    if (isEditing && shouldAskFutureCardReplication(data.id)) {
      if (averageChanged) {
        // spec: cartoes/cartoes v2.30 — critérios 34, 35 e 40
        // (flag de média alterada — marcada em série sem a marcação ou desmarcada
        //  em série que a tinha — não exibe modal e aplica em cascata)
        data.apply_to_future = true;
      } else {
        // spec: cartoes/cartoes v2.30 — critérios 24 e 38
        // (flag inalterada — ativa ou inativa — mantém o modal de escopo)
        const scope = await chooseSeriesEditScope(Boolean(editingCardTransaction.use_average));
        if (!scope) {
          setFormBusy(cardTransactionForm, false);
          return;
        }
        data.apply_to_future = scope === "future";
      }
    }
    try {
      await api(isEditing ? `/api/credit-card-transactions/${data.id}` : "/api/credit-card-transactions", {
        method: isEditing ? "PUT" : "POST",
        body: data,
      });
      resetCardTransactionForm();
      await refreshCardLaunches();
      setMessage(cardInvoiceMessage, isEditing ? "Lançamento do cartão atualizado." : "Lançamento do cartão salvo.", "success");
      cardTransactionFormDrawerController?.close();
    } catch (error) {
      setMessage(cardInvoiceMessage, error.message, "error");
    } finally {
      setFormBusy(cardTransactionForm, false);
    }
  }

  async function handleCardInvoicePaymentSubmit(event) {
    event.preventDefault();
    setMessage(cardInvoiceMessage, "");
    const data = formData(cardInvoicePaymentForm);
    data.credit_card_id = state.selectedCreditCardId;
    data.invoice_month = state.cardInvoiceMonth;
    try {
      const { revolving_loans: revolvingLoans = [] } = await api("/api/revolving-loans");
      const revolving = revolvingLoans.find((item) => String(item.source_card_id) === String(state.selectedCreditCardId) && item.status === "active");
      if (revolving) {
        const resolution = await decisionModal.choose({
          title: "Como foi encerrado o rotativo?",
          message: "A fatura será paga pela conta e o acompanhamento do saldo rotativo será encerrado. Escolha o motivo; nenhuma movimentação extra será criada.",
          actions: [
            { value: "paid", label: "Quitação definitiva", variant: "primary" },
            { value: "swapped", label: "Troca de dívida", variant: "ghost" },
            { value: null, label: "Voltar", variant: "ghost" },
          ],
        });
        if (!resolution) return;
        data.revolving_resolution = resolution;
      }
    } catch (error) {
      setMessage(cardInvoiceMessage, error.message, "error");
      return;
    }
    setFormBusy(cardInvoicePaymentForm, true);
    try {
      await api("/api/credit-card-invoice/pay", { method: "POST", body: data });
      await onInvoicePaid();
      setMessage(cardInvoiceMessage, "Fatura paga e débito lançado na conta.", "success");
    } catch (error) {
      setMessage(cardInvoiceMessage, error.message, "error");
    } finally {
      setFormBusy(cardInvoicePaymentForm, false);
    }
  }

  async function handlePartialCardInvoicePayment() {
    // spec: cartoes/cartoes v2.30 — criterio 174
    setMessage(cardInvoiceMessage, "");
    const card = selectedCreditCard();
    const total = cardInvoiceOpenAmount();
    if (!card || total <= 0) {
      return;
    }
    const carriedDescription = `Saldo da fatura ${state.cardInvoiceMonth.slice(5, 7)}/${state.cardInvoiceMonth.slice(0, 4)}`;
    const values = await decisionModal.form({
      title: "Pagar parte da fatura",
      message: `Saldo em aberto: ${formatMoney(total, card.currency)}. O restante será lançado na próxima fatura como "${carriedDescription}" (categoria Empréstimos).`,
      fields: [
        {
          name: "amount",
          label: `Valor a pagar (${card.currency})`,
          type: "text",
          inputMode: "decimal",
          required: true,
          placeholder: "0,00",
        },
      ],
      primaryLabel: "Pagar",
    });
    if (!values) {
      return;
    }
    const parsedAmount = Number(String(values.amount || "").trim().replace(/\./g, "").replace(",", "."));
    if (!Number.isFinite(parsedAmount) || parsedAmount <= 0) {
      setMessage(cardInvoiceMessage, "Informe um valor maior que zero.", "error");
      return;
    }
    if (parsedAmount >= total) {
      setMessage(cardInvoiceMessage, "O valor informado cobre toda a fatura; use o pagamento integral.", "error");
      return;
    }
    const data = formData(cardInvoicePaymentForm);
    data.credit_card_id = state.selectedCreditCardId;
    data.invoice_month = state.cardInvoiceMonth;
    data.amount = String(values.amount).trim();
    try {
      await api("/api/credit-card-invoice/pay", { method: "POST", body: data });
      await onInvoicePaid();
      setMessage(cardInvoiceMessage, "Pagamento parcial registrado. O saldo restante foi lançado na próxima fatura.", "success");
    } catch (error) {
      setMessage(cardInvoiceMessage, error.message, "error");
    }
  }

  async function archiveCreditCard(id) {
    try {
      await api(`/api/credit-cards/${id}`, { method: "DELETE" });
      await loadCreditCards();
      await onCreditCardsChanged();
    } catch (error) {
      setMessage(creditCardMessage, error.message, "error");
    }
  }

  async function restoreCreditCard(id) {
    try {
      await api(`/api/credit-cards/${id}/restore`, { method: "POST" });
      await loadCreditCards();
      await onCreditCardsChanged();
    } catch (error) {
      setMessage(creditCardMessage, error.message, "error");
    }
  }

  async function deleteCardTransaction(id) {
    try {
      const scope = await deleteSeriesScope(id, state.cardInvoiceTransactions, "cartão");
      if (scope === null) {
        return;
      }
      await api(`/api/credit-card-transactions/${id}${scope}`, { method: "DELETE" });
      await refreshCardLaunches();
      setMessage(cardInvoiceMessage, "Lançamento do cartão excluído.", "success");
    } catch (error) {
      setMessage(cardInvoiceMessage, error.message, "error");
    }
  }

  async function toggleCardTransactionReconciliation(id, reconciled) {
    try {
      await api(`/api/credit-card-transactions/${id}/reconciliation`, {
        method: "PUT",
        body: { reconciled },
      });
      await refreshCardLaunches();
    } catch (error) {
      setMessage(cardInvoiceMessage, error.message, "error");
    }
  }

  async function moveCardTransactionInvoice(id, direction) {
    try {
      await api(`/api/credit-card-transactions/${id}/invoice`, {
        method: "PUT",
        body: { direction },
      });
      await refreshCardLaunches();
      setMessage(cardInvoiceMessage, direction === "next" ? "Lançamento movido para a próxima fatura." : "Lançamento movido para a fatura anterior.", "success");
    } catch (error) {
      setMessage(cardInvoiceMessage, error.message, "error");
    }
  }

  async function refreshCardLaunches() {
    await loadCardInvoice();
    renderCreditCards();
    onCardTransactionsChanged();
  }

  function shouldAskFutureCardReplication(transactionId) {
    const transaction = state.cardInvoiceTransactions.find((entry) => String(entry.id) === String(transactionId));
    return Boolean(transaction && transaction.series_id && isInstallmentTransaction(transaction));
  }

  function chooseSeriesEditScope(useAverage = false) {
    return decisionModal.choose({
      title: "Aplicar alteração",
      message: useAverage
        ? "Esta série do cartão calcula os valores futuros pela média. Escolha \"Apenas este lançamento\" para alterar somente esta ocorrência, sem recalcular os próximos; escolha \"Este e os próximos\" para recalculá-los pela média."
        : "Este lançamento pertence a uma série do cartão. Como deseja aplicar a mudança?",
      actions: [
        { value: "single", label: "Apenas este lançamento", variant: "ghost" },
        { value: "future", label: "Este e os próximos", variant: "primary" },
        { value: null, label: "Voltar", variant: "ghost" },
      ],
    });
  }

  function editCreditCard(card) {
    creditCardFormTitle.textContent = "Editar cartão";
    creditCardForm.elements.id.value = card.id;
    creditCardForm.elements.name.value = card.name;
    creditCardForm.elements.issuer.value = card.issuer;
    creditCardForm.elements.network.value = card.network || "";
    creditCardForm.elements.currency.value = card.currency;
    creditCardForm.elements.limit.value = card.limit.replace(".", ",");
    creditCardForm.elements.closing_day.value = card.closing_day;
    creditCardForm.elements.due_day.value = card.due_day;
    renderCreditCardPreferredPaymentAccounts();
    creditCardForm.elements.preferred_payment_account_id.value = card.preferred_payment_account_id || "";
    creditCardForm.elements.notes.value = card.notes || "";
    cancelCreditCardEditButton.hidden = false;
    creditCardForm.scrollIntoView({ behavior: "smooth", block: "start" });
  }

  function resetCreditCardForm() {
    creditCardForm.reset();
    creditCardForm.elements.id.value = "";
    creditCardFormTitle.textContent = "Novo cartão";
    cancelCreditCardEditButton.hidden = true;
    renderCreditCardPreferredPaymentAccounts();
    setMessage(creditCardMessage, "");
  }

  function resetCardTransactionForm() {
    classificationSuggestion.reset();
    cardTransactionForm.reset();
    cardTransactionForm.elements.id.value = "";
    cardTransactionForm.elements.date.value = todayLocalDateValue();
    cardTransactionForm.elements.credit_card_id.value = state.selectedCreditCardId;
    cardTransactionForm.elements.invoice_month.value = state.cardInvoiceMonth;
    cardTransactionForm.elements.tags.value = "";
    cardSeriesKind.disabled = false;
    cardInstallmentCount.disabled = false;
    cardRecurrenceFrequency.disabled = false;
    cardSeriesKind.value = "single";
    cardInstallmentCount.value = "2";
    cardRecurrenceFrequency.value = "monthly";
    if (cardUseAverage) {
      cardUseAverage.checked = false;
    }
    cardTransactionFormTitle.textContent = "Novo lançamento no cartão";
    cancelCardTransactionEditButton.hidden = false;
    cardTransactionForm.querySelector('button[type="submit"]').textContent = "Salvar lançamento";
    updateCardSeriesState();
    renderCardTransactionCategories();
    renderCardTransactionTagOptions();
  }

  function editCardTransaction(transaction) {
    setMessage(cardInvoiceMessage, "");
    cardTransactionForm.elements.id.value = transaction.id;
    cardTransactionForm.elements.credit_card_id.value = transaction.credit_card_id;
    cardTransactionForm.elements.invoice_month.value = transaction.invoice_month;
    cardTransactionType.value = transaction.type;
    cardTransactionForm.elements.date.value = transaction.date;
    cardTransactionForm.elements.description.value = transaction.description;
    cardTransactionForm.elements.amount.value = moneyInputValue(transaction.amount);
    cardTransactionForm.elements.tags.value = (transaction.tags || []).join(", ");
    cardTransactionForm.elements.notes.value = transaction.notes || "";
    cardSeriesKind.value = isInstallmentTransaction(transaction) ? "installment" : transaction.series_kind || "single";
    cardInstallmentCount.value = transaction.installment_count || "2";
    cardRecurrenceFrequency.value = transaction.recurrence_frequency || "monthly";
    if (cardUseAverage) {
      cardUseAverage.checked = Boolean(transaction.use_average);
    }
    cardSeriesKind.disabled = true;
    cardInstallmentCount.disabled = true;
    cardRecurrenceFrequency.disabled = true;
    updateCardSeriesState();
    cardSeriesKind.disabled = true;
    cardInstallmentCount.disabled = true;
    cardRecurrenceFrequency.disabled = true;
    renderCardTransactionCategories();
    if (transaction.category_name) {
      cardTransactionCategory.value = transaction.category_name;
    }
    renderCardTransactionSubcategories();
    renderCardTransactionTagOptions();
    if (transaction.subcategory_name) {
      cardTransactionSubcategory.value = transaction.subcategory_name;
    }
    cardTransactionFormTitle.textContent = "Editar lançamento no cartão";
    cancelCardTransactionEditButton.hidden = false;
    cardTransactionForm.querySelector('button[type="submit"]').textContent = "Salvar alterações";
    cardTransactionFormDrawerController?.open();
  }

  function updateCardSeriesState() {
    const isInstallment = cardSeriesKind.value === "installment";
    const isRecurring = cardSeriesKind.value === "recurring";
    cardInstallmentCountLabel.hidden = !isInstallment;
    cardInstallmentCount.disabled = !isInstallment;
    cardRecurrenceFields.hidden = !isRecurring;
    cardRecurrenceFrequency.disabled = !isRecurring;
    if (cardRecurrenceAverageFields) {
      cardRecurrenceAverageFields.hidden = !isRecurring;
    }
    if (cardUseAverage) {
      cardUseAverage.disabled = !isRecurring;
    }
    cardInstallmentCount.name = isRecurring ? "unused_installment_count" : "installment_count";
  }

  function renderCreditCards() {
    creditCardList.innerHTML = "";
    if (state.creditCards.length === 0) {
      creditCardList.append(emptyState("Nenhum cartão cadastrado ainda."));
    } else {
      state.creditCards.forEach((card) => {
        creditCardList.append(creditCardCard(card, "active"));
      });
      attachBankLogoFallbacks(creditCardList);
    }
    renderArchivedCreditCards();
    renderCardInvoice();
  }

  function renderArchivedCreditCards() {
    archivedCreditCardList.innerHTML = "";
    if (state.archivedCreditCards.length === 0) {
      archivedCreditCardList.append(emptyState("Nenhum cartão arquivado."));
      return;
    }
    state.archivedCreditCards.forEach((card) => {
      archivedCreditCardList.append(creditCardCard(card, "archived"));
    });
    attachBankLogoFallbacks(archivedCreditCardList);
  }

  function renderCardInvoice() {
    renderCardInvoiceSelector();
    renderCardTransactionCategories();
    renderCardTransactionTagOptions();
    renderCardPaymentAccounts();
    cardInvoiceMonthLabel.textContent = formatMonthShortLabel(state.cardInvoiceMonth);
    cardTransactionForm.elements.credit_card_id.value = state.selectedCreditCardId;
    cardTransactionForm.elements.invoice_month.value = state.cardInvoiceMonth;
    cardInvoicePaymentForm.elements.credit_card_id.value = state.selectedCreditCardId;
    cardInvoicePaymentForm.elements.invoice_month.value = state.cardInvoiceMonth;
    const card = selectedCreditCard();
    renderCardTransactionDestination(card);
    if (!card) {
      renderCardInvoiceHistory(null);
      cardInvoiceTotal.textContent = formatMoney(0, "BRL");
      cardInvoiceReconciledTotal.textContent = formatMoney(0, "BRL");
      cardInvoiceClosingDate.textContent = "--";
      cardInvoiceDueDate.textContent = "--";
      cardPaymentDate.value = "";
      cardTransactionForm.querySelector('button[type="submit"]').disabled = true;
      if (openCardTransactionFormButton) openCardTransactionFormButton.disabled = true;
      payCardInvoiceButton.disabled = true;
      payPartialCardInvoiceButton.hidden = true;
      updateCardInvoiceOpenCount();
      cardInvoiceList.innerHTML = "";
      cardInvoiceList.append(emptyState("Cadastre um cartão para lançar faturas."));
      return;
    }
    const total = cardInvoiceOpenAmount();
    const reconciledTotal = cardInvoiceReconciledAmount();
    const closingDate = cardInvoiceDate(state.cardInvoiceMonth, card.closing_day);
    const dueDate = cardInvoiceDate(state.cardInvoiceMonth, card.due_day);
    cardInvoiceTotal.textContent = formatMoney(total, card.currency);
    cardInvoiceReconciledTotal.textContent = formatMoney(reconciledTotal, card.currency);
    cardInvoiceClosingDate.textContent = formatDate(closingDate);
    cardInvoiceDueDate.textContent = formatDate(dueDate);
    renderCardInvoiceHistory(card);
    if (!cardPaymentDate.value || !cardPaymentDate.value.startsWith(state.cardInvoiceMonth)) {
      cardPaymentDate.value = dueDate;
    }
    const alreadyPaid = state.cardInvoicePayments.length > 0;
    cardTransactionForm.querySelector('button[type="submit"]').disabled = alreadyPaid;
    if (openCardTransactionFormButton) openCardTransactionFormButton.disabled = alreadyPaid;
    payCardInvoiceButton.disabled = total <= 0 || alreadyPaid || !cardPaymentAccount.value;
    payCardInvoiceButton.textContent = alreadyPaid ? "Fatura paga" : "Pagar fatura integral";
    payPartialCardInvoiceButton.hidden = alreadyPaid || total <= 0 || !cardPaymentAccount.value;
    updateCardInvoiceOpenCount();
    renderCardInvoiceFilters();
    renderCardInvoiceList(card);
  }

  function updateCardInvoiceOpenCount() {
    if (!cardInvoiceOpenCount) {
      return;
    }
    const pending = state.cardInvoiceTransactions.filter((transaction) => !transaction.reconciled_at).length;
    cardInvoiceOpenCount.textContent = `${pending} não conciliado${pending === 1 ? "" : "s"}`;
    cardInvoiceOpenCount.classList.toggle("danger", pending > 0);
    cardInvoiceOpenCount.classList.toggle("ok", pending === 0);
  }

  function renderCardInvoiceSelector() {
    const options = state.creditCards.map((card) => (
      `<option value="${card.id}">${escapeHtml(card.name)} (${escapeHtml(card.currency)})</option>`
    )).join("");
    cardInvoiceCard.innerHTML = options || '<option value="">Cadastre um cartão</option>';
    if (cardTransactionCard) {
      cardTransactionCard.innerHTML = options || '<option value="">Cadastre um cartão</option>';
    }
    cardInvoiceCard.disabled = state.creditCards.length === 0;
    if (cardTransactionCard) cardTransactionCard.disabled = state.creditCards.length === 0;
    if (state.selectedCreditCardId) {
      cardInvoiceCard.value = state.selectedCreditCardId;
      if (cardTransactionCard) cardTransactionCard.value = state.selectedCreditCardId;
    }
  }

  function renderCardTransactionDestination(card) {
    const destinationViews = [
      {
        logo: cardTransactionDestinationLogo,
        network: cardTransactionDestinationNetwork,
        name: cardTransactionDestinationName,
        meta: cardTransactionDestinationMeta,
      },
      {
        logo: cardInvoiceDestinationLogo,
        network: cardInvoiceDestinationNetwork,
        name: cardInvoiceDestinationName,
        meta: cardInvoiceDestinationMeta,
      },
    ];
    destinationViews.forEach(({ logo, network, name, meta }) => {
      if (name) {
        name.textContent = card?.name || "Selecione um cartão";
      }
      if (meta) {
        meta.textContent = card
          ? `${card.issuer || "Emissor não informado"} · ${card.currency} · Fatura ${formatMonthShortLabel(state.cardInvoiceMonth)}`
          : "O cartão e a fatura serão definidos pelo contexto.";
      }
      if (logo) {
        logo.innerHTML = renderBankLogo({
          name: card?.issuer,
          fallbackTitle: card?.name || "Cartão",
        });
        attachBankLogoFallbacks(logo);
      }
      if (network) {
        network.innerHTML = renderCardNetworkLogo({ name: card?.network });
        attachBankLogoFallbacks(network);
      }
    });
    if (cardTransactionCard) {
      cardTransactionCard.value = card ? String(card.id) : "";
    }
  }

  function renderCardPaymentAccounts() {
    const card = selectedCreditCard();
    const previousSelection = cardPaymentAccount.value;
    const previousCardId = cardPaymentAccount.dataset.cardId || "";
    const accounts = card
      ? state.accounts.filter((account) => account.currency === card.currency)
      : [];
    cardPaymentAccount.innerHTML = accounts.map((account) => (
      `<option value="${account.id}">${escapeHtml(account.name)} (${escapeHtml(account.currency)})</option>`
    )).join("") || '<option value="">Cadastre uma conta compatível</option>';
    if (card && accounts.length) {
      const preferred = card.preferred_payment_account_id ? String(card.preferred_payment_account_id) : "";
      const shouldPreserve = previousCardId === String(card.id) && accounts.some((account) => String(account.id) === previousSelection);
      if (shouldPreserve) {
        cardPaymentAccount.value = previousSelection;
      } else if (preferred && accounts.some((account) => String(account.id) === preferred)) {
        cardPaymentAccount.value = preferred;
      }
    }
    cardPaymentAccount.dataset.cardId = card ? String(card.id) : "";
    cardPaymentAccount.disabled = accounts.length === 0;
  }

  function renderCreditCardPreferredPaymentAccounts() {
    const selected = creditCardPreferredPaymentAccount.value;
    const currency = creditCardForm.elements.currency.value || "BRL";
    const accounts = state.accounts.filter((account) => account.currency === currency);
    creditCardPreferredPaymentAccount.innerHTML = '<option value="">Sem preferência</option>' + accounts.map((account) => (
      `<option value="${account.id}">${escapeHtml(account.name)} (${escapeHtml(account.currency)})</option>`
    )).join("");
    if (accounts.some((account) => String(account.id) === String(selected))) {
      creditCardPreferredPaymentAccount.value = selected;
    }
    creditCardPreferredPaymentAccount.disabled = accounts.length === 0;
  }

  function renderCardTransactionCategories() {
    const groupType = cardTransactionType.value;
    const categories = state.categories.filter((category) => category.group_type === groupType);
    const selected = cardTransactionCategory.value;
    cardTransactionCategory.innerHTML = categories.map((category) => (
      `<option value="${escapeHtml(category.name)}">${escapeHtml(category.name)}</option>`
    )).join("") || '<option value="">Cadastre uma categoria para este grupo</option>';
    if (categories.some((category) => category.name === selected)) {
      cardTransactionCategory.value = selected;
    }
    cardTransactionCategory.disabled = categories.length === 0;
    cardTransactionForm.querySelector('button[type="submit"]').disabled = categories.length === 0 || !state.selectedCreditCardId;
    if (openCardTransactionFormButton) {
      openCardTransactionFormButton.disabled = categories.length === 0 || !state.selectedCreditCardId || state.cardInvoicePayments.length > 0;
    }
    renderCardTransactionSubcategories();
  }

  function renderCardTransactionSubcategories() {
    const category = state.categories.find((entry) => (
      entry.group_type === cardTransactionType.value && entry.name === cardTransactionCategory.value
    ));
    const subcategories = category ? category.subcategories || [] : [];
    const selected = cardTransactionSubcategory.value;
    cardTransactionSubcategory.innerHTML = '<option value="">Sem subcategoria</option>' + subcategories.map((subcategory) => (
      `<option value="${escapeHtml(subcategory.name)}">${escapeHtml(subcategory.name)}</option>`
    )).join("");
    if (subcategories.some((subcategory) => subcategory.name === selected)) {
      cardTransactionSubcategory.value = selected;
    }
    cardTransactionSubcategory.disabled = subcategories.length === 0;
  }

  function renderCardTransactionTagOptions() {
    if (!cardTransactionTagOptions) {
      return;
    }
    cardTransactionTagOptions.innerHTML = state.tags
      .map((tag) => `<option value="${escapeHtml(tag.name)}"></option>`)
      .join("");
  }

  function renderCardInvoiceList(card) {
    renderCollectionRows(cardInvoiceList, [], { renderItem: () => "" });
    cardInvoiceList.innerHTML = "";
    if (state.cardInvoicePayments.length) {
      const payment = state.cardInvoicePayments[0];
      const paid = document.createElement("article");
      paid.className = "card-invoice-payment";
      paid.innerHTML = `
        <div>
          <strong>Fatura paga</strong>
          <div class="account-meta">
            <span>${formatDate(payment.payment_date)}</span>
            <span>${escapeHtml(payment.account_name)}</span>
          </div>
        </div>
        <strong>${formatMoney(payment.amount, card.currency)}</strong>
      `;
      cardInvoiceList.append(paid);
    }
    if (state.cardInvoiceTransactions.length === 0) {
      cardInvoiceList.append(emptyState("Nenhum lançamento nesta fatura."));
      return;
    }
    const transactions = filteredCardInvoiceTransactions();
    if (transactions.length === 0) {
      cardInvoiceList.append(emptyState("Nenhum lançamento encontrado para este filtro."));
      return;
    }
    const transactionsContainer = document.createElement("div");
    transactionsContainer.className = "card-invoice-transactions";
    cardInvoiceList.append(transactionsContainer);
    renderCollectionRows(transactionsContainer, transactions, {
      rowHeight: 72,
      renderItem: (transaction) => renderCardInvoiceTransaction(card, transaction),
    });
  }

  function renderCardInvoiceTransaction(card, transaction) {
    const item = document.createElement("article");
    item.className = `card-invoice-row ${transaction.type === "income" ? "positive" : "negative"}`;
    const sign = transaction.type === "income" ? "+" : "-";
    const isReconciled = Boolean(transaction.reconciled_at);
    item.innerHTML = `
      <div class="invoice-entry-main">
        <strong>${escapeHtml(transaction.description)}</strong>
        <div class="account-meta invoice-entry-meta">
          <span>${formatDate(transaction.date)}</span>
          <span>${cardTransactionTypeLabel(transaction.type)}</span>
          ${transactionSeriesLabel(transaction) ? `<span>${transactionSeriesLabel(transaction)}</span>` : ""}
          ${transaction.tags && transaction.tags.length ? `<span>${transaction.tags.map((tag) => `#${escapeHtml(tag)}`).join(" ")}</span>` : ""}
        </div>
      </div>
      <div class="invoice-entry-category">
        ${transaction.category_name ? escapeHtml(cardCategoryPath(transaction)) : "Sem categoria"}
      </div>
      <div class="transaction-amount invoice-entry-amount">
        <strong>${sign}${formatMoney(transaction.amount, card.currency)}</strong>
      </div>
      ${state.cardInvoicePayments.length ? "" : `
        <div class="transaction-actions invoice-entry-actions">
          ${launchActionButton("arrow-left", "Mover para a fatura anterior", `data-card-move-id="${transaction.id}" data-card-move-direction="previous"`)}
          ${launchActionButton("arrow-right", "Mover para a próxima fatura", `data-card-move-id="${transaction.id}" data-card-move-direction="next"`)}
          ${launchActionButton("edit", "Editar lançamento", `data-card-edit-id="${transaction.id}"`)}
          ${launchActionButton("check", isReconciled ? "Desmarcar conciliação" : "Marcar como conciliado", `data-card-reconcile-id="${transaction.id}" data-reconciled="${isReconciled}"`, `reconcile-button ${isReconciled ? "active" : ""}`)}
          ${launchActionButton("trash", "Excluir lançamento", `data-card-transaction-id="${transaction.id}"`, "danger-action")}
        </div>
      `}
    `;
    return item;
  }

  function renderCardInvoiceFilters() {
    if (cardInvoiceSearch && cardInvoiceSearch.value !== state.cardInvoiceSearch) {
      cardInvoiceSearch.value = state.cardInvoiceSearch || "";
    }
    cardInvoiceStatusFilterButtons.forEach((button) => {
      const filter = button.dataset.cardInvoiceStatusFilter || "all";
      const active = filter === (state.cardInvoiceStatusFilter || "all");
      button.classList.toggle("active", active);
      button.setAttribute("aria-pressed", active ? "true" : "false");
    });
  }

  function filteredCardInvoiceTransactions() {
    const statusFilter = state.cardInvoiceStatusFilter || "all";
    const search = normalizeSearch(state.cardInvoiceSearch || "");
    return state.cardInvoiceTransactions.filter((transaction) => {
      const isReconciled = Boolean(transaction.reconciled_at);
      if (statusFilter === "pending" && isReconciled) {
        return false;
      }
      if (statusFilter === "reconciled" && !isReconciled) {
        return false;
      }
      if (!search) {
        return true;
      }
      return normalizeSearch(cardInvoiceSearchText(transaction)).includes(search);
    });
  }

  function cardInvoiceSearchText(transaction) {
    const card = selectedCreditCard();
    return [
      transaction.description,
      transaction.date,
      formatDate(transaction.date),
      cardTransactionTypeLabel(transaction.type),
      transactionSeriesLabel(transaction),
      transaction.category_name,
      transaction.subcategory_name,
      cardCategoryPath(transaction),
      transaction.tag_name,
      ...(transaction.tags || []),
      transaction.notes,
      transaction.amount,
      formatMoney(transaction.amount, card ? card.currency : "BRL"),
    ].filter(Boolean).join(" ");
  }

  function renderCardInvoiceHistory(card) {
    if (!cardInvoiceHistoryChart) {
      return;
    }
    if (!card) {
      cardInvoiceHistoryChart.innerHTML = stateMarkup("Selecione um cartão para visualizar o histórico das faturas.", { kind: "info" });
      return;
    }
    const rows = invoiceHistoryRows(card);
    const average = invoiceHistoryAverage(rows);
    const averageLabel = formatMoney(average.amount, card.currency);
    cardInvoiceHistoryChart.innerHTML = `
      <div class="invoice-history-rail" role="list">
        ${rows.map((row) => {
          const amountText = formatMoney(row.amount, card.currency);
          return `
          <button class="invoice-history-card ${row.isCurrent ? "current" : ""} ${row.offset > 0 ? "future" : ""}" type="button" data-invoice-history-month="${escapeHtml(row.month)}" role="listitem" aria-current="${row.isCurrent ? "true" : "false"}">
            <span>${escapeHtml(row.label)}</span>
            <strong class="${chartAmountSizeClass(amountText)}">${amountText}</strong>
          </button>
        `;
        }).join("")}
        <div class="invoice-history-plot" aria-hidden="true">
          <div class="invoice-history-apex"></div>
        </div>
      </div>
    `;
    renderChart(cardInvoiceHistoryChart.querySelector(".invoice-history-apex"), {
      chart: { type: "area", height: 92, sparkline: { enabled: true } },
      series: [
        { name: "Faturas", data: centeredMonthlyPoints(rows, (row) => row.offset <= 0 ? row.amount : null) },
        { name: "Previsão", data: centeredMonthlyPoints(rows, (row) => row.offset >= 0 ? row.amount : null) },
      ],
      colors: [chartToken("--accent", "#5f7fff"), chartToken("--accent", "#5f7fff")],
      stroke: { curve: "smooth", width: [3, 2], dashArray: [0, 5] },
      fill: continuousAreaFill(),
      markers: { size: 4 },
      annotations: {
        yaxis: [{
          y: average.amount,
          borderColor: chartToken("--chart-average-line", "#9aa3b8"),
          borderWidth: 2,
          strokeDashArray: 0,
          label: {
            borderColor: chartToken("--chart-average-line", "#9aa3b8"),
            text: `Média ${averageLabel}`,
            style: {
              background: chartToken("--panel", "#ffffff"),
              color: chartToken("--ink", "#111827"),
              fontSize: "10px",
              fontWeight: 600,
            },
          },
        }],
      },
      xaxis: centeredMonthlyAxis(rows),
      tooltip: { enabled: false },
    });
  }

  function chartAmountSizeClass(text) {
    const length = String(text || "").replace(/\s/g, "").length;
    if (length >= 18) {
      return "chart-amount-xxs";
    }
    if (length >= 13) {
      return "chart-amount-xs";
    }
    if (length >= 10) {
      return "chart-amount-sm";
    }
    return "";
  }

  function invoiceHistoryRows(card) {
    const months = [-2, -1, 0, 1, 2].map((offset) => {
      const month = shiftMonth(state.cardInvoiceMonth, offset);
      return {
        offset,
        month,
        label: formatShortMonthName(month),
        amount: cardInvoiceMonthAmount(card.id, month),
        isCurrent: offset === 0,
      };
    });
    const max = Math.max(...months.map((row) => Math.abs(row.amount)), 1);
    const xPositions = [10, 30, 50, 70, 90];
    return months.map((row, index) => ({
      ...row,
      x: xPositions[index],
      y: 88 - (Math.abs(row.amount) / max) * 78,
    }));
  }

  function cardInvoiceMonthAmount(cardId, month) {
    if (String(cardId) !== String(state.selectedCreditCardId)) {
      return 0;
    }
    const summary = state.cardInvoiceHistory.find((entry) => entry.month === month);
    return Number(summary?.amount || 0);
  }

  // spec: cartoes/cartoes v2.30 — criterios 36 e 37
  // (linha de referencia horizontal com a media dos valores absolutos das
  //  5 faturas em tela, na mesma escala vertical do grafico, com o valor
  //  da media em texto ao final da linha)
  function invoiceHistoryAverage(rows) {
    if (!rows.length) {
      return { amount: 0, y: 88 };
    }
    const max = Math.max(...rows.map((row) => Math.abs(row.amount)), 1);
    const amount = rows.reduce((total, row) => total + Math.abs(row.amount), 0) / rows.length;
    return { amount, y: 88 - (amount / max) * 78 };
  }

  function invoiceHistoryPath(rows, mode = "all") {
    const visibleRows = mode === "future" ? rows.slice(2) : mode === "past" ? rows.slice(0, 3) : rows;
    if (visibleRows.length < 2) {
      return "";
    }
    return smoothInvoicePath(visibleRows.map((row) => invoicePoint(row)));
  }

  function invoiceHistoryAreaPath(rows) {
    const points = rows.map((row) => invoicePoint(row));
    if (points.length < 2) {
      return "";
    }
    const line = smoothInvoicePath(points);
    const first = points[0];
    const last = points[points.length - 1];
    return `${line} L ${last.x} 100 L ${first.x} 100 Z`;
  }

  function invoicePoint(row) {
    return {
      x: row.x,
      y: row.y,
    };
  }

  function smoothInvoicePath(points) {
    return points.reduce((path, point, index) => {
      if (index === 0) {
        return `M ${point.x} ${point.y}`;
      }
      const previous = points[index - 1];
      const midX = (previous.x + point.x) / 2;
      return `${path} C ${midX} ${previous.y}, ${midX} ${point.y}, ${point.x} ${point.y}`;
    }, "");
  }

  async function handleCardInvoiceHistoryClick(event) {
    const button = event.target.closest("[data-invoice-history-month]");
    if (!button) {
      return;
    }
    await setCardInvoiceMonth(button.dataset.invoiceHistoryMonth);
  }

  function handleCardInvoiceListClick(event) {
    const moveButton = event.target.closest("[data-card-move-id]");
    if (moveButton) {
      moveCardTransactionInvoice(moveButton.dataset.cardMoveId, moveButton.dataset.cardMoveDirection);
      return;
    }
    const editButton = event.target.closest("[data-card-edit-id]");
    if (editButton) {
      const transaction = state.cardInvoiceTransactions.find((entry) => String(entry.id) === String(editButton.dataset.cardEditId));
      if (transaction) {
        editCardTransaction(transaction);
      }
      return;
    }
    const reconcileButton = event.target.closest("[data-card-reconcile-id]");
    if (reconcileButton) {
      toggleCardTransactionReconciliation(
        reconcileButton.dataset.cardReconcileId,
        reconcileButton.dataset.reconciled !== "true",
      );
      return;
    }
    const deleteButton = event.target.closest("[data-card-transaction-id]");
    if (deleteButton) {
      deleteCardTransaction(deleteButton.dataset.cardTransactionId);
    }
  }

  function selectedCreditCard() {
    return state.creditCards.find((card) => String(card.id) === String(state.selectedCreditCardId));
  }

  function cardInvoiceOpenAmount() {
    const transactionTotal = state.cardInvoiceTransactions.reduce((total, transaction) => {
      const amount = Number(transaction.amount);
      return total + (transaction.type === "expense" ? amount : -amount);
    }, 0);
    const paidTotal = state.cardInvoicePayments.reduce((total, payment) => total + Number(payment.amount), 0);
    return transactionTotal - paidTotal;
  }

  function cardInvoiceReconciledAmount() {
    return state.cardInvoiceTransactions.reduce((total, transaction) => {
      if (!transaction.reconciled_at) {
        return total;
      }
      const amount = Number(transaction.amount);
      return total + (transaction.type === "expense" ? amount : -amount);
    }, 0);
  }

  function cardInvoiceDate(month, day) {
    const [year, monthNumber] = month.split("-").map(Number);
    const lastDay = new Date(year, monthNumber, 0).getDate();
    const normalizedDay = Math.min(Number(day), lastDay);
    return `${year}-${String(monthNumber).padStart(2, "0")}-${String(normalizedDay).padStart(2, "0")}`;
  }

  function creditCardCard(card, status) {
    const item = document.createElement("article");
    item.className = "credit-card-item";
    const actions = status === "archived"
      ? `<button class="ghost" type="button" data-action="restore">Reativar</button>`
      : `
        <button class="ghost" type="button" data-action="edit">Editar</button>
        <button class="danger" type="button" data-action="archive">Arquivar</button>
      `;
    const logoHtml = renderBankLogo({ name: card.issuer });
    const networkLogoHtml = renderCardNetworkLogo({ name: card.network });
    item.innerHTML = `
      <div class="account-card-info">
        ${logoHtml}
        <div>
          <h3>${escapeHtml(card.name)}</h3>
          <div class="account-meta">
            <span>${escapeHtml(card.issuer)}</span>
            ${card.network ? `<span>${escapeHtml(card.network)}</span>` : ""}
            <span>${escapeHtml(card.currency)}</span>
            <span>Fecha dia ${card.closing_day}</span>
            <span>Vence dia ${card.due_day}</span>
          </div>
        </div>
        <div class="card-network-logo" title="${escapeHtml(card.network || "Bandeira")}">
          ${networkLogoHtml}
        </div>
      </div>
      <div class="balance">
        <span>Limite</span>
        <strong>${formatMoney(card.limit, card.currency)}</strong>
        <div class="card-actions">
          ${actions}
        </div>
      </div>
    `;
    const editButton = item.querySelector('[data-action="edit"]');
    const archiveButton = item.querySelector('[data-action="archive"]');
    const restoreButton = item.querySelector('[data-action="restore"]');
    if (editButton) {
      editButton.addEventListener("click", () => editCreditCard(card));
    }
    if (archiveButton) {
      archiveButton.addEventListener("click", () => archiveCreditCard(card.id));
    }
    if (restoreButton) {
      restoreButton.addEventListener("click", () => restoreCreditCard(card.id));
    }
    return item;
  }

  async function shiftCardInvoiceMonth(delta) {
    await setCardInvoiceMonth(shiftMonth(state.cardInvoiceMonth, delta));
  }

  async function setCardInvoiceMonth(month) {
    if (!isValidMonthValue(month)) {
      return;
    }
    state.cardInvoiceMonth = month;
    resetCardTransactionForm();
    setMessage(cardInvoiceMessage, "");
    await loadCardInvoice();
    renderCreditCards();
  }

  function creditCardCurrency(cardId) {
    const card = state.creditCards.find((entry) => String(entry.id) === String(cardId));
    return card ? card.currency : "BRL";
  }

  return {
    loadCreditCards,
    loadArchivedCreditCards,
    loadCardInvoice,
    ensureSelectedCreditCard,
    renderCreditCards,
    renderCardInvoice,
    renderCreditCardPreferredPaymentAccounts,
    renderCardTransactionCategories,
    renderCardTransactionSubcategories,
    resetCreditCardForm,
    resetCardTransactionForm,
    updateCardSeriesState,
    setCardInvoiceMonth,
    shiftCardInvoiceMonth,
    creditCardCurrency,
  };
}
