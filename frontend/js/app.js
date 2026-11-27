const elements = {
  tabButtons: document.querySelectorAll(".tab-btn"),
  tabContents: document.querySelectorAll(".tab-content"),
  anonymousCheckbox: document.querySelector("#anonima"),
  identificationField: document.querySelector("#campo-identificacao"),
  identificationInput: document.querySelector("#identificacao"),
  reportForm: document.querySelector("#form-denuncia"),
  reportResult: document.querySelector("#resultado-denuncia"),
  trackingForm: document.querySelector("#form-acompanhar"),
  trackingResult: document.querySelector("#resultado-protocolo"),
  loginForm: document.querySelector("#form-login"),
  loginError: document.querySelector("#erro-login"),
  loginBox: document.querySelector("#login-dpo-box"),
  authenticatedArea: document.querySelector("#area-autenticada"),
  loggedInInfo: document.querySelector("#info-dpo-logado"),
  logoutButton: document.querySelector("#btn-logout"),
  reportsContainer: document.querySelector("#lista-denuncias-dpo"),
  auditTableBody: document.querySelector("#tabela-auditoria"),
};

let dpoToken = null;

function setElementText(element, text) {
  element.textContent = text;
}

function showElement(element) {
  element.classList.remove("hidden");
}

function hideElement(element) {
  element.classList.add("hidden");
}

function setAlert(element, message, type = "success") {
  element.className = `alert ${type}`;
  setElementText(element, message);
  showElement(element);
}

function createElement(tagName, className, text) {
  const element = document.createElement(tagName);
  if (className) {
    element.className = className;
  }
  if (text !== undefined) {
    setElementText(element, text);
  }
  return element;
}

async function requestJson(url, options = {}) {
  let response;

  try {
    response = await fetch(url, options);
  } catch {
    throw new Error("Não foi possível conectar ao servidor.");
  }

  let data = null;
  try {
    data = await response.json();
  } catch {
    if (response.ok) {
      throw new Error("Resposta inválida recebida do servidor.");
    }
  }

  if (!response.ok) {
    const detail = data?.detail;
    if (typeof detail === "string") {
      throw new Error(detail);
    }
    if (Array.isArray(detail)) {
      throw new Error(detail.map((item) => item.msg || "Dados inválidos.").join(" "));
    }
    throw new Error("A operação não pôde ser concluída.");
  }

  return data;
}

function authenticatedHeaders() {
  return {
    Authorization: `Bearer ${dpoToken}`,
  };
}

function activateTab(button) {
  elements.tabButtons.forEach((tabButton) => {
    tabButton.classList.toggle("active", tabButton === button);
  });

  elements.tabContents.forEach((tabContent) => {
    tabContent.classList.toggle("active", tabContent.id === button.dataset.tab);
  });
}

elements.tabButtons.forEach((button) => {
  button.addEventListener("click", () => activateTab(button));
});

function updateIdentificationVisibility() {
  const isAnonymous = elements.anonymousCheckbox.checked;
  elements.identificationField.classList.toggle("hidden", isAnonymous);

  if (isAnonymous) {
    elements.identificationInput.value = "";
  }
}

elements.anonymousCheckbox.addEventListener("change", updateIdentificationVisibility);

elements.reportForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  hideElement(elements.reportResult);

  const submitButton = event.submitter;
  submitButton.disabled = true;

  const payload = {
    tipo_relator: document.querySelector("#tipo_relator").value,
    categoria: document.querySelector("#categoria").value,
    anonima: elements.anonymousCheckbox.checked,
    identificacao: elements.anonymousCheckbox.checked
      ? null
      : elements.identificationInput.value.trim() || null,
    descricao: document.querySelector("#descricao").value.trim(),
  };

  try {
    const data = await requestJson("/api/denuncias/", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });

    const message = `Denúncia registrada com sucesso! Protocolo: ${data.protocolo}. ${
      data.anonima
        ? "Modo anônimo: sua identificação não foi armazenada."
        : "Modo identificado: sua identificação foi criptografada."
    }`;
    setAlert(elements.reportResult, message, "success");
    elements.reportForm.reset();
    elements.anonymousCheckbox.checked = true;
    updateIdentificationVisibility();
  } catch (error) {
    setAlert(elements.reportResult, error.message, "error");
  } finally {
    submitButton.disabled = false;
  }
});

elements.trackingForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  hideElement(elements.trackingResult);

  const submitButton = event.submitter;
  submitButton.disabled = true;
  const protocolo = document.querySelector("#input-protocolo").value.trim();

  try {
    const data = await requestJson(
      `/api/denuncias/acompanhar/${encodeURIComponent(protocolo)}`
    );

    elements.trackingResult.replaceChildren();

    const fields = [
      ["Protocolo:", data.protocolo],
      ["Categoria:", data.categoria],
      ["Status atual:", data.status],
      [
        "Parecer do Encarregado:",
        data.parecer_dpo || "Aguardando análise do Encarregado.",
      ],
    ];

    fields.forEach(([label, value]) => {
      const paragraph = document.createElement("p");
      const strong = document.createElement("strong");
      strong.textContent = label;
      paragraph.append(strong, ` ${value}`);
      elements.trackingResult.appendChild(paragraph);
    });

    showElement(elements.trackingResult);
  } catch (error) {
    const paragraph = createElement("p");
    paragraph.style.color = "#991b1b";
    const strong = createElement("strong", null, "Erro:");
    paragraph.append(strong, ` ${error.message}`);
    elements.trackingResult.replaceChildren(paragraph);
    showElement(elements.trackingResult);
  } finally {
    submitButton.disabled = false;
  }
});

