const fmtBRL = new Intl.NumberFormat("pt-BR", {
  style: "currency",
  currency: "BRL",
  maximumFractionDigits: 0,
});
const fmtBRLFull = new Intl.NumberFormat("pt-BR", {
  style: "currency",
  currency: "BRL",
});
const fmtBRLCompact = (val) => {
  if (val >= 1_000_000) return `R$ ${(val / 1_000_000).toFixed(1).replace(".", ",")} mi`;
  if (val >= 1_000) return `R$ ${Math.round(val / 1_000)} mil`;
  return fmtBRL.format(val);
};
const fmtInt = new Intl.NumberFormat("pt-BR");
const fmtPct = (v) => `${v.toFixed(1).replace(".", ",")}%`;

const MESES = ["Jan", "Fev", "Mar", "Abr", "Mai", "Jun", "Jul", "Ago", "Set", "Out", "Nov", "Dez"];
const formatarAnoMes = (ym) => {
  const [ano, mes] = ym.split("-");
  return `${MESES[Number(mes) - 1]}/${ano.slice(2)}`;
};

const CORES = {
  emerald: "#10b981",
  indigo: "#6366f1",
  sky: "#38bdf8",
  amber: "#f59e0b",
  rose: "#f43f5e",
  violet: "#a78bfa",
};

let dataset = null;
const charts = {};

function renderChart(id, config) {
  if (charts[id]) charts[id].destroy();
  const ctx = document.getElementById(id).getContext("2d");
  charts[id] = new Chart(ctx, config);
}

function preencherSelect(id, valores, rotuloTodos) {
  const el = document.getElementById(id);
  el.innerHTML = `<option value="Todos">${rotuloTodos}</option>`;
  valores.forEach((v) => {
    const opt = document.createElement("option");
    opt.value = String(v);
    opt.textContent = String(v);
    el.appendChild(opt);
  });
}

function lerFiltros() {
  return {
    ano: document.getElementById("filter-ano").value,
    regiao: document.getElementById("filter-regiao").value,
    categoria: document.getElementById("filter-categoria").value,
  };
}

function passaFiltro(row, f) {
  if (f.ano !== "Todos" && String(row.ano) !== f.ano) return false;
  if (f.regiao !== "Todos" && row.regiao !== f.regiao) return false;
  if (f.categoria !== "Todos" && row.categoria !== f.categoria) return false;
  return true;
}

