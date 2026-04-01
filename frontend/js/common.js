function showLoader() {
    const el = document.getElementById("globalLoader");
    if (el) el.style.display = "flex";
}

function hideLoader() {
    const el = document.getElementById("globalLoader");
    if (el) el.style.display = "none";
}

function requireAuth() {
    const token = getAuthToken();
    if (!token) {
        window.location.href = "login.html";
    }
}

function initUserBadge() {
    const user = getCurrentUser();
    const nameEl = document.getElementById("topbarUserName");
    const avatarEl = document.getElementById("topbarAvatar");
    if (user) {
        if (nameEl) {
            nameEl.textContent = user.name || "User";
        }
        if (avatarEl) {
            const initials =
                (user.name || "U")
                    .split(" ")
                    .map((n) => n[0])
                    .join("")
                    .toUpperCase()
                    .slice(0, 2) || "U";
            avatarEl.textContent = initials;
        }
    }
}

function logout() {
    setAuthToken(null);
    setCurrentUser(null);
    window.location.href = "/login.html";
}

document.addEventListener("DOMContentLoaded", () => {
    const logoutBtn = document.getElementById("sidebarLogout");
    if (logoutBtn) {
        logoutBtn.addEventListener("click", logout);
    }
});

