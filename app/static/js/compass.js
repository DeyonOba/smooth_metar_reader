/* global window */
(function () {
  "use strict";

  const SVG_NS = "http://www.w3.org/2000/svg";
  const CX = 100, CY = 100, R_OUTER = 92, R_TICK = 84, R_TICK_MAJOR = 78, R_LABEL = 66;

  function el(name, attrs, text) {
    const node = document.createElementNS(SVG_NS, name);
    if (attrs) {
      for (const k in attrs) node.setAttribute(k, attrs[k]);
    }
    if (text != null) node.textContent = text;
    return node;
  }

  function polarToXY(deg, radius) {
    const rad = ((deg - 90) * Math.PI) / 180;
    return [CX + radius * Math.cos(rad), CY + radius * Math.sin(rad)];
  }

  function buildBase(svg) {
    // outer ring
    svg.appendChild(el("circle", { cx: CX, cy: CY, r: R_OUTER, fill: "#131c2c", stroke: "#2a3a52", "stroke-width": 1 }));

    // ticks every 10 degrees, major every 30
    for (let deg = 0; deg < 360; deg += 10) {
      const isMajor = deg % 30 === 0;
      const r1 = isMajor ? R_TICK_MAJOR : R_TICK;
      const [x1, y1] = polarToXY(deg, r1);
      const [x2, y2] = polarToXY(deg, R_OUTER - 2);
      svg.appendChild(el("line", {
        x1, y1, x2, y2,
        stroke: isMajor ? "#5eb8ff" : "#3b4d6c",
        "stroke-width": isMajor ? 1.5 : 1,
      }));
    }

    // cardinal labels
    const labels = { 0: "N", 90: "E", 180: "S", 270: "W" };
    Object.keys(labels).forEach((key) => {
      const deg = Number(key);
      const [x, y] = polarToXY(deg, R_LABEL);
      svg.appendChild(el("text", {
        x, y,
        fill: deg === 0 ? "#5eb8ff" : "#9aa9bd",
        "text-anchor": "middle",
        "dominant-baseline": "middle",
        "font-size": 14,
        "font-weight": 600,
        "font-family": "system-ui, sans-serif",
      }, labels[deg]));
    });
  }

  function buildVariableArc(svg, from, to) {
    // arc from `from` to `to` clockwise; if to < from we still go clockwise.
    const start = polarToXY(from, R_OUTER - 6);
    const end = polarToXY(to, R_OUTER - 6);
    let sweep = (to - from + 360) % 360;
    const largeArc = sweep > 180 ? 1 : 0;
    const d = `M ${CX} ${CY} L ${start[0]} ${start[1]} A ${R_OUTER - 6} ${R_OUTER - 6} 0 ${largeArc} 1 ${end[0]} ${end[1]} Z`;
    svg.appendChild(el("path", {
      d,
      fill: "rgba(94, 184, 255, 0.18)",
      stroke: "rgba(94, 184, 255, 0.5)",
      "stroke-width": 1,
    }));
  }

  function buildArrow(svg, dirDeg) {
    // Arrow points outward in the FROM direction (aviation convention).
    // We draw it as a polygon centered at origin facing "up" (negative Y), then rotate.
    const arrow = el("polygon", {
      points: "0,-72 -10,-50 0,-58 10,-50",
      fill: "#5eb8ff",
      stroke: "#7ac8ff",
      "stroke-width": 1,
      transform: `translate(${CX} ${CY}) rotate(${dirDeg})`,
    });
    svg.appendChild(arrow);
    // small hub
    svg.appendChild(el("circle", { cx: CX, cy: CY, r: 4, fill: "#5eb8ff" }));
  }

  function renderCenterText(svg, lines) {
    const baseY = CY - 6 * (lines.length - 1);
    lines.forEach((line, i) => {
      svg.appendChild(el("text", {
        x: CX, y: baseY + i * 18,
        fill: "#e8eef7",
        "text-anchor": "middle",
        "dominant-baseline": "middle",
        "font-size": line.size || 14,
        "font-weight": 600,
        "font-family": "system-ui, sans-serif",
      }, line.text));
    });
  }

  function renderCompass(container, wind) {
    container.innerHTML = "";
    const svg = el("svg", {
      viewBox: "0 0 200 200",
      width: 200,
      height: 200,
      role: "img",
      "aria-label": "Wind direction compass",
    });
    buildBase(svg);

    if (!wind) {
      renderCenterText(svg, [{ text: "—", size: 16 }]);
      container.appendChild(svg);
      return;
    }

    if (wind.is_calm) {
      renderCenterText(svg, [{ text: "CALM", size: 14 }]);
      container.appendChild(svg);
      return;
    }

    if (wind.variable_from_deg != null && wind.variable_to_deg != null) {
      buildVariableArc(svg, wind.variable_from_deg, wind.variable_to_deg);
    }

    if (wind.is_variable && wind.direction_deg == null) {
      renderCenterText(svg, [{ text: "VRB", size: 14 }, { text: `${wind.speed_kt} kt`, size: 12 }]);
    } else if (wind.direction_deg != null) {
      buildArrow(svg, wind.direction_deg);
      const lines = [{ text: `${String(wind.direction_deg).padStart(3, "0")}°`, size: 14 }];
      const speedText = wind.gust_kt != null
        ? `${wind.speed_kt}G${wind.gust_kt} kt`
        : `${wind.speed_kt} kt`;
      lines.push({ text: speedText, size: 12 });
      renderCenterText(svg, lines);
    }
    container.appendChild(svg);
  }

  window.renderCompass = renderCompass;
})();
