const chatArea = document.getElementById("chat-messages");
const chatInput = document.getElementById("chat-input");
const sendBtn = document.getElementById("send-btn");
const clearBtn = document.getElementById("clear-btn");
const refreshBtn = document.getElementById("refresh-btn");
const logoutBtn = document.getElementById("logout-btn");
const fileInput = document.getElementById("file-input");

// Append message to chat area
function appendMessage(content, type="right") {
    const emptyDiv = chatArea.querySelector(".empty");
    if (emptyDiv) emptyDiv.remove();

    const msgDiv = document.createElement("div");
    msgDiv.classList.add("msg", type);
    msgDiv.innerHTML = `<div class="content">${content}</div>
                        <div class="meta">${new Date().toLocaleTimeString([], {hour: '2-digit', minute:'2-digit'})}</div>`;
    chatArea.appendChild(msgDiv);
    chatArea.scrollTop = chatArea.scrollHeight;
}

// Send message to backend
async function sendMessage(msg) {
    appendMessage(msg, "right");
    chatInput.value = "";

    try {
        const response = await fetch(`/get_response?msg=${encodeURIComponent(msg)}`);
        const data = await response.json();
        appendMessage(data.response, "left");
    } catch (err) {
        appendMessage("Error: could not get response.", "left");
    }
}

// Send button click
sendBtn.addEventListener("click", () => {
    const msg = chatInput.value.trim();
    if (!msg) return;
    sendMessage(msg);
});

// Enter key support
chatInput.addEventListener("keydown", (e) => {
    if (e.key === "Enter") sendBtn.click();
});

// Clear chat
clearBtn.addEventListener("click", () => {
    chatArea.innerHTML = '<div class="empty">Start a conversation...</div>';
});

// Refresh page
refreshBtn.addEventListener("click", () => location.reload());

// Logout
logoutBtn.addEventListener("click", () => {
    window.location.href = "/logout";
});
