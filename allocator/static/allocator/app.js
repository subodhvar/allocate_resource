const COLOR = {
  resource: "#1f77b4",
  request: "#d62728",
  assignment: "#2ca02c",
};

const MAP_CENTER = [40.7306, -73.9352];
const state = {
  maps: {
    greedy: null,
    batch: null,
  },
};

async function fetchScenario() {
  const response = await fetch("/api/allocate/");
  if (!response.ok) {
    throw new Error("Could not fetch allocation data");
  }
  return response.json();
}

async function rerunScenario(payload) {
  const response = await fetch("/api/allocate/", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    const errorPayload = await response.json().catch(() => ({}));
    throw new Error(errorPayload.error || "Could not run allocation");
  }
  return response.json();
}

function makeMap(containerId, center) {
  return L.map(containerId).setView(center, 11);
}

function addTiles(map) {
  L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 19,
    attribution: "&copy; OpenStreetMap contributors",
  }).addTo(map);
}

function drawBaseMarkers(map, resources, requests) {
  resources.forEach((resource) => {
    L.circleMarker([resource.lat, resource.lon], {
      radius: 7,
      color: COLOR.resource,
      fillOpacity: 0.8,
    })
      .addTo(map)
      .bindPopup(`<b>${resource.name}</b><br/>Skills: ${resource.skills.join(", ")}`);
  });

  requests.forEach((request) => {
    L.circleMarker([request.lat, request.lon], {
      radius: 7,
      color: COLOR.request,
      fillOpacity: 0.8,
    })
      .addTo(map)
      .bindPopup(`<b>${request.title}</b><br/>Req skills: ${request.required_skills.join(", ")}`);
  });
}

function drawAssignmentLines(map, resourcesById, requestsById, result) {
  result.assignments.forEach((assignment) => {
    const resource = resourcesById[assignment.resource_id];
    const request = requestsById[assignment.request_id];
    if (!resource || !request) {
      return;
    }

    L.polyline(
      [
        [resource.lat, resource.lon],
        [request.lat, request.lon],
      ],
      {
        color: COLOR.assignment,
        weight: 2.5,
        opacity: 0.7,
      },
    )
      .addTo(map)
      .bindTooltip(
        `${resource.name} -> ${request.id} (${assignment.distance_km.toFixed(2)} km)`,
      );
  });
}

function resetMap(mapKey, containerId) {
  if (state.maps[mapKey]) {
    state.maps[mapKey].remove();
  }
  state.maps[mapKey] = makeMap(containerId, MAP_CENTER);
  addTiles(state.maps[mapKey]);
  return state.maps[mapKey];
}

function formatMetrics(results) {
  const greedy = results.greedy.metrics;
  const batch = results.batch_optimal.metrics;

  return [
    {
      label: "Coverage",
      value: `${greedy.coverage_pct}% (Greedy) / ${batch.coverage_pct}% (Batch)`,
    },
    {
      label: "Total Distance",
      value: `${greedy.total_distance_km} km / ${batch.total_distance_km} km`,
    },
    {
      label: "Total Score",
      value: `${greedy.total_score} / ${batch.total_score}`,
    },
    {
      label: "Unassigned",
      value: `${greedy.unassigned_count} / ${batch.unassigned_count}`,
    },
  ];
}

function renderMetrics(results) {
  const wrapper = document.getElementById("metrics");
  const blocks = formatMetrics(results)
    .map(
      (metric) =>
        `<div class="metric-box"><div class="label">${metric.label}</div><div class="value">${metric.value}</div></div>`,
    )
    .join("");

  wrapper.innerHTML = `<div class="metrics-grid">${blocks}</div>`;
}