elements.loginForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  hideElement(elements.loginError);

  const submitButton = event.submitter;
  submitButton.disabled = true;

  const payload = {
    email: document.querySelector("#dpo-email").value.trim(),
    senha: document.querySelector("#dpo-senha").value,
  };

  try {
    const data = await requestJson("/api/auth/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });

    dpoToken = data.access_token;
    hideElement(elements.loginBox);
    showElement(elements.authenticatedArea);
    setElementText(
      elements.loggedInInfo,
      `Conectado como: ${data.usuario_nome} (${data.usuario_email})`
    );
    document.querySelector("#dpo-senha").value = "";
    await loadDpoDashboard();
  } catch (error) {
    setAlert(elements.loginError, error.message, "error");
  } finally {
    submitButton.disabled = false;
  }
});

elements.logoutButton.addEventListener("click", () => {
  dpoToken = null;
  hideElement(elements.authenticatedArea);
  showElement(elements.loginBox);
  elements.reportsContainer.replaceChildren();
  elements.auditTableBody.replaceChildren();
  elements.loginForm.reset();
});

function createReportCard(report) {
  const card = createElement("article", "denuncia-item");
  const header = document.createElement("header");
  const title = createElement(
    "strong",
    null,
    `${report.protocolo} — ${report.categoria} (${report.tipo_relator})`
  );
  const badge = createElement("span", "badge", report.status);
  header.append(title, badge);

  const identification = createElement(
    "p",
    null,
    report.anonima
      ? "Identificação: Anônima (Sigilo absoluto)"
      : `Identificação: ${report.identificacao || "Não informada"}`
  );

  const description = createElement("div", "denuncia-texto", report.descricao);

  const actions = createElement("div", "dpo-actions");
  const statusSelect = createElement("select");
  statusSelect.id = `status-${report.protocolo}`;

  const statusOptions = [
    ["RECEBIDA", "RECEBIDA"],
    ["EM_ANALISE", "EM_ANALISE"],
    ["MITIGADA", "MITIGADA"],
    ["ENCERRADA", "ENCERRADA"],
  ];

  statusOptions.forEach(([value, label]) => {
    const option = document.createElement("option");
    option.value = value;
    setElementText(option, label);
    option.selected = value === report.status;
    statusSelect.appendChild(option);
  });

  const opinionInput = document.createElement("input");
  opinionInput.type = "text";
  opinionInput.id = `parecer-${report.protocolo}`;
  opinionInput.value = report.parecer_dpo || "";
  opinionInput.placeholder = "Parecer público ao denunciante...";
  opinionInput.maxLength = 2000;

  const saveButton = createElement("button", "btn-primary", "Salvar");
  saveButton.type = "button";
  saveButton.addEventListener("click", () =>
    saveReportTreatment(report.protocolo, saveButton)
  );

  actions.append(statusSelect, opinionInput, saveButton);
  card.append(header, identification, description, actions);
  return card;
}

function renderReports(reports) {
  if (!reports.length) {
    elements.reportsContainer.replaceChildren(
      createElement("p", null, "Nenhuma denúncia registrada ainda.")
    );
    return;
  }

  elements.reportsContainer.replaceChildren(
    ...reports.map((report) => createReportCard(report))
  );
}

function renderAuditLogs(logs) {
  const rows = logs.map((log) => {
    const row = document.createElement("tr");
    const values = [
      new Date(log.data_hora).toLocaleString("pt-BR"),
      log.usuario_email,
      log.acao,
      log.protocolo_alvo || "-",
      log.detalhes,
    ];

    values.forEach((value, index) => {
      const cell = document.createElement("td");
      if (index === 2) {
        const code = document.createElement("code");
        setElementText(code, value);
        cell.appendChild(code);
      } else {
        setElementText(cell, value);
      }
      row.appendChild(cell);
    });

    return row;
  });

  elements.auditTableBody.replaceChildren(...rows);
}

async function loadDpoDashboard() {
  const headers = authenticatedHeaders();

  try {
    const [reports, logs] = await Promise.all([
      requestJson("/api/denuncias/", { headers }),
      requestJson("/api/denuncias/auditoria/logs", { headers }),
    ]);

    renderReports(reports);
    renderAuditLogs(logs);
  } catch (error) {
    if (error.message.toLowerCase().includes("token")) {
      dpoToken = null;
      hideElement(elements.authenticatedArea);
      showElement(elements.loginBox);
    }
    setAlert(elements.loginError, error.message, "error");
  }
}

async function saveReportTreatment(protocolo, saveButton) {
  const statusSelect = document.querySelector(`#status-${CSS.escape(protocolo)}`);
  const opinionInput = document.querySelector(`#parecer-${CSS.escape(protocolo)}`);
  saveButton.disabled = true;

  try {
    await requestJson(`/api/denuncias/${encodeURIComponent(protocolo)}`, {
      method: "PATCH",
      headers: {
        "Content-Type": "application/json",
        ...authenticatedHeaders(),
      },
      body: JSON.stringify({
        status: statusSelect.value,
        parecer_dpo: opinionInput.value.trim() || null,
      }),
    });
    await loadDpoDashboard();
  } catch (error) {
    setAlert(elements.loginError, error.message, "error");
  } finally {
    saveButton.disabled = false;
  }
}