function atualizarDashboard() {
  const f = lerFiltros();
  const vendas = dataset.cubo_vendas.filter((r) => passaFiltro(r, f));
  const canais = dataset.cubo_canais.filter((r) => passaFiltro(r, f));
  const produtos = dataset.cubo_produtos.filter((r) => passaFiltro(r, f));

  // --- KPIs ---
  let receita = 0, lucro = 0, pedidosTotais = 0, pedidosConcluidos = 0, devolvidos = 0;
  let somaAval = 0, qtdAval = 0, somaDias = 0, qtdDias = 0;

  const porMes = {};
  const porStatus = { Concluído: 0, Devolvido: 0, Cancelado: 0 };
  const porCategoria = {};
  const porRegiao = {};

  for (const r of vendas) {
    pedidosTotais += r.pedidos;
    porStatus[r.status] = (porStatus[r.status] || 0) + r.pedidos;
    if (r.status === "Devolvido") devolvidos += r.pedidos;

    if (r.status === "Concluído") {
      pedidosConcluidos += r.pedidos;
      receita += r.receita;
      lucro += r.lucro;
      somaAval += r.soma_avaliacao;
      qtdAval += r.qtd_avaliacao;
      somaDias += r.soma_dias;
      qtdDias += r.qtd_dias;

      porMes[r.ano_mes] ??= { receita: 0, lucro: 0 };
      porMes[r.ano_mes].receita += r.receita;
      porMes[r.ano_mes].lucro += r.lucro;

      porCategoria[r.categoria] = (porCategoria[r.categoria] || 0) + r.receita;
      porRegiao[r.regiao] = (porRegiao[r.regiao] || 0) + r.receita;
    }
  }

  const margem = receita > 0 ? (lucro / receita) * 100 : 0;
  const ticket = pedidosConcluidos > 0 ? receita / pedidosConcluidos : 0;
  const taxaDevolucao = pedidosTotais > 0 ? (devolvidos / pedidosTotais) * 100 : 0;
  const avalMedia = qtdAval > 0 ? somaAval / qtdAval : 0;
  const prazoMedio = qtdDias > 0 ? somaDias / qtdDias : 0;

  document.getElementById("kpi-receita").textContent = fmtBRL.format(receita);
  document.getElementById("kpi-pedidos").textContent = `Pedidos concluídos: ${fmtInt.format(pedidosConcluidos)}`;
  document.getElementById("kpi-lucro").textContent = fmtBRL.format(lucro);
  document.getElementById("kpi-margem").textContent = `Margem líquida: ${fmtPct(margem)}`;
  document.getElementById("kpi-ticket").textContent = fmtBRLFull.format(ticket);
  document.getElementById("kpi-devolucao").textContent = `Taxa de devolução: ${fmtPct(taxaDevolucao)}`;
  document.getElementById("kpi-avaliacao").textContent = qtdAval > 0 ? `${avalMedia.toFixed(2).replace(".", ",")} / 5` : "—";
  document.getElementById("kpi-prazo").textContent = qtdDias > 0 ? `Prazo médio: ${prazoMedio.toFixed(1).replace(".", ",")} dias` : "Prazo médio: —";

  // --- Configurações padrão Chart.js para tema escuro ---
  Chart.defaults.color = "#94a3b8";
  Chart.defaults.borderColor = "rgba(148, 163, 184, 0.14)";
  Chart.defaults.font.family = "'Inter', sans-serif";

  // 1. Evolução mensal
  const mesesOrd = Object.keys(porMes).sort();
  renderChart("chart-mensal", {
    type: "line",
    data: {
      labels: mesesOrd.map(formatarAnoMes),
      datasets: [
        {
          label: "Faturamento",
          data: mesesOrd.map((m) => porMes[m].receita),
          borderColor: CORES.emerald,
          backgroundColor: "rgba(16, 185, 129, 0.12)",
          fill: true,
          tension: 0.3,
        },
        {
          label: "Lucro",
          data: mesesOrd.map((m) => porMes[m].lucro),
          borderColor: CORES.indigo,
          backgroundColor: "transparent",
          tension: 0.3,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      scales: { y: { ticks: { callback: (v) => fmtBRLCompact(v) } } },
      plugins: { tooltip: { callbacks: { label: (ctx) => `${ctx.dataset.label}: ${fmtBRL.format(ctx.parsed.y)}` } } },
    },
  });

  // 2. Status dos pedidos
  renderChart("chart-status", {
    type: "doughnut",
    data: {
      labels: ["Concluído", "Devolvido", "Cancelado"],
      datasets: [{
        data: [porStatus.Concluído, porStatus.Devolvido, porStatus.Cancelado],
        backgroundColor: [CORES.emerald, CORES.amber, CORES.rose],
        borderWidth: 0,
      }],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      cutout: "66%",
      plugins: {
        legend: { position: "bottom" },
        tooltip: { callbacks: { label: (c) => `${c.label}: ${fmtInt.format(c.parsed)} pedidos` } },
      },
    },
  });

  // 3. Categorias
  const cats = Object.entries(porCategoria).sort((a, b) => b[1] - a[1]);
  renderChart("chart-categoria", {
    type: "bar",
    data: {
      labels: cats.map(([k]) => k),
      datasets: [{ label: "Faturamento", data: cats.map(([, v]) => v), backgroundColor: CORES.indigo, borderRadius: 6 }],
    },
    options: {
      indexAxis: "y",
      responsive: true,
      maintainAspectRatio: false,
      scales: { x: { ticks: { callback: (v) => fmtBRLCompact(v) } } },
      plugins: { legend: { display: false }, tooltip: { callbacks: { label: (c) => fmtBRL.format(c.parsed.x) } } },
    },
  });

  // 4. Regiões
  const regs = Object.entries(porRegiao).sort((a, b) => b[1] - a[1]);
  renderChart("chart-regiao", {
    type: "bar",
    data: {
      labels: regs.map(([k]) => k),
      datasets: [{ label: "Faturamento", data: regs.map(([, v]) => v), backgroundColor: CORES.sky, borderRadius: 6 }],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      scales: { y: { ticks: { callback: (v) => fmtBRLCompact(v) } } },
      plugins: { legend: { display: false }, tooltip: { callbacks: { label: (c) => fmtBRL.format(c.parsed.y) } } },
    },
  });

  // 5. Canais de venda
  const porCanal = {};
  for (const r of canais) porCanal[r.canal] = (porCanal[r.canal] || 0) + r.receita;
  const cans = Object.entries(porCanal).sort((a, b) => b[1] - a[1]);
  renderChart("chart-canal", {
    type: "doughnut",
    data: {
      labels: cans.map(([k]) => k),
      datasets: [{
        data: cans.map(([, v]) => v),
        backgroundColor: [CORES.indigo, CORES.emerald, CORES.violet],
        borderWidth: 0,
      }],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      cutout: "60%",
      plugins: { legend: { position: "bottom" }, tooltip: { callbacks: { label: (c) => `${c.label}: ${fmtBRL.format(c.parsed)}` } } },
    },
  });

  // 6. Top 10 produtos
  const mapaProd = {};
  for (const r of produtos) {
    mapaProd[r.produto] ??= { produto: r.produto, categoria: r.categoria, pedidos: 0, receita: 0, lucro: 0 };
    mapaProd[r.produto].pedidos += r.pedidos;
    mapaProd[r.produto].receita += r.receita;
    mapaProd[r.produto].lucro += r.lucro;
  }
  const top10 = Object.values(mapaProd).sort((a, b) => b.receita - a.receita).slice(0, 10);
  document.getElementById("tabela-produtos").innerHTML = top10
    .map((p) => {
      const m = p.receita > 0 ? (p.lucro / p.receita) * 100 : 0;
      return `<tr>
        <td>${p.produto}</td>
        <td>${p.categoria}</td>
        <td class="num">${fmtInt.format(p.pedidos)}</td>
        <td class="num">${fmtBRL.format(p.receita)}</td>
        <td class="num">${fmtBRL.format(p.lucro)}</td>
        <td class="num">${fmtPct(m)}</td>
      </tr>`;
    })
    .join("");
}

function renderAuditoria(a) {
  const itens = [
    ["Registros brutos", a.registros_brutos],
    ["Registros válidos", a.registros_limpos],
    ["Duplicatas removidas", a.duplicatas_removidas],
    ["Datas inválidas", a.datas_invalidas],
    ["Qtds inválidas/outliers", a.qtd_invalidas],
    ["Estados padronizados", a.estados_padronizados],
    ["Moedas normalizadas", a.moedas_padronizadas],
    ["Nulos imputados", a.nulos_tratados],
  ];
  document.getElementById("audit-grid").innerHTML = itens
    .map(([rotulo, val]) => `<div class="audit-item"><strong>${fmtInt.format(val)}</strong><span>${rotulo}</span></div>`)
    .join("");
}

async function iniciar() {
  try {
    const resp = await fetch("./data/dashboard_data.json");
    if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
    dataset = await resp.json();

    document.getElementById("updated-at").textContent = `Base ETL: ${dataset.gerado_em}`;
    preencherSelect("filter-ano", dataset.filtros.anos, "Todos");
    preencherSelect("filter-regiao", dataset.filtros.regioes, "Todas");
    preencherSelect("filter-categoria", dataset.filtros.categorias, "Todas");

    ["filter-ano", "filter-regiao", "filter-categoria"].forEach((id) => {
      document.getElementById(id).addEventListener("change", atualizarDashboard);
    });
    document.getElementById("btn-reset").addEventListener("click", () => {
      document.getElementById("filter-ano").value = "Todos";
      document.getElementById("filter-regiao").value = "Todos";
      document.getElementById("filter-categoria").value = "Todos";
      atualizarDashboard();
    });

    renderAuditoria(dataset.auditoria);
    atualizarDashboard();
  } catch (err) {
    const banner = document.getElementById("error-banner");
    banner.hidden = false;
    banner.textContent = `Não foi possível carregar docs/data/dashboard_data.json (${err.message}). Execute os scripts Python e abra via servidor HTTP local (ex.: python iniciar_localhost.py).`;
  }
}

document.addEventListener("DOMContentLoaded", iniciar);
