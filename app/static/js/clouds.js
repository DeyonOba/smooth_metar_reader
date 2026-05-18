/* global window */
(function () {
  "use strict";

  const SVG_NS = "http://www.w3.org/2000/svg";
  const WIDTH = 320, HEIGHT = 300;
  const PADDING_TOP = 16, PADDING_BOTTOM = 28, PADDING_LEFT = 8, PADDING_RIGHT = 12;
  const PLOT_TOP = PADDING_TOP, PLOT_BOTTOM = HEIGHT - PADDING_BOTTOM;

  const COVERAGE_OPACITY = {
    FEW: 0.25,
    SCT: 0.5,
    BKN: 0.75,
    OVC: 0.95,
  };
  const COVERAGE_LABEL = {
    FEW: "Few", SCT: "Scattered", BKN: "Broken", OVC: "Overcast",
  };
  const CLEAR_LABELS = {
    SKC: "Sky clear",
    CLR: "Clear below 12,000 ft",
    NSC: "No significant cloud",
    NCD: "No cloud detected",
  };

  function el(name, attrs, text) {
    const node = document.createElementNS(SVG_NS, name);
    if (attrs) {
      for (const k in attrs) node.setAttribute(k, attrs[k]);
    }
    if (text != null) node.textContent = text;
    return node;
  }

  function altitudeToY(altFt, maxAlt) {
    const ratio = altFt / maxAlt;
    return PLOT_BOTTOM - ratio * (PLOT_BOTTOM - PLOT_TOP);
  }

  function emptySky(container, label) {
    container.innerHTML = "";
    const div = document.createElement("div");
    div.className = "clouds-empty";
    div.textContent = label || "Clear";
    container.appendChild(div);
  }

  function renderClouds(container, clouds, vvFt, cavok) {
    container.innerHTML = "";

    // Determine "clear" outcomes
    const hasLayers = clouds && clouds.some((c) => c.base_ft != null);
    if (!hasLayers && (vvFt == null) && !cavok) {
      // Possibly a CLR/SKC/NSC layer present
      const code = (clouds && clouds[0] && clouds[0].coverage) || null;
      const label = code ? (CLEAR_LABELS[code] || "Clear") : "Clear";
      emptySky(container, label);
      return;
    }
    if (cavok && !hasLayers && vvFt == null) {
      emptySky(container, "CAVOK — Ceiling and visibility OK");
      return;
    }

    // Auto-scale max altitude: highest base + 20%, with floor at 5000 ft and ceiling at 25000 ft
    let highest = 0;
    if (clouds) for (const c of clouds) if (c.base_ft != null && c.base_ft > highest) highest = c.base_ft;
    if (vvFt != null && vvFt > highest) highest = vvFt;
    const maxAlt = Math.min(25000, Math.max(5000, Math.round(highest * 1.2 / 1000) * 1000 || 5000));

    const svg = el("svg", {
      viewBox: `0 0 ${WIDTH} ${HEIGHT}`,
      preserveAspectRatio: "xMidYMid meet",
      role: "img",
      "aria-label": "Cloud layers",
    });

    // Background sky gradient
    const defs = el("defs");
    const grad = el("linearGradient", { id: "skyGrad", x1: 0, y1: 0, x2: 0, y2: 1 });
    grad.appendChild(el("stop", { offset: "0%", "stop-color": "#1d2c44" }));
    grad.appendChild(el("stop", { offset: "100%", "stop-color": "#0f1724" }));
    defs.appendChild(grad);

    // Hatch pattern for vertical visibility
    const pattern = el("pattern", {
      id: "vvHatch", width: 8, height: 8, patternUnits: "userSpaceOnUse",
      patternTransform: "rotate(45)",
    });
    pattern.appendChild(el("rect", { width: 8, height: 8, fill: "#f5b342", "fill-opacity": 0.15 }));
    pattern.appendChild(el("line", { x1: 0, y1: 0, x2: 0, y2: 8, stroke: "#f5b342", "stroke-width": 2, "stroke-opacity": 0.6 }));
    defs.appendChild(pattern);
    svg.appendChild(defs);

    svg.appendChild(el("rect", {
      x: PADDING_LEFT, y: PLOT_TOP,
      width: WIDTH - PADDING_LEFT - PADDING_RIGHT,
      height: PLOT_BOTTOM - PLOT_TOP,
      fill: "url(#skyGrad)",
      rx: 6,
    }));

    // Y-axis altitude ticks
    const tickStep = maxAlt <= 5000 ? 1000 : maxAlt <= 10000 ? 2000 : 5000;
    for (let alt = 0; alt <= maxAlt; alt += tickStep) {
      const y = altitudeToY(alt, maxAlt);
      svg.appendChild(el("line", {
        x1: PADDING_LEFT, y1: y,
        x2: WIDTH - PADDING_RIGHT, y2: y,
        stroke: "#2a3a52", "stroke-width": 0.5, "stroke-dasharray": "2 3",
      }));
      svg.appendChild(el("text", {
        x: PADDING_LEFT + 4, y: y - 2,
        fill: "#5b6b85", "font-size": 10,
        "font-family": "system-ui, sans-serif",
      }, `${(alt / 1000).toFixed(0)}k ft`));
    }

    // Vertical visibility (full-height hatched band)
    if (vvFt != null) {
      const yTop = altitudeToY(vvFt, maxAlt);
      svg.appendChild(el("rect", {
        x: PADDING_LEFT, y: yTop,
        width: WIDTH - PADDING_LEFT - PADDING_RIGHT,
        height: PLOT_BOTTOM - yTop,
        fill: "url(#vvHatch)", rx: 4,
      }));
      svg.appendChild(el("text", {
        x: WIDTH - PADDING_RIGHT - 6, y: yTop + 14,
        fill: "#f5b342", "text-anchor": "end",
        "font-size": 11, "font-weight": 600,
        "font-family": "system-ui, sans-serif",
      }, `VV ${vvFt.toLocaleString()} ft`));
    }

    // Cloud bands
    if (clouds) {
      for (const c of clouds) {
        if (c.base_ft == null) continue;
        const opacity = COVERAGE_OPACITY[c.coverage] || 0.5;
        const y = altitudeToY(c.base_ft, maxAlt);
        const bandHeight = 14;
        svg.appendChild(el("rect", {
          x: PADDING_LEFT + 4, y: y - bandHeight / 2,
          width: WIDTH - PADDING_LEFT - PADDING_RIGHT - 8,
          height: bandHeight,
          fill: "#e8eef7", "fill-opacity": opacity, rx: 6,
        }));
        const labelParts = [`${COVERAGE_LABEL[c.coverage] || c.coverage} at ${c.base_ft.toLocaleString()} ft`];
        if (c.cloud_type === "CB") labelParts.push("(CB)");
        if (c.cloud_type === "TCU") labelParts.push("(TCU)");
        svg.appendChild(el("text", {
          x: WIDTH - PADDING_RIGHT - 6, y: y - 8,
          fill: "#e8eef7", "text-anchor": "end",
          "font-size": 11, "font-weight": 500,
          "font-family": "system-ui, sans-serif",
        }, labelParts.join(" ")));
      }
    }

    container.appendChild(svg);
  }

  window.renderClouds = renderClouds;
})();