function renderTable(containerId, result, resourcesById, requestsById) {
  const rows = result.assignments
    .map((assignment) => {
      const resource = resourcesById[assignment.resource_id];
      const request = requestsById[assignment.request_id];
      return `
        <tr>
          <td>${request.id}</td>
          <td>${resource.name}</td>
          <td>${assignment.distance_km.toFixed(2)} km</td>
          <td>${assignment.score.toFixed(2)}</td>
          <td>${assignment.explanation}</td>
        </tr>
      `;
    })
    .join("");

  const unassignedRows = result.unassigned
    .map((entry) => `<tr><td colspan="5"><span class="badge">Unassigned</span>${entry.request_id}: ${entry.reason}</td></tr>`)
    .join("");

  document.getElementById(containerId).innerHTML = `
    <table>
      <thead>
        <tr>
          <th>Request</th>
          <th>Resource</th>
          <th>Distance</th>
          <th>Score</th>
          <th>Decision Explanation</th>
        </tr>
      </thead>
      <tbody>
        ${rows}
        ${unassignedRows}
      </tbody>
    </table>
  `;
}

function buildLookup(items) {
  return items.reduce((acc, item) => {
    acc[item.id] = item;
    return acc;
  }, {});
}

function setStatus(message, isError = false) {
  const statusEl = document.getElementById("run-status");
  statusEl.textContent = message;
  statusEl.style.color = isError ? "#ab2f44" : "#395676";
}

function prettyJson(value) {
  return JSON.stringify(value, null, 2);
}

function fillInputs(data) {
  document.getElementById("resources-editor").value = prettyJson(data.resources);
  document.getElementById("requests-editor").value = prettyJson(data.requests);

  document.getElementById("weight-load").value = data.weights.load_penalty_per_job;
  document.getElementById("weight-priority-discount").value = data.weights.priority_discount_factor;
  document.getElementById("weight-unassigned-base").value = data.weights.unassigned_base_penalty;
  document.getElementById("weight-unassigned-priority").value = data.weights.unassigned_priority_penalty;
}

function readInputs() {
  return {
    resources: JSON.parse(document.getElementById("resources-editor").value),
    requests: JSON.parse(document.getElementById("requests-editor").value),
    weights: {
      load_penalty_per_job: Number.parseFloat(document.getElementById("weight-load").value),
      priority_discount_factor: Number.parseFloat(document.getElementById("weight-priority-discount").value),
      unassigned_base_penalty: Number.parseFloat(document.getElementById("weight-unassigned-base").value),
      unassigned_priority_penalty: Number.parseFloat(document.getElementById("weight-unassigned-priority").value),
    },
  };
}

function renderAll(data) {
  const resourcesById = buildLookup(data.resources);
  const requestsById = buildLookup(data.requests);

  const greedyMap = resetMap("greedy", "map-greedy");
  const batchMap = resetMap("batch", "map-batch");

  drawBaseMarkers(greedyMap, data.resources, data.requests);
  drawBaseMarkers(batchMap, data.resources, data.requests);
  drawAssignmentLines(greedyMap, resourcesById, requestsById, data.results.greedy);
  drawAssignmentLines(batchMap, resourcesById, requestsById, data.results.batch_optimal);

  renderMetrics(data.results);
  renderTable("table-greedy", data.results.greedy, resourcesById, requestsById);
  renderTable("table-batch", data.results.batch_optimal, resourcesById, requestsById);
}

async function runWithCurrentInputs() {
  try {
    setStatus("Running allocation...");
    const payload = readInputs();
    const data = await rerunScenario(payload);
    renderAll(data);
    setStatus("Run complete. Updated both algorithm results.");
  } catch (error) {
    setStatus(error.message, true);
  }
}

async function reloadSample() {
  const data = await fetchScenario();
  fillInputs(data);
  renderAll(data);
  setStatus("Loaded sample scenario.");
}

function attachEvents() {
  document.getElementById("run-allocation").addEventListener("click", () => {
    runWithCurrentInputs();
  });

  document.getElementById("reset-sample").addEventListener("click", () => {
    reloadSample().catch((error) => setStatus(error.message, true));
  });
}

async function init() {
  attachEvents();
  await reloadSample();
}

init().catch((error) => {
  document.body.innerHTML = `<main class="layout"><h2>Unable to load dashboard</h2><p>${error.message}</p></main>`;
});

