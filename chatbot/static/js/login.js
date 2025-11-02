// Toggle password visibility
function togglePassword() {
  const passwordInput = document.getElementById("password");
  const toggleBtn = document.querySelector(".toggle-password");
  const type = passwordInput.getAttribute("type") === "password" ? "text" : "password";
  passwordInput.setAttribute("type", type);
  toggleBtn.textContent = type === "password" ? "👁" : "🙈";
}

// Handle login
document.addEventListener("DOMContentLoaded", function () {
  const loginForm = document.getElementById("login-form");

  loginForm.addEventListener("submit", function (e) {
    e.preventDefault();

    const name = document.getElementById("name").value.trim();
    const usn = document.getElementById("usn").value.trim();
    const password = document.getElementById("password").value.trim();

    if (!name || !usn || !password) {
      alert("Please fill in all fields.");
      return;
    }

    // Simulated login check (you can connect to backend later)
    if (name === "admin" && usn === "12345" && password === "admin123") {
      alert("Login successful! Redirecting to chatbot...");
      window.location.href = "chatbot.html"; // ✅ Go to chatbot page
    } else {
      alert("Invalid credentials. Please try again.");
    }
  });
});
