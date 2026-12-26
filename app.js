const TOKEN_KEY = "access_token";

function gettoken() {return localStorage.getItem(TOKEN_KEY)}
function settoken(token) {localStorage.setItem(TOKEN_KEY,token)}

function getAuthHeaders(extra = {}) {
  const token = gettoken();
  return {
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
    ...extra,
  };
}

function setAuthenticatedView (isloggedin) {
  const loginSection = document.getElementById("login");
  const tasksSection = document.getElementById("tasks");

  if (loginSection) {loginSection.style.display = isloggedin ? "none" : "block";}
  if (tasksSection) {tasksSection.style.display = isloggedin ? "block": "none" ;}
}

document.getElementById("userform").addEventListener("submit", async function (e) {
  e.preventDefault();

  const name = document.getElementById("username").value;
  const password = document.getElementById("password").value;

  const response = await fetch("/auth/login", {
    method: "POST",
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
    body: new URLSearchParams({ username: name, password }),
  });

  if (response.ok) {
    const data = await response.json();
    localStorage.setItem(TOKEN_KEY, data.access_token);
    document.getElementById("login").style.display = "none";
    document.getElementById("tasks").style.display = "block";
    loadtasks();
  } else {
    const data = await response.json();
    const message =
      typeof data.detail === "string"
        ? data.detail
        : "Please check your username and password";
    alert(message);
  }
});

document.getElementById("signup-btn").addEventListener("click", async function () {
  const name = document.getElementById("username").value;
  const password = document.getElementById("password").value;

  const response = await fetch("/auth/signup", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username: name, password: password }),
  });

  if (!response.ok) {
    const data = await response.json();
    const message =
      typeof data.detail === "string" ? data.detail : "Invalid credentials.";
    alert(message);
    return;
  }

  const loginResponse = await fetch("/auth/login", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username: name, password: password }),
  });

  if (loginResponse.ok) {
    const tokenData = await loginResponse.json();
    settoken(tokenData.access_token);
    document.getElementById("login").style.display = "none";
    document.getElementById("tasks").style.display = "block";
    alert("Signed up successfully");
    loadtasks();
  } else {
    const data = await loginResponse.json();
    const message =
      typeof data.detail === "string"
        ? data.detail
        : "Signed up, but automatic login failed.";
    alert(message);
  }
});

function logout () {
  localStorage.removeItem(TOKEN_KEY);
  const tasklist = document.getElementById("task-list");
  if (tasklist) {tasklist.innerHTML = "";}
  setAuthenticatedView(false);
}

const logoutbtn = document.getElementById("logout-btn")
if (logoutbtn) {logoutbtn.addEventListener("click", logout)}

document.addEventListener("DOMContentLoaded", async function () {
  const token = gettoken();
  if (!token) {
    setAuthenticatedView(false);
    return;
  }
  setAuthenticatedView(true);
  await loadtasks();
})

document.getElementById("taskform").addEventListener("submit", async function (e) {
  e.preventDefault();

  const taskTitle = document.getElementById("task-title").value;

  const response = await fetch("/add", {
    method: "POST",
    headers: getAuthHeaders({
      "Content-Type": "application/x-www-form-urlencoded",
    }),
    body: new URLSearchParams({ Title: taskTitle, Completed: "false" }),
  });

  if (response.ok) {
    document.getElementById("task-title").value = "";
    loadtasks();
  }
});

async function loadtasks() {
  const response = await fetch("/tasks", {
    headers: getAuthHeaders(),
  });

  if (response.status === 401) {
    localStorage.removeItem(TOKEN_KEY);
    document.getElementById("tasks").style.display = "none";
    document.getElementById("login").style.display = "block";
    return;
  }

  const tasks = await response.json();
  const taskList = document.getElementById("task-list");
  taskList.innerHTML = "";

  tasks.forEach((task) => {
    const task_id = task.UserTaskNumber ?? task[2];
    const title = task.Title ?? task[4];
    const completed = Boolean(task.Completed ?? task[5]);

    const row = document.createElement("tr");
    row.innerHTML = `
      <td>${task_id}</td>
      <td>${title}</td>
      <td>${completed ? "Completed" : "Pending"}</td>
    `;

    const actionCell = document.createElement("td");
    if (!completed) {
      const button = document.createElement("button");
      button.textContent = "✅";
      button.addEventListener("click", async function () {
        const res = await fetch(`/complete/${id}`, {
          method: "PUT",
          headers: getAuthHeaders(),
        });
        if (res.ok) {loadtasks();}
      });
      actionCell.appendChild(button);
    } else {actionCell.textContent = "-";}

    const deleteButton = document.createElement("button");
    deleteButton.textContent = "🗑";
    deleteButton.addEventListener("click", async function () {
      await deleteTasks(id);
    });

    const deleteCell = document.createElement("td");
    deleteCell.appendChild(deleteButton);

    row.appendChild(actionCell);
    row.appendChild(deleteCell);
    taskList.appendChild(row);
  });
}

async function deleteTasks(task_id) {
  const response = await fetch(`/delete/${task_id}`, {method: "DELETE",headers: getAuthHeaders(),});
  if (response.ok) {
    loadtasks();
  }
}
