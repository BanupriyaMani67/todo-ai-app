/* ==========================================================
   script.js
   ----------
   This file talks to our Flask backend using fetch() calls.
   It handles:
     - Loading all tasks when the page opens (GET)
     - Adding a new task (POST)
     - Toggling done / editing text (PUT)
     - Deleting a task (DELETE)
     - Live AI category preview while typing
     - Filtering tasks by category
   ========================================================== */

const API_URL = "/api/tasks";
const CLASSIFY_URL = "/api/classify";

// Grab all the DOM elements we'll need
const taskForm = document.getElementById("task-form");
const taskInput = document.getElementById("task-input");
const categorySelect = document.getElementById("category-select");
const taskList = document.getElementById("task-list");
const emptyMessage = document.getElementById("empty-message");
const aiPreview = document.getElementById("ai-preview");
const predictedCategorySpan = document.getElementById("predicted-category");
const filterButtons = document.querySelectorAll(".filter-btn");

let allTasks = [];          // cache of tasks fetched from the server
let activeFilter = "All";   // currently selected filter tab
let debounceTimer = null;   // used to avoid calling the API on every keystroke

// ----------------------------------------------------------
// LOAD TASKS ON PAGE START
// ----------------------------------------------------------
document.addEventListener("DOMContentLoaded", loadTasks);

async function loadTasks() {
  try {
    const res = await fetch(API_URL);
    allTasks = await res.json();
    renderTasks();
  } catch (err) {
    console.error("Failed to load tasks:", err);
  }
}

// ----------------------------------------------------------
// RENDER TASKS TO THE PAGE
// ----------------------------------------------------------
function renderTasks() {
  // Filter the cached tasks based on the active tab
  const visibleTasks =
    activeFilter === "All"
      ? allTasks
      : allTasks.filter((t) => t.category === activeFilter);

  taskList.innerHTML = "";

  if (visibleTasks.length === 0) {
    emptyMessage.classList.remove("hidden");
  } else {
    emptyMessage.classList.add("hidden");
  }

  visibleTasks.forEach((task) => {
    const li = document.createElement("li");
    li.className = "task-item" + (task.done ? " done" : "");
    li.dataset.id = task.id;

    li.innerHTML = `
      <input type="checkbox" class="task-checkbox" ${task.done ? "checked" : ""} />
      <span class="task-text" contenteditable="false">${escapeHtml(task.text)}</span>
      <span class="category-badge category-${task.category}">${task.category}</span>
      <button class="delete-btn" title="Delete task">✕</button>
    `;

    taskList.appendChild(li);
  });
}

// Escape user input so it can't break our HTML (basic safety)
function escapeHtml(str) {
  const div = document.createElement("div");
  div.textContent = str;
  return div.innerHTML;
}

// ----------------------------------------------------------
// ADD NEW TASK  (CREATE)
// ----------------------------------------------------------
taskForm.addEventListener("submit", async (e) => {
  e.preventDefault();

  const text = taskInput.value.trim();
  if (!text) return;

  const category = categorySelect.value; // "Auto" or manual choice

  try {
    const res = await fetch(API_URL, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text, category }),
    });

    if (!res.ok) {
      const errData = await res.json();
      alert(errData.error || "Something went wrong");
      return;
    }

    const newTask = await res.json();
    allTasks.unshift(newTask); // add to top of our local list
    renderTasks();

    // Reset the form
    taskInput.value = "";
    categorySelect.value = "Auto";
    aiPreview.classList.add("hidden");
  } catch (err) {
    console.error("Failed to add task:", err);
  }
});

// ----------------------------------------------------------
// LIVE AI PREVIEW WHILE TYPING (debounced)
// ----------------------------------------------------------
taskInput.addEventListener("input", () => {
  clearTimeout(debounceTimer);

  const text = taskInput.value.trim();
  if (!text || categorySelect.value !== "Auto") {
    aiPreview.classList.add("hidden");
    return;
  }

  // Wait 400ms after the user stops typing before calling the API,
  // so we don't spam the server on every keystroke.
  debounceTimer = setTimeout(async () => {
    try {
      const res = await fetch(CLASSIFY_URL, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text }),
      });
      const data = await res.json();

      if (data.category) {
        predictedCategorySpan.textContent = data.category;
        predictedCategorySpan.className = `category-${data.category}`;
        aiPreview.classList.remove("hidden");
      }
    } catch (err) {
      console.error("Preview classify failed:", err);
    }
  }, 400);
});

// ----------------------------------------------------------
// TOGGLE DONE / EDIT TEXT / DELETE  (UPDATE + DELETE)
// Using event delegation so we only attach ONE listener
// to the whole list instead of one per task.
// ----------------------------------------------------------
taskList.addEventListener("click", async (e) => {
  const li = e.target.closest(".task-item");
  if (!li) return;
  const taskId = Number(li.dataset.id);

  // --- Toggle done checkbox ---
  if (e.target.classList.contains("task-checkbox")) {
    const task = allTasks.find((t) => t.id === taskId);
    const newDone = e.target.checked;

    updateTask(taskId, { done: newDone });
    if (task) task.done = newDone;
    li.classList.toggle("done", newDone);
  }

  // --- Delete task ---
  if (e.target.classList.contains("delete-btn")) {
    if (!confirm("Delete this task?")) return;

    try {
      await fetch(`${API_URL}/${taskId}`, { method: "DELETE" });
      allTasks = allTasks.filter((t) => t.id !== taskId);
      renderTasks();
    } catch (err) {
      console.error("Failed to delete task:", err);
    }
  }
});

// --- Edit task text by double-clicking it ---
taskList.addEventListener("dblclick", (e) => {
  if (!e.target.classList.contains("task-text")) return;
  e.target.setAttribute("contenteditable", "true");
  e.target.focus();
});

// Save edited text when user clicks away (blur) or presses Enter
taskList.addEventListener(
  "blur",
  (e) => {
    if (!e.target.classList.contains("task-text")) return;
    e.target.setAttribute("contenteditable", "false");

    const li = e.target.closest(".task-item");
    const taskId = Number(li.dataset.id);
    const newText = e.target.textContent.trim();

    if (newText) {
      updateTask(taskId, { text: newText });
    }
  },
  true
);

taskList.addEventListener("keydown", (e) => {
  if (e.target.classList.contains("task-text") && e.key === "Enter") {
    e.preventDefault();
    e.target.blur(); // triggers the save logic above
  }
});

// Shared helper to PUT an update to the server
async function updateTask(taskId, changes) {
  try {
    const res = await fetch(`${API_URL}/${taskId}`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(changes),
    });
    const updated = await res.json();

    // Sync our local cache with the server's response
    // (category may have changed if text was edited)
    const idx = allTasks.findIndex((t) => t.id === taskId);
    if (idx !== -1) allTasks[idx] = updated;
    renderTasks();
  } catch (err) {
    console.error("Failed to update task:", err);
  }
}

// ----------------------------------------------------------
// FILTER TABS
// ----------------------------------------------------------
filterButtons.forEach((btn) => {
  btn.addEventListener("click", () => {
    filterButtons.forEach((b) => b.classList.remove("active"));
    btn.classList.add("active");
    activeFilter = btn.dataset.filter;
    renderTasks();
  });
});
