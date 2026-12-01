/* Safe, data-driven charts that remain friendly when the ledger is empty. */
(function () {
  "use strict";
  const colors = ["#fb7185", "#6ee7b7", "#7dd3fc", "#c4b5fd", "#fde047", "#fdba74", "#f9a8d4"];
  let categoryChart;
  let trendChart;

  function destroyCharts() {
    if (categoryChart) categoryChart.destroy();
    if (trendChart) trendChart.destroy();
    categoryChart = null;
    trendChart = null;
  }

  function svgNode(name, attributes, textContent) {
    const node = document.createElementNS("http://www.w3.org/2000/svg", name);
    Object.keys(attributes || {}).forEach((key) => node.setAttribute(key, attributes[key]));
    if (textContent !== undefined) node.textContent = textContent;
    return node;
  }

  function installSvg(wrap, canvasId, accessibleLabel, children) {
    const canvas = document.getElementById(canvasId);
    let svg = wrap.querySelector(".fallback-chart");
    if (!svg) {
      svg = svgNode("svg", {
        class: "fallback-chart",
        viewBox: "0 0 520 230",
        role: "img",
        "aria-label": accessibleLabel,
        preserveAspectRatio: "xMidYMid meet",
      });
      wrap.appendChild(svg);
    }
    canvas.hidden = true;
    svg.replaceChildren(...children);
  }

  function renderCategorySvg(wrap, groups) {
    const total = groups.reduce((sum, item) => sum + item.total, 0);
    const circumference = 2 * Math.PI * 68;
    let offset = 0;
    const nodes = [];
    groups.forEach((item, index) => {
      const length = total ? (item.total / total) * circumference : 0;
      nodes.push(svgNode("circle", {
        cx: 125, cy: 112, r: 68, fill: "none", stroke: colors[index % colors.length],
        "stroke-width": 28, "stroke-dasharray": `${length} ${circumference - length}`,
        "stroke-dashoffset": -offset, transform: "rotate(-90 125 112)",
      }));
      offset += length;
    });
    nodes.push(svgNode("circle", { cx: 125, cy: 112, r: 48, fill: "#fff" }));
    nodes.push(svgNode("text", { x: 125, y: 108, "text-anchor": "middle", fill: "#77736a", "font-size": 13, "font-weight": 700 }, "SPENT"));
    nodes.push(svgNode("text", { x: 125, y: 130, "text-anchor": "middle", fill: "#18181b", "font-size": 15, "font-weight": 800 }, "₹" + Math.round(total).toLocaleString("en-IN")));
    groups.slice(0, 6).forEach((item, index) => {
      const y = 44 + index * 29;
      nodes.push(svgNode("rect", { x: 265, y: y - 10, width: 12, height: 12, rx: 3, fill: colors[index % colors.length], stroke: "#18181b", "stroke-width": 1.5 }));
      nodes.push(svgNode("text", { x: 285, y, fill: "#18181b", "font-size": 12, "font-weight": 700 }, item.category));
      nodes.push(svgNode("text", { x: 500, y, fill: "#18181b", "font-size": 11, "font-weight": 700, "text-anchor": "end" }, "₹" + Math.round(item.total).toLocaleString("en-IN")));
    });
    installSvg(wrap, "categoryChart", "Spending by category chart", nodes);
  }

  function renderTrendSvg(wrap, trends) {
    const maximum = Math.max(1, ...trends.flatMap((item) => [item.income, item.expenses]));
    const chartTop = 18;
    const chartBottom = 183;
    const chartHeight = chartBottom - chartTop;
    const nodes = [];
    for (let line = 0; line < 4; line += 1) {
      const y = chartTop + (chartHeight / 3) * line;
      nodes.push(svgNode("line", { x1: 38, y1: y, x2: 510, y2: y, stroke: "#18181b1c", "stroke-width": 1 }));
    }
    const groupWidth = 472 / Math.max(trends.length, 1);
    trends.forEach((item, index) => {
      const center = 38 + groupWidth * index + groupWidth / 2;
      const barWidth = Math.min(20, groupWidth * 0.3);
      const incomeHeight = (item.income / maximum) * chartHeight;
      const expenseHeight = (item.expenses / maximum) * chartHeight;
      nodes.push(svgNode("rect", { x: center - barWidth - 2, y: chartBottom - incomeHeight, width: barWidth, height: Math.max(incomeHeight, 1), rx: 3, fill: "#6ee7b7", stroke: "#18181b", "stroke-width": 1.5 }));
      nodes.push(svgNode("rect", { x: center + 2, y: chartBottom - expenseHeight, width: barWidth, height: Math.max(expenseHeight, 1), rx: 3, fill: "#fb7185", stroke: "#18181b", "stroke-width": 1.5 }));
      nodes.push(svgNode("text", { x: center, y: 210, "text-anchor": "middle", fill: "#555", "font-size": 11, "font-weight": 700 }, item.label));
    });
    installSvg(wrap, "trendChart", "Monthly income and expense chart", nodes);
  }

  function renderCharts(categories, trends) {
    const categoryCanvas = document.getElementById("categoryChart");
    const trendCanvas = document.getElementById("trendChart");
    const categoryEmpty = document.getElementById("categoryEmpty");
    const trendEmpty = document.getElementById("trendEmpty");
    if (!categoryCanvas || !trendCanvas) return;
    destroyCharts();
    categoryCanvas.hidden = false;
    trendCanvas.hidden = false;
    categoryCanvas.parentElement.querySelectorAll(".fallback-chart").forEach((svg) => svg.remove());
    const expenseGroups = categories.filter((item) => item.transaction_type === "expense");
    const categoryHasData = expenseGroups.length > 0;
    const trendsHaveData = trends.some((point) => point.income > 0 || point.expenses > 0);
    categoryCanvas.hidden = !categoryHasData;
    trendCanvas.hidden = !trendsHaveData;
    categoryEmpty.hidden = categoryHasData;
    trendEmpty.hidden = trendsHaveData;
    if (typeof window.Chart === "undefined") {
      if (categoryHasData) renderCategorySvg(categoryCanvas.parentElement, expenseGroups);
      else categoryCanvas.hidden = true;
      if (trendsHaveData) renderTrendSvg(trendCanvas.parentElement, trends);
      else trendCanvas.hidden = true;
      return;
    }
    if (categoryHasData) {
      categoryChart = new Chart(categoryCanvas, {
        type: "doughnut",
        data: {
          labels: expenseGroups.map((item) => item.category),
          datasets: [{ data: expenseGroups.map((item) => item.total), backgroundColor: colors, borderColor: "#18181b", borderWidth: 2, hoverOffset: 7 }],
        },
        options: {
          responsive: true, maintainAspectRatio: false, cutout: "59%",
          plugins: { legend: { position: "right", labels: { color: "#18181b", usePointStyle: true, pointStyle: "rectRounded", padding: 14, font: { family: "DM Sans", size: 10, weight: 700 } } } },
        },
      });
    }
    if (trendsHaveData) {
      trendChart = new Chart(trendCanvas, {
        type: "bar",
        data: {
          labels: trends.map((item) => item.label),
          datasets: [
            { label: "In", data: trends.map((item) => item.income), backgroundColor: "#6ee7b7", borderColor: "#18181b", borderWidth: 2, borderRadius: 5 },
            { label: "Out", data: trends.map((item) => item.expenses), backgroundColor: "#fb7185", borderColor: "#18181b", borderWidth: 2, borderRadius: 5 },
          ],
        },
        options: {
          responsive: true, maintainAspectRatio: false,
          plugins: { legend: { display: false } },
          scales: {
            x: { grid: { display: false }, ticks: { color: "#555", font: { family: "DM Sans", size: 10, weight: 700 } } },
            y: { beginAtZero: true, grid: { color: "#18181b12" }, ticks: { color: "#555", font: { family: "DM Sans", size: 9 }, callback: (value) => "₹" + value } },
          },
        },
      });
    }
  }
  window.VoiceLedgerCharts = { renderCharts };
})();
