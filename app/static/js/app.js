/* global window, document, renderCompass, renderClouds, fetch */
(function () {
  "use strict";

  const els = {
    tabs: document.querySelectorAll(".tab"),
    panels: document.querySelectorAll(".tab-panel"),
    metarInput: document.getElementById("metar-input"),
    icaoInput: document.getElementById("icao-input"),
    decodeBtn: document.getElementById("decode-btn"),
    fetchBtn: document.getElementById("fetch-btn"),
    error: document.getElementById("error-banner"),
    results: document.getElementById("results"),
    station: document.getElementById("r-station"),
    observed: document.getElementById("r-observed"),
    modifier: document.getElementById("r-modifier"),
    raw: document.getElementById("r-raw"),
    windCompass: document.getElementById("wind-compass"),
    windDesc: document.getElementById("r-wind-desc"),
    visBig: document.getElementById("r-vis-big"),
    visDesc: document.getElementById("r-vis-desc"),
    temp: document.getElementById("r-temp"),
    altim: document.getElementById("r-altim"),
    weather: document.getElementById("r-weather"),
    clouds: document.getElementById("clouds-diagram"),
    remarksBlock: document.getElementById("remarks-block"),
    remarks: document.getElementById("r-remarks"),
    unrecognizedBlock: document.getElementById("unrecognized-block"),
    unrecognized: document.getElementById("r-unrecognized"),
  };

  // -------- Tab switching --------
  els.tabs.forEach((tab) => {
    tab.addEventListener("click", () => {
      els.tabs.forEach((t) => {
        t.classList.toggle("active", t === tab);
        t.setAttribute("aria-selected", t === tab ? "true" : "false");
      });
      const which = tab.getAttribute("data-tab");
      els.panels.forEach((p) => {
        p.classList.toggle("active", p.getAttribute("data-panel") === which);
      });
      hideError();
    });
  });

  // -------- Handlers --------
  els.decodeBtn.addEventListener("click", onDecodeClick);
  els.fetchBtn.addEventListener("click", onFetchClick);
  els.metarInput.addEventListener("keydown", (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key === "Enter") onDecodeClick();
  });
  els.icaoInput.addEventListener("keydown", (e) => {
    if (e.key === "Enter") onFetchClick();
  });

  async function onDecodeClick() {
    const raw = els.metarInput.value.trim();
    if (!raw) {
      showError("Paste a METAR string first.");
      return;
    }
    hideError();
    setBusy(els.decodeBtn, true);
    try {
      const resp = await fetch("/api/decode", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ metar: raw }),
      });
      const data = await resp.json();
      if (!resp.ok) {
        showError(data.detail || `Request failed (${resp.status})`);
        return;
      }
      render(data.decoded);
    } catch (e) {
      showError(`Network error: ${e.message}`);
    } finally {
      setBusy(els.decodeBtn, false);
    }
  }

  async function onFetchClick() {
    const icao = (els.icaoInput.value || "").trim().toUpperCase();
    if (!/^[A-Z]{4}$/.test(icao)) {
      showError("Enter a four-letter ICAO code (e.g., KSFO, EGLL).");
      return;
    }
    hideError();
    setBusy(els.fetchBtn, true);
    try {
      const resp = await fetch(`/api/fetch/${icao}`);
      const data = await resp.json();
      if (!resp.ok) {
        showError(data.detail || `Request failed (${resp.status})`);
        return;
      }
      render(data.decoded);
    } catch (e) {
      showError(`Network error: ${e.message}`);
    } finally {
      setBusy(els.fetchBtn, false);
    }
  }

  function setBusy(btn, busy) {
    btn.disabled = busy;
    btn.textContent = busy ? "Working…" : btn.dataset.label || btn.textContent;
    if (!btn.dataset.label && !busy) {
      // first-pass cache
    }
  }
  // Cache labels for restore
  [els.decodeBtn, els.fetchBtn].forEach((b) => { b.dataset.label = b.textContent; });

  function showError(msg) {
    els.error.textContent = msg;
    els.error.hidden = false;
    els.results.hidden = true;
  }
  function hideError() {
    els.error.hidden = true;
    els.error.textContent = "";
  }

  // -------- Render --------
  function render(decoded) {
    els.results.hidden = false;

    els.station.textContent = decoded.station;
    els.observed.textContent = `Day ${decoded.observed_day} · ${decoded.observed_time_z} UTC`;
    els.modifier.textContent = decoded.modifier || "";
    els.raw.textContent = decoded.raw;

    renderCompass(els.windCompass, decoded.wind);
    els.windDesc.textContent = decoded.wind ? describeWind(decoded.wind) : "No wind reported";

    if (decoded.cavok) {
      els.visBig.textContent = "CAVOK";
      els.visDesc.textContent = "10 km or more, no significant cloud, no significant weather";
    } else if (decoded.visibility) {
      els.visBig.textContent = formatVisibilityBig(decoded.visibility);
      els.visDesc.textContent = describeVisibility(decoded.visibility);
    } else {
      els.visBig.textContent = "—";
      els.visDesc.textContent = "Not reported";
    }

    if (decoded.temp_dew) {
      els.temp.textContent = `${decoded.temp_dew.temperature_c}° / ${decoded.temp_dew.dewpoint_c}° C`;
    } else {
      els.temp.textContent = "—";
    }
    if (decoded.altimeter) {
      const a = decoded.altimeter;
      els.altim.textContent = `Altimeter ${a.units === "inHg" ? a.value.toFixed(2) : Math.round(a.value)} ${a.units}`;
    } else {
      els.altim.textContent = "";
    }

    renderWeatherChips(decoded.weather);
    renderClouds(els.clouds, decoded.clouds, decoded.vertical_visibility_ft, decoded.cavok);

    if (decoded.remarks_raw) {
      els.remarksBlock.hidden = false;
      els.remarks.textContent = decoded.remarks_raw;
    } else {
      els.remarksBlock.hidden = true;
    }

    if (decoded.unrecognized && decoded.unrecognized.length) {
      els.unrecognizedBlock.hidden = false;
      els.unrecognized.textContent = decoded.unrecognized.join(", ");
    } else {
      els.unrecognizedBlock.hidden = true;
    }

    els.results.scrollIntoView({ behavior: "smooth", block: "nearest" });
  }

  function describeWind(w) {
    if (w.is_calm) return "Calm";
    const parts = [];
    if (w.is_variable && w.direction_deg == null) {
      parts.push("Variable direction");
    } else {
      parts.push(`From ${String(w.direction_deg).padStart(3, "0")}°`);
    }
    parts.push(`at ${w.speed_kt} kt`);
    if (w.gust_kt != null) parts.push(`gusting ${w.gust_kt} kt`);
    if (w.variable_from_deg != null && w.variable_to_deg != null) {
      parts.push(`variable ${String(w.variable_from_deg).padStart(3, "0")}°–${String(w.variable_to_deg).padStart(3, "0")}°`);
    }
    return parts.join(", ");
  }

  function formatVisibilityBig(v) {
    if (v.units === "SM") return `${formatFloat(v.value)} SM`;
    if (v.units === "km") return `${formatFloat(v.value)}+ km`;
    return `${Math.round(v.value)} m`;
  }
  function describeVisibility(v) {
    const prefix = v.is_less_than ? "Less than " : "";
    if (v.units === "SM") return `${prefix}${formatFloat(v.value)} statute miles`;
    if (v.units === "km") return `10 km or more`;
    return `${prefix}${Math.round(v.value)} meters`;
  }
  function formatFloat(n) {
    return Number.isInteger(n) ? `${n}` : `${Math.round(n * 100) / 100}`;
  }

  const INTENSITY_LABEL = { "-": "light", "+": "heavy", "VC": "in the vicinity", "": "" };
  const DESCRIPTOR_LABEL = {
    MI: "shallow", PR: "partial", BC: "patches of", DR: "low drifting",
    BL: "blowing", SH: "showers of", TS: "thunderstorm with", FZ: "freezing",
  };
  const PHENOMENON_LABEL = {
    DZ: "drizzle", RA: "rain", SN: "snow", SG: "snow grains", IC: "ice crystals",
    PL: "ice pellets", GR: "hail", GS: "small hail", UP: "unknown precip",
    BR: "mist", FG: "fog", FU: "smoke", VA: "volcanic ash", DU: "widespread dust",
    SA: "sand", HZ: "haze", PY: "spray", PO: "dust whirls", SQ: "squalls",
    FC: "funnel cloud", SS: "sandstorm", DS: "duststorm",
  };

  function renderWeatherChips(weather) {
    els.weather.innerHTML = "";
    if (!weather || !weather.length) return;
    for (const w of weather) {
      const chip = document.createElement("span");
      chip.className = "chip";
      const rawSpan = document.createElement("span");
      rawSpan.className = "chip-raw";
      rawSpan.textContent = w.raw;
      chip.appendChild(rawSpan);
      chip.appendChild(document.createTextNode(humanizeWeather(w)));
      els.weather.appendChild(chip);
    }
  }
  function humanizeWeather(w) {
    const parts = [];
    if (w.intensity && INTENSITY_LABEL[w.intensity]) parts.push(INTENSITY_LABEL[w.intensity]);
    if (w.descriptor) parts.push(DESCRIPTOR_LABEL[w.descriptor] || w.descriptor.toLowerCase());
    if (w.phenomena && w.phenomena.length) {
      parts.push(w.phenomena.map((p) => PHENOMENON_LABEL[p] || p.toLowerCase()).join(" and "));
    }
    return parts.join(" ").trim() || w.raw;
  }
})();
