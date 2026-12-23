document.getElementById("userform").addEventListener("submit", async function (e) {
    e.preventDefault();

    const name = document.getElementById("username").value;
    const password = document.getElementById("password").value;

    const response = await fetch("/auth/login", {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify({username: name, password: password})
    });

    if (response.ok) {
        document.getElementById("login").style.display = "none";
        document.getElementById("tasks").style.display = "block";
        loadtasks();
    }
    else {
        const data = await response.json();
        const message = typeof data.detail === "string" ? data.detail : "Please check your username and password";
        alert (message)
    }
});

document.getElementById("signup-btn").addEventListener("click", async function (e) {

    const name = document.getElementById ("username").value;
    const password = document.getElementById ("password").value;

    const response = await fetch ("/auth/signup", {
        method : "POST",
        headers : {"Content-Type" : "application/json"},
        body : JSON.stringify ({username : name,password : password})
    });

    if (response.ok) {
        document.getElementById("login").style.display = "none";
        document.getElementById("tasks").style.display  = "block";
        alert ("Signed up successfully");
        loadtasks();
    }
    else {
        const data = await response.json();
        const message = typeof data.detail === "string" ? data.detail : "Invalid credentials.";
        alert (message);
    }
});

document.getElementById("taskform").addEventListener("submit", async function (e) {
    e.preventDefault();

    const task = document.getElementById("task-title").value;

    const response = await fetch("http://127.0.0.1:8000/add", {
        method: "POST",
        headers: {"Content-Type": "application/x-www-form-urlencoded"},
        body: new URLSearchParams({Title: task, Completed: false})
    });

    if (response.ok) {
        document.getElementById("task-title").value = "";
        loadtasks();
    }
});

async function loadtasks() {
    const response = await fetch("http://127.0.0.1:8000/tasks");
    const tasks = await response.json();

    const taskList = document.getElementById("task-list");
    taskList.innerHTML = "";

    tasks.forEach(task => {
        const row = document.createElement("tr");

        row.innerHTML = `
            <td>${task[0]}</td>
            <td>${task[1]}</td>
            <td>${task[2] ? "Completed" : "Pending"}</td>
        `;
        const actionCell = document.createElement ("td")
        if (task[2] === 0) {
            const button = document.createElement ("button");
            button.textContent = "✅";

            button.addEventListener("click", async function () {
                const response = await fetch ("http://127.0.0.1:8000/complete/" + task[0], {method : "PUT"})
                if (response.ok) {loadtasks();}
            });

            actionCell.appendChild(button);
        }
        else {actionCell.textContent = "-";}
        
        const deleteButton = document.createElement ("button");
        deleteButton.textContent = "🗑";
        deleteButton.addEventListener ("click", async function () {await deleteTasks(task[0]);});

        const deleteCell = document.createElement("td");
        deleteCell.appendChild(deleteButton);
        
        row.appendChild(actionCell)
        row.appendChild(deleteCell)
        taskList.appendChild(row);
    });
}

async function deleteTasks (task_id) {
    const response = await fetch("http://127.0.0.1:8000/delete/" + task_id, {method:"DELETE"});
    if (response.ok) {loadtasks();}
}
