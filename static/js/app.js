const API_BASE = "/jobs";

const state = {
  jobs: [],
  activeFilter: "",
  activeView: "dashboard",
};

const pageTitle = document.getElementById("page-title");
const pageDescription = document.getElementById("page-description");
const toast = document.getElementById("toast");

const views = {
  dashboard: document.getElementById("dashboard-view"),
  enqueue: document.getElementById("enqueue-view"),
  jobs: document.getElementById("jobs-view"),
};

const viewMeta = {
  dashboard: {
    title: "Operations Dashboard",
    description:
      "Monitor distributed workers, track job lifecycle states, and enqueue background tasks through the Solum control plane.",
  },
  enqueue: {
    title: "Enqueue Job",
    description:
      "Submit a new background task to the Redis-backed queue. Job state is persisted in PostgreSQL.",
  },
  jobs: {
    title: "Job Registry",
    description:
      "Inspect the full job history, filter by status, and cancel pending work items.",
  },
};

function showToast(message) {
  toast.textContent = message;
  toast.classList.add("show");
  setTimeout(() => toast.classList.remove("show"), 2800);
}

function formatDate(value) {
  if (!value) return "—";
  return new Date(value).toLocaleString();
}

function truncateId(id) {
  return `${id.slice(0, 8)}…${id.slice(-4)}`;
}

function statusClass(status) {
  return `status-pill status-${status}`;
}

function buildTable(jobs, options = {}) {
  if (!jobs.length) {
    return `<div class="empty-state">No jobs found.</div>`;
  }

  const rows = jobs
    .map((job) => {
      const cancelBtn =
        job.status === "pending"
          ? `<button class="btn btn-secondary btn-icon" data-cancel="${job.id}">Cancel</button>`
          : "";
      const detailBtn = `<button class="btn btn-secondary btn-icon" data-detail="${job.id}">Details</button>`;

      return `
        <tr>
          <td class="mono">${truncateId(job.id)}</td>
          <td>${job.task_name.replace(/_/g, " ")}</td>
          <td><span class="${statusClass(job.status)}">${job.status}</span></td>
          <td class="mono">${job.retries}</td>
          <td class="mono">${formatDate(job.updated_at)}</td>
          <td class="actions">${detailBtn}${cancelBtn}</td>
        </tr>
      `;
    })
    .join("");

  return `
    <table>
      <thead>
        <tr>
          <th>Job ID</th>
          <th>Task</th>
          <th>Status</th>
          <th>Retries</th>
          <th>Updated</th>
          <th>Actions</th>
        </tr>
      </thead>
      <tbody>${rows}</tbody>
    </table>
  `;
}

function updateStats(jobs) {
  const counts = { pending: 0, running: 0, success: 0, dead: 0 };
  jobs.forEach((job) => {
    if (counts[job.status] !== undefined) counts[job.status] += 1;
  });
  document.getElementById("stat-pending").textContent = counts.pending;
  document.getElementById("stat-running").textContent = counts.running;
  document.getElementById("stat-success").textContent = counts.success;
  document.getElementById("stat-dead").textContent = counts.dead;
}

async function fetchJobs(status = "") {
  const url = status ? `${API_BASE}?status=${status}` : API_BASE;
  const response = await fetch(url);
  if (!response.ok) throw new Error("Failed to fetch jobs");
  return response.json();
}

async function refreshJobs() {
  try {
    state.jobs = await fetchJobs();
    updateStats(state.jobs);
    document.getElementById("recent-jobs-table").innerHTML = buildTable(
      state.jobs.slice(0, 8)
    );
    renderFilteredJobs();
    bindTableActions(document.getElementById("recent-jobs-table"));
    bindTableActions(document.getElementById("all-jobs-table"));
  } catch (error) {
    showToast(error.message);
  }
}

function renderFilteredJobs() {
  const filtered = state.activeFilter
    ? state.jobs.filter((job) => job.status === state.activeFilter)
    : state.jobs;
  document.getElementById("all-jobs-table").innerHTML = buildTable(filtered);
}

function bindTableActions(container) {
  container.querySelectorAll("[data-cancel]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const id = btn.dataset.cancel;
      try {
        await fetch(`${API_BASE}/${id}`, { method: "DELETE" });
        showToast("Job cancelled.");
        await refreshJobs();
      } catch {
        showToast("Failed to cancel job.");
      }
    });
  });

  container.querySelectorAll("[data-detail]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const id = btn.dataset.detail;
      try {
        const response = await fetch(`${API_BASE}/${id}`);
        const job = await response.json();
        const message = job.error_message
          ? `Error: ${job.error_message}`
          : `Status: ${job.status}`;
        showToast(`${truncateId(job.id)} — ${message}`);
      } catch {
        showToast("Failed to load job details.");
      }
    });
  });
}

function switchView(view) {
  state.activeView = view;
  Object.entries(views).forEach(([key, el]) => {
    el.hidden = key !== view;
  });
  document.querySelectorAll(".nav-item").forEach((item) => {
    item.classList.toggle("active", item.dataset.view === view);
  });
  const meta = viewMeta[view];
  pageTitle.textContent = meta.title;
  pageDescription.textContent = meta.description;
}

document.querySelectorAll(".nav-item").forEach((item) => {
  item.addEventListener("click", () => switchView(item.dataset.view));
});

document.getElementById("refresh-btn").addEventListener("click", refreshJobs);

document.getElementById("status-filters").addEventListener("click", (event) => {
  const chip = event.target.closest(".filter-chip");
  if (!chip) return;
  state.activeFilter = chip.dataset.status;
  document.querySelectorAll(".filter-chip").forEach((el) => {
    el.classList.toggle("active", el === chip);
  });
  renderFilteredJobs();
  bindTableActions(document.getElementById("all-jobs-table"));
});

document.getElementById("enqueue-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const task = document.getElementById("task-select").value;
  const payloadRaw = document.getElementById("payload-input").value.trim();
  let payload = {};

  if (payloadRaw) {
    try {
      payload = JSON.parse(payloadRaw);
    } catch {
      showToast("Payload must be valid JSON.");
      return;
    }
  }

  try {
    const response = await fetch(API_BASE, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ task, payload }),
    });
    if (!response.ok) {
      const error = await response.json();
      throw new Error(error.detail || "Enqueue failed");
    }
    const job = await response.json();
    showToast(`Job ${truncateId(job.id)} enqueued.`);
    document.getElementById("payload-input").value = "";
    await refreshJobs();
    switchView("dashboard");
  } catch (error) {
    showToast(error.message);
  }
});

refreshJobs();
setInterval(refreshJobs, 5000);
