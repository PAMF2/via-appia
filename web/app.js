(async function () {
  const UI = {
    en: {
      search: "Search cities, corridors, or studies",
      all: "All",
      corridors: "Corridors",
      studies: "Studies",
      intro: "Open, reproducible traffic simulations and empirical road studies. Click any city on the map or list to inspect trade-offs and run the interactive viewer.",
      tagline: "Can we eliminate traffic jams without building a single new road?",
      map: "Map",
      satellite: "Satellite",
      backList: "All cities & studies",
      backMap: "Back to map",
      openSim: "Open interactive simulation",
      openStudy: "Open interactive study",
      openFull: "Open full screen ↗",
      sourceGh: "Source on GitHub ↗",
      whoGained: "Who gained & who waited",
      observed: "Observed inputs",
      assumed: "Estimated / limits",
      merged: "Merged",
      openPr: "Open PR #13",
      createdBy: "Created by",
      contribute: "Contribute",
      discuss: "Discussion #2",
      empty: "No matching corridors or studies.",
      bhHeading: "Interactive Roundabout Trade-Off Explorer (360 SUMO Runs)",
      bhLead: "Switch traffic direction and hourly volume to see how the exact same +10s signal change flips from saving −96.8 vehicle-hours to adding +39.8 vehicle-hours.",
      towardAve: "Toward Av. Barão Homem de Melo",
      fromAve: "Arriving from Avenue",
      volLabel: "Roundabout demand:",
      refDelay: "Roundabout delay",
      blocked: "Blocked back to ring",
      plus10: "+10s side green Δ",
      flatArr: "Flat arrivals (no 20m spike)",
      rdHeading: "BR-116: Deadliest Stretches vs. Highest Death Rates (2017–2025)",
      rdLead: "631,306 federal highway crash records joined with DNIT traffic estimates across 5,160 stretches. Only 7 of the 38 worst stretches on BR-116 appear on both lists.",
      rdTab1: "Share of next year's total deaths",
      rdTab2: "Next year's death rate (network = 1.0×)",
      fullReplay: "Full simulation ↗",
      legJam: "Jam",
      legSlow: "Slow",
      legMod: "Moderate",
      legFree: "Free-flow",
      popBefore: "Before (Today)",
      popSelected: "Selected",
      popClickHint: "Click any street segment to inspect Before vs After speed",
    },
    pt: {
      search: "Buscar cidades, corredores ou estudos",
      all: "Todos",
      corridors: "Corredores",
      studies: "Estudos",
      intro: "Simulações abertas e reprodutíveis de trânsito e estudos rodoviários. Clique em qualquer cidade no mapa ou na lista para ver os trade-offs e abrir o simulador.",
      tagline: "Dá para acabar com congestionamentos sem construir nenhuma estrada nova?",
      map: "Mapa",
      satellite: "Satélite",
      backList: "Todas as cidades e estudos",
      backMap: "Voltar ao mapa",
      openSim: "Abrir simulação interativa",
      openStudy: "Abrir estudo interativo",
      openFull: "Abrir tela cheia ↗",
      sourceGh: "Código no GitHub ↗",
      whoGained: "Quem ganhou e quem esperou",
      observed: "Dados observados",
      assumed: "Estimativas e limites",
      merged: "Publicado",
      openPr: "PR #13 aberto",
      createdBy: "Criado por",
      contribute: "Contribuir",
      discuss: "Discussão #2",
      empty: "Nenhum corredor ou estudo encontrado.",
      bhHeading: "Explorador Interativo da Rotatória (360 Rodadas SUMO)",
      bhLead: "Alterne a direção dominante e o volume por hora para ver como o mesmo ajuste de +10s no semáforo passa de economizar −96,8 h-veículo para piorar +39,8 h-veículo.",
      towardAve: "Indo para a Av. Barão Homem de Melo",
      fromAve: "Chegando da Avenida",
      volLabel: "Demanda na rotatória:",
      refDelay: "Atraso na rotatória",
      blocked: "Fila travando a rotatória",
      plus10: "Δ com +10s verde lateral",
      flatArr: "Sem pico de 20 min",
      rdHeading: "BR-116: Trechos com Mais Mortes vs. Maior Taxa de Mortes (2017–2025)",
      rdLead: "631.306 registros de sinistros da PRF cruzados com estimativas DNIT em 5.160 trechos. Apenas 7 dos 38 piores trechos da BR-116 aparecem nas duas listas.",
      rdTab1: "Participação nas mortes do ano seguinte",
      rdTab2: "Taxa de mortes no ano seguinte (rede = 1,0×)",
      fullReplay: "Simulação completa ↗",
      legJam: "Travado",
      legSlow: "Lento",
      legMod: "Moderado",
      legFree: "Livre",
      popBefore: "Antes (Hoje)",
      popSelected: "Selecionado",
      popClickHint: "Clique em qualquer trecho da rua para comparar Antes vs Depois",
    },
  };

  const params = new URLSearchParams(location.search);
  let lang = params.get("lang") === "pt" ? "pt" : "en";
  let filterKind = "all";
  let query = "";
  let selectedId = params.get("study") || null;
  let workspaceOpen = false;
  let bhCache = null;
  let bhPattern = "toward_avenue";
  let bhLevel = 1000;
  let rdMetric = "deaths";

  const [manifest, streetsData] = await Promise.all([
    fetch("studies.json").then((r) => r.json()),
    fetch("data/streets.json").then((r) => r.json()),
  ]);
  const studies = manifest.studies;
  const byId = Object.fromEntries(studies.map((s) => [s.id, s]));
  const activeScenarios = {};

  const $ = (sel) => document.querySelector(sel);
  const t = (key) => UI[lang][key];
  const loc = (obj) => (typeof obj === "string" ? obj : obj[lang] || obj.en);

  // Initialize Leaflet map (Esri World Street Map + Esri World Imagery Satellite, zero API-key watermark)
  const OVERVIEW_BOUNDS = [
    [-24.2, -47.2],
    [-14.8, -40.8],
  ];
  const map = L.map("map", { zoomControl: false, attributionControl: true });
  L.control.zoom({ position: "bottomright" }).addTo(map);

  const layerStreet = L.tileLayer(
    "https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}",
    { maxZoom: 19, attribution: "Tiles &copy; Esri" },
  );
  const layerSat = L.tileLayer(
    "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
    { maxZoom: 18, attribution: "Tiles &copy; Esri" },
  );
  layerStreet.addTo(map);

  function fitOverview(animate = false) {
    const pad = window.innerWidth <= 820 ? [28, 28] : [64, 72];
    map.fitBounds(OVERVIEW_BOUNDS, { padding: pad, maxZoom: 6, animate });
  }
  fitOverview(false);

  const PIN_LABELS = {
    "santo-andre-av-dos-estados": { en: "Av. dos Estados (SA → SP)", pt: "Av. dos Estados (SA → SP)" },
    "santo-andre-pereira-barreto": { en: "Av. Pereira Barreto (SA)", pt: "Av. Pereira Barreto (SA)" },
    "belo-horizonte-roundabout": { en: "BH Roundabout", pt: "Rotatória BH" },
    "brazil-road-deaths-br116": { en: "BR-116 Road Deaths", pt: "Mortes na BR-116" },
  };

  const markers = new Map();
  const streetLayer = L.layerGroup().addTo(map);
  const landmarkLayer = L.layerGroup().addTo(map);

  function speedColor(kmh, studyId) {
    if (studyId === "santo-andre-pereira-barreto") {
      // Dense 9-signal urban arterial scale (true SUMO avg: 14.6 unsynced -> 18.0 wave -> 27.7 combined)
      if (kmh < 15.5) return "#ef4444";
      if (kmh < 17.5) return "#f97316";
      if (kmh < 24.0) return "#eab308";
      return "#10b981";
    }
    if (kmh < 16) return "#ef4444";     // Crimson jam
    if (kmh < 27) return "#f97316";     // Orange slow
    if (kmh < 39) return "#eab308";     // Yellow moderate
    return "#10b981";                   // Emerald free-flow
  }

  function clearStreetOverlay() {
    streetLayer.clearLayers();
    landmarkLayer.clearLayers();
    $("#mapCompareBar").hidden = true;
    $("#mapCompareBar").innerHTML = "";
  }

  function renderStreetOverlay(studyId, fit = false) {
    streetLayer.clearLayers();
    landmarkLayer.clearLayers();
    const sd = streetsData[studyId];
    const bar = $("#mapCompareBar");
    if (!sd || workspaceOpen) {
      bar.hidden = true;
      bar.innerHTML = "";
      return;
    }

    const scKey = activeScenarios[studyId] || sd.defaultScenario;
    activeScenarios[studyId] = scKey;
    const sc = sd.scenarios[scKey];
    const baseSc = sd.scenarios[sd.defaultScenario];
    const isBh = studyId === "belo-horizonte-roundabout";

    // Draw dark outer casing first, then vivid interactive colored street segments on top
    for (const seg of sd.segments) {
      const sp = sc.speeds[seg.id] ?? 40;
      const baseSp = baseSc.speeds[seg.id] ?? 40;
      const col = speedColor(sp, studyId);
      const isCross = seg.role === "cross";
      const weight = isCross ? 5 : (isBh ? 7 : 8);

      L.polyline(seg.coords, {
        color: "#0f172a",
        weight: weight + 4,
        opacity: 0.72,
        lineCap: "round",
        lineJoin: "round",
        interactive: false,
      }).addTo(streetLayer);

      const line = L.polyline(seg.coords, {
        color: col,
        weight,
        opacity: 0.96,
        lineCap: "round",
        lineJoin: "round",
      }).addTo(streetLayer);

      const delta = sp - baseSp;
      const deltaStr = `${delta >= 0 ? "+" : ""}${delta.toFixed(1)} km/h`;
      const metricLabel = isBh
        ? (seg.role === "avenue" ? (lang === "pt" ? "Avenida principal" : "Main avenue") : (lang === "pt" ? "Rotatória / lateral" : "Roundabout / side street"))
        : `${seg.lanes}L · ${(seg.lenKm * 1000 >= 1000 ? `${seg.lenKm.toFixed(2)} km` : `${Math.round(seg.lenKm * 1000)} m`)}`;

      line.bindTooltip(`<strong>${esc(seg.name)}</strong> · ${isBh ? esc(loc(sc.label)) : `${sp.toFixed(1)} km/h`}`, {
        sticky: true,
        direction: "top",
      });

      const popHtml = isBh
        ? `<div class="seg-pop-title">${esc(seg.name)}</div>
           <div style="color:#626e80;font-size:11.5px">${esc(metricLabel)}</div>
           <div style="margin-top:6px;font-size:12px">${esc(loc(sc.note))}</div>`
        : `<div class="seg-pop-title">${esc(seg.name)}</div>
           <div style="color:#626e80;font-size:11.5px">${esc(metricLabel)}</div>
           <div class="seg-pop-grid">
             <div class="seg-pop-box"><small>${esc(t("popBefore"))}</small><strong>${baseSp.toFixed(1)} km/h</strong></div>
             <div class="seg-pop-box"><small>${esc(t("popSelected"))}</small><strong style="color:${col}">${sp.toFixed(1)} km/h</strong></div>
           </div>
           ${scKey !== sd.defaultScenario ? `<div style="margin-top:5px;font-size:11.5px;font-weight:700;color:${delta >= 0 ? "#0f8a4b" : "#c81e1e"}">Δ ${deltaStr}</div>` : ""}`;

      line.bindPopup(popHtml, { maxWidth: 260 });
      line.on("mouseover", () => line.setStyle({ weight: weight + 3, opacity: 1 }));
      line.on("mouseout", () => line.setStyle({ weight, opacity: 0.96 }));
    }

    // Draw clean landmark / station / signal markers
    for (const lm of sd.landmarks || []) {
      L.circleMarker([lm.lat, lm.lng], {
        radius: lm.kind === "signal" ? 4.5 : 5.5,
        color: "#ffffff",
        weight: 2,
        fillColor: lm.kind === "signal" ? "#f59e0b" : (lm.kind === "roundabout" ? "#ea580c" : "#285cf5"),
        fillOpacity: 1,
      })
        .bindTooltip(esc(lm.name), { direction: "top" })
        .addTo(landmarkLayer);

      // Show pill labels for key stations/roundabout (avoid cluttering all 9 Pereira Barreto signals)
      if (lm.kind !== "signal" || sd.landmarks.length <= 4) {
        const lmIcon = L.divIcon({
          className: "",
          iconSize: [0, 0],
          html: `<div class="va-lm lm-${lm.kind}"><span class="va-lm-dot"></span><span>${esc(lm.name)}</span></div>`,
        });
        L.marker([lm.lat, lm.lng], { icon: lmIcon, interactive: false }).addTo(landmarkLayer);
      }
    }

    // Render floating Before / After interactive dock
    const study = byId[studyId];
    bar.hidden = false;
    bar.innerHTML = `
      <div class="cd-top">
        <div class="cd-tabs" role="tablist">
          ${Object.entries(sd.scenarios)
            .map(
              ([k, v]) => `
            <button class="cd-btn tone-${v.tone} ${k === scKey ? "active" : ""}" data-sc="${k}">${esc(loc(v.label))}</button>`,
            )
            .join("")}
        </div>
        <button class="cd-replay" id="dockReplayBtn">${esc(t("fullReplay"))}</button>
      </div>
      <div class="cd-mid">
        ${sc.kpis[lang]
          .map(
            (kp) => `
          <div class="cd-kpi">
            <div class="cd-kpi-l">${esc(kp.l)}</div>
            <div class="cd-kpi-v">${esc(kp.v)}</div>
          </div>`,
          )
          .join("")}
      </div>
      <div class="cd-foot">
        <p class="cd-note">${esc(loc(sc.note))}</p>
        <div class="cd-legend">
          <span class="cd-sw"><i style="background:#ef4444"></i>${esc(t("legJam"))}</span>
          <span class="cd-sw"><i style="background:#f97316"></i>${esc(t("legSlow"))}</span>
          <span class="cd-sw"><i style="background:#eab308"></i>${esc(t("legMod"))}</span>
          <span class="cd-sw"><i style="background:#10b981"></i>${esc(t("legFree"))}</span>
        </div>
      </div>
    `;

    bar.querySelectorAll(".cd-btn").forEach((btn) => {
      btn.onclick = () => {
        activeScenarios[studyId] = btn.dataset.sc;
        renderStreetOverlay(studyId, false);
      };
    });
    $("#dockReplayBtn").onclick = () => openWorkspace(study);

    if (fit && sd.bounds) {
      const isMob = window.innerWidth <= 820;
      map.fitBounds(sd.bounds, {
        paddingTopLeft: isMob ? [18, 52] : [48, 72],
        paddingBottomRight: isMob ? [18, 155] : [64, 195],
        maxZoom: isBh ? 17 : 15,
        animate: true,
        duration: 0.65,
      });
    }
  }

  function renderMarkers() {
    markers.forEach((m) => map.removeLayer(m));
    markers.clear();
    // When zoomed into an active street-level corridor, keep the map uncluttered (hide overview pins)
    if (selectedId && streetsData[selectedId]) return;
    const visible = filteredStudies();
    const lowZoom = map.getZoom() <= 9;
    for (const s of visible) {
      const active = s.id === selectedId;
      let offsetCls = "";
      if (lowZoom && s.id === "santo-andre-av-dos-estados") offsetCls = "pin-up";
      else if (lowZoom && s.id === "santo-andre-pereira-barreto") offsetCls = "pin-down";
      const pinText = PIN_LABELS[s.id] ? PIN_LABELS[s.id][lang] : loc(s.title);
      const icon = L.divIcon({
        className: "",
        iconSize: [0, 0],
        html: `<div class="va-pin ${offsetCls} ${active ? "active" : ""}" style="--pin-col:${s.badgeColor}"><span class="va-pin-dot"></span><span>${esc(pinText)}</span></div>`,
      });
      const m = L.marker([s.lat, s.lng], {
        icon,
        riseOnHover: true,
        zIndexOffset: active ? 500 : (s.id === "santo-andre-av-dos-estados" ? 100 : 0),
      }).addTo(map);
      m.on("click", () => selectStudy(s.id, true));
      markers.set(s.id, m);
    }
  }
  map.on("zoomend", renderMarkers);

  function esc(str) {
    return String(str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function filteredStudies() {
    const q = query.trim().toLowerCase();
    return studies.filter((s) => {
      if (filterKind !== "all" && s.kind !== filterKind) return false;
      if (!q) return true;
      const hay = [
        loc(s.city),
        loc(s.title),
        loc(s.headline),
        s.author,
      ]
        .join(" ")
        .toLowerCase();
      return hay.includes(q);
    });
  }

  function updateChrome() {
    $("#langEn").classList.toggle("active", lang === "en");
    $("#langPt").classList.toggle("active", lang === "pt");
    $("#searchInput").placeholder = t("search");
    $("#mapTagline").textContent = t("tagline");
    $("#layerMap").textContent = t("map");
    $("#layerSat").textContent = t("satellite");
    $("#backLabel").textContent = t("backMap");
    $("#wsNewTab").textContent = t("openFull");
    $("#wsGithub").textContent = t("sourceGh");
    $("#createdBy").textContent = t("createdBy");
    $("#linkContrib").textContent = t("contribute");
    $("#linkDiscuss").textContent = t("discuss");

    const nCorr = studies.filter((s) => s.kind === "corridor").length;
    const nStud = studies.filter((s) => s.kind === "study").length;
    $("#tabAll").textContent = `${t("all")} (${studies.length})`;
    $("#tabCorridors").textContent = `${t("corridors")} (${nCorr})`;
    $("#tabStudies").textContent = `${t("studies")} (${nStud})`;
    document.querySelectorAll(".tab").forEach((b) => {
      const active = b.dataset.filter === filterKind;
      b.classList.toggle("active", active);
      b.setAttribute("aria-selected", active ? "true" : "false");
    });
  }

  function renderSidebar() {
    const body = $("#panelBody");
    if (selectedId && byId[selectedId]) {
      const s = byId[selectedId];
      const isObs = s.kind === "study";
      const openLabel = s.kind === "corridor" ? t("openSim") : t("openStudy");
      body.innerHTML = `
        <button class="detail-back" id="backListBtn">← ${esc(t("backList"))}</button>
        <div class="card-top">
          <span class="card-city">${esc(loc(s.city))}</span>
          <span class="pill-status ${s.status === "merged" ? "pill-merged" : "pill-pr"}">${esc(s.status === "merged" ? t("merged") : t("openPr"))}</span>
        </div>
        <h2 class="detail-title">${esc(loc(s.title))}</h2>
        <p class="detail-meta">${esc(s.author)}</p>
        <div class="cal-chip ${isObs ? "observed" : ""}">${esc(loc(s.calibration))}</div>
        <p class="detail-headline">${esc(loc(s.headline))}</p>
        <button class="btn-primary" id="openWsBtn">${esc(openLabel)}</button>
        <div class="stat-grid">
          ${s.stats
            .map(
              (st) => `
            <div class="stat-box">
              <div class="stat-lbl">${esc(loc(st.label))}</div>
              <div class="stat-val">${esc(st.value)}</div>
            </div>`,
            )
            .join("")}
        </div>
        <div class="detail-sec">
          <h3>${esc(t("whoGained"))}</h3>
          <ul>${loc(s.whoGainedWhoWaited).map((li) => `<li>${esc(li)}</li>`).join("")}</ul>
        </div>
        <div class="detail-sec">
          <h3>${esc(t("observed"))}</h3>
          <p>${esc(loc(s.observed))}</p>
        </div>
        <div class="detail-sec">
          <h3>${esc(t("assumed"))}</h3>
          <p>${esc(loc(s.assumed))}</p>
        </div>
        <div class="detail-links">
          <a href="${manifest.repo}/tree/main/${s.repoPath}" target="_blank" rel="noopener">README &amp; code ↗</a>
          <a href="${s.prUrl}" target="_blank" rel="noopener">${s.status === "merged" ? "Merged PR ↗" : "PR #13 ↗"}</a>
        </div>
      `;
      $("#backListBtn").onclick = () => {
        selectedId = null;
        closeWorkspace();
        clearStreetOverlay();
        syncUrl();
        renderSidebar();
        renderMarkers();
        fitOverview(true);
      };
      $("#openWsBtn").onclick = () => openWorkspace(s);
      return;
    }

    const list = filteredStudies();
    body.innerHTML =
      `<p class="intro-strip">${esc(t("intro"))}</p>` +
      (list.length
        ? list
            .map(
              (s) => `
          <button class="study-card ${s.id === selectedId ? "active" : ""}" data-id="${s.id}">
            <div class="card-top">
              <span class="card-city">${esc(loc(s.city))}</span>
              <span class="pill-status ${s.status === "merged" ? "pill-merged" : "pill-pr"}">${esc(s.status === "merged" ? t("merged") : t("openPr"))}</span>
            </div>
            <div class="card-title">${esc(loc(s.title))}</div>
            <div class="card-metric"><span class="dot-badge" style="background:${s.badgeColor}"></span>${esc(loc(s.shortMetric))}</div>
            <p class="card-summary">${esc(loc(s.headline))}</p>
          </button>`,
            )
            .join("")
        : `<p class="intro-strip">${esc(t("empty"))}</p>`);

    body.querySelectorAll(".study-card").forEach((btn) => {
      btn.onclick = () => selectStudy(btn.dataset.id, true);
    });
  }

  function selectStudy(id, fly) {
    selectedId = id;
    const s = byId[id];
    if (!s) return;
    syncUrl();
    renderSidebar();
    renderMarkers();
    if (workspaceOpen) {
      openWorkspace(s);
    } else if (streetsData[id]) {
      renderStreetOverlay(id, fly);
    } else {
      clearStreetOverlay();
      if (fly) map.flyTo([s.lat, s.lng], Math.min(s.zoom, 12), { duration: 0.65 });
    }
  }

  async function openWorkspace(s) {
    workspaceOpen = true;
    $("#stage").classList.add("ws-open");
    $("#workspace").hidden = false;
    $("#mapCompareBar").hidden = true;
    $("#wsTitle").textContent = loc(s.title);
    $("#wsSub").textContent = `${loc(s.city)} · ${s.author}`;
    $("#wsGithub").href = s.status === "merged" ? `${manifest.repo}/tree/main/${s.repoPath}` : s.prUrl;

    const container = $("#wsContent");
    if (s.viewerType === "iframe") {
      const iframeSrc = s.viewerUrl + (s.id === "santo-andre-pereira-barreto" ? `?lang=${lang}` : "");
      $("#wsNewTab").hidden = false;
      $("#wsNewTab").href = iframeSrc;
      container.innerHTML = `<iframe class="ws-iframe" src="${iframeSrc}" title="${esc(loc(s.title))}"></iframe>`;
    } else if (s.viewerType === "bh_explorer") {
      $("#wsNewTab").hidden = true;
      if (!bhCache) bhCache = await fetch(s.dataUrl).then((r) => r.json());
      renderBhExplorer(container);
    } else if (s.viewerType === "road_deaths") {
      $("#wsNewTab").hidden = true;
      renderRoadDeaths(container, s);
    }
  }

  function closeWorkspace() {
    workspaceOpen = false;
    $("#stage").classList.remove("ws-open");
    $("#workspace").hidden = true;
    $("#wsContent").innerHTML = "";
    setTimeout(() => {
      map.invalidateSize();
      if (selectedId && streetsData[selectedId]) renderStreetOverlay(selectedId, false);
    }, 60);
  }

  function renderBhExplorer(container) {
    const rows = bhCache.filter((r) => r.pattern === bhPattern);
    const levels = [...new Set(rows.map((r) => r.level))].sort((a, b) => a - b);
    if (!levels.includes(bhLevel)) bhLevel = levels[0];
    const at = (sc) => rows.find((r) => r.level === bhLevel && r.scenario === sc);
    const ref = at("reference");
    const p10 = at("side_green_plus_10s");
    const flat = at("flat_arrivals");

    const fmtDelta = (d, ci) => `${d >= 0 ? "+" : ""}${d.toFixed(1)} ± ${ci.toFixed(1)} h`;
    const clsDelta = (d) => (d < -1 ? "good" : d > 1 ? "bad" : "");

    container.innerHTML = `
      <div class="native-study">
        <div class="native-wrap">
          <div class="native-card">
            <h2>${esc(t("bhHeading"))}</h2>
            <p class="lead">${esc(t("bhLead"))}</p>
            <div class="bh-controls">
              <div class="seg-toggle">
                <button id="bhToward" class="${bhPattern === "toward_avenue" ? "active" : ""}">${esc(t("towardAve"))}</button>
                <button id="bhFrom" class="${bhPattern === "from_avenue" ? "active" : ""}">${esc(t("fromAve"))}</button>
              </div>
              <div class="bh-slider-wrap">
                <span>${esc(t("volLabel"))}</span>
                <input id="bhRange" type="range" min="${levels[0]}" max="${levels[levels.length - 1]}" step="200" value="${bhLevel}" />
                <strong>${bhLevel} cars/h</strong>
              </div>
            </div>
            <div class="bh-kpis">
              <div class="bh-kpi">
                <div class="k-lbl">${esc(t("refDelay"))}</div>
                <div class="k-val">${ref.roundabout_delay_s.mean.toFixed(0)} s</div>
                <div class="k-sub">± ${ref.roundabout_delay_s.ci95.toFixed(0)} s (10 seeds)</div>
              </div>
              <div class="bh-kpi">
                <div class="k-lbl">${esc(t("blocked"))}</div>
                <div class="k-val">${ref.spillback_pct_of_hour.mean.toFixed(0)}%</div>
                <div class="k-sub">East arm queue reach</div>
              </div>
              <div class="bh-kpi">
                <div class="k-lbl">${esc(t("plus10"))}</div>
                <div class="k-val ${clsDelta(p10.total_vehicle_hours_lost.vs_reference)}">${fmtDelta(p10.total_vehicle_hours_lost.vs_reference, p10.total_vehicle_hours_lost.vs_reference_ci95)}</div>
                <div class="k-sub">Ave delay Δ: ${p10.avenue_delay_s.vs_reference >= 0 ? "+" : ""}${p10.avenue_delay_s.vs_reference.toFixed(1)} s/car</div>
              </div>
              <div class="bh-kpi">
                <div class="k-lbl">${esc(t("flatArr"))}</div>
                <div class="k-val ${clsDelta(flat.total_vehicle_hours_lost.vs_reference)}">${fmtDelta(flat.total_vehicle_hours_lost.vs_reference, flat.total_vehicle_hours_lost.vs_reference_ci95)}</div>
                <div class="k-sub">Blocked: ${flat.spillback_pct_of_hour.mean.toFixed(0)}%</div>
              </div>
            </div>
            <table class="data-table">
              <thead>
                <tr>
                  <th class="num">Cars / h</th>
                  <th class="num">Ref Delay</th>
                  <th class="num">Blocked</th>
                  <th class="num">+10s Side Green Δ</th>
                  <th class="num">Flat Arrivals Δ</th>
                </tr>
              </thead>
              <tbody>
                ${levels
                  .map((lv) => {
                    const r0 = rows.find((x) => x.level === lv && x.scenario === "reference");
                    const r1 = rows.find((x) => x.level === lv && x.scenario === "side_green_plus_10s");
                    const r2 = rows.find((x) => x.level === lv && x.scenario === "flat_arrivals");
                    return `<tr class="${lv === bhLevel ? "hi" : ""}">
                      <td class="num">${lv}</td>
                      <td class="num">${r0.roundabout_delay_s.mean.toFixed(0)} ± ${r0.roundabout_delay_s.ci95.toFixed(0)} s</td>
                      <td class="num">${r0.spillback_pct_of_hour.mean.toFixed(0)}%</td>
                      <td class="num ${clsDelta(r1.total_vehicle_hours_lost.vs_reference)}">${fmtDelta(r1.total_vehicle_hours_lost.vs_reference, r1.total_vehicle_hours_lost.vs_reference_ci95)}</td>
                      <td class="num ${clsDelta(r2.total_vehicle_hours_lost.vs_reference)}">${fmtDelta(r2.total_vehicle_hours_lost.vs_reference, r2.total_vehicle_hours_lost.vs_reference_ci95)}</td>
                    </tr>`;
                  })
                  .join("")}
              </tbody>
            </table>
          </div>
        </div>
      </div>`;

    $("#bhToward").onclick = () => { bhPattern = "toward_avenue"; renderBhExplorer(container); };
    $("#bhFrom").onclick = () => { bhPattern = "from_avenue"; renderBhExplorer(container); };
    $("#bhRange").oninput = (e) => { bhLevel = Number(e.target.value); renderBhExplorer(container); };
  }

  function renderRoadDeaths(container, s) {
    const deathRows = [
      ["Deaths, last year", "26.2%"],
      ["Traffic alone", "26.6%"],
      ["Deaths, last 3 years", "30.1%"],
      ["Crashes, last year", "30.5%"],
      ["Crashes, last 3 years", "30.6%"],
      ["Deaths & traffic, all earlier years", "31.3%"],
      ["Regression (traffic, crashes, deaths, injuries, lanes)", "31.7%"],
      ["Actual deaths that year (upper bound)", "51.4%"],
    ];
    const rateRows = [
      ["Crashes per vehicle-km, last 3 years", "1.88×"],
      ["Deaths per vehicle-km, last year", "2.25×"],
      ["Deaths & traffic, all earlier years", "2.44×"],
      ["Deaths per vehicle-km, last 3 years", "2.64×"],
      ["Regression, divided by traffic", "2.75×"],
    ];
    const activeRows = rdMetric === "deaths" ? deathRows : rateRows;

    container.innerHTML = `
      <div class="native-study">
        <div class="native-wrap">
          <div class="native-card">
            <h2>${esc(t("rdHeading"))}</h2>
            <p class="lead">${esc(t("rdLead"))}</p>
            <div class="svg-frame">
              <img src="${s.svgUrl}" alt="Two maps of BR-116 comparing total deaths vs deaths per vehicle-kilometer" />
            </div>
            <div class="bh-controls">
              <div class="seg-toggle">
                <button id="rdDeaths" class="${rdMetric === "deaths" ? "active" : ""}">${esc(t("rdTab1"))}</button>
                <button id="rdRates" class="${rdMetric === "rates" ? "active" : ""}">${esc(t("rdTab2"))}</button>
              </div>
            </div>
            <table class="data-table">
              <thead>
                <tr>
                  <th>Ranking method (top 516 of 5,160 stretches, 2019–2025)</th>
                  <th class="num">${rdMetric === "deaths" ? "Next-year deaths" : "Death rate vs network"}</th>
                </tr>
              </thead>
              <tbody>
                ${activeRows
                  .map(
                    ([lbl, val], idx) => `
                  <tr class="${idx === activeRows.length - 1 || (rdMetric === "deaths" && idx === 6) ? "hi" : ""}">
                    <td>${esc(lbl)}</td>
                    <td class="num">${esc(val)}</td>
                  </tr>`,
                  )
                  .join("")}
              </tbody>
            </table>
          </div>
        </div>
      </div>`;

    $("#rdDeaths").onclick = () => { rdMetric = "deaths"; renderRoadDeaths(container, s); };
    $("#rdRates").onclick = () => { rdMetric = "rates"; renderRoadDeaths(container, s); };
  }

  function syncUrl() {
    const u = new URL(location.href);
    u.searchParams.set("lang", lang);
    if (selectedId) u.searchParams.set("study", selectedId);
    else u.searchParams.delete("study");
    history.replaceState(null, "", u);
  }

  // Event bindings
  $("#homeBtn").onclick = () => {
    selectedId = null;
    closeWorkspace();
    clearStreetOverlay();
    syncUrl();
    renderSidebar();
    renderMarkers();
    fitOverview(true);
  };
  $("#langEn").onclick = () => { lang = "en"; syncUrl(); updateChrome(); renderSidebar(); renderMarkers(); if (workspaceOpen && selectedId) openWorkspace(byId[selectedId]); else if (selectedId && streetsData[selectedId]) renderStreetOverlay(selectedId, false); };
  $("#langPt").onclick = () => { lang = "pt"; syncUrl(); updateChrome(); renderSidebar(); renderMarkers(); if (workspaceOpen && selectedId) openWorkspace(byId[selectedId]); else if (selectedId && streetsData[selectedId]) renderStreetOverlay(selectedId, false); };
  $("#searchInput").oninput = (e) => { query = e.target.value; renderSidebar(); renderMarkers(); };
  document.querySelectorAll(".tab").forEach((b) => {
    b.onclick = () => { filterKind = b.dataset.filter; updateChrome(); renderSidebar(); renderMarkers(); };
  });
  $("#layerMap").onclick = () => {
    if (!map.hasLayer(layerStreet)) { map.removeLayer(layerSat); layerStreet.addTo(map); }
    $("#layerMap").classList.add("active");
    $("#layerSat").classList.remove("active");
  };
  $("#layerSat").onclick = () => {
    if (!map.hasLayer(layerSat)) { map.removeLayer(layerStreet); layerSat.addTo(map); }
    $("#layerSat").classList.add("active");
    $("#layerMap").classList.remove("active");
  };
  $("#backToMap").onclick = closeWorkspace;
  window.addEventListener("resize", () => {
    map.invalidateSize();
    if (!selectedId && !workspaceOpen) fitOverview(false);
  });

  updateChrome();
  renderSidebar();
  renderMarkers();
  if (selectedId && byId[selectedId]) {
    const s = byId[selectedId];
    if (streetsData[selectedId]) renderStreetOverlay(selectedId, true);
    else map.setView([s.lat, s.lng], Math.min(s.zoom, 12));
  }
})();
