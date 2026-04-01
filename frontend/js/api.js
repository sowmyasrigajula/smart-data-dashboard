// ==========================
// Configuration
// ==========================
const API_BASE_URL = "http://127.0.0.1:5000";

// ==========================
// Local Storage Helpers
// ==========================
function getAuthToken() {
    return window.localStorage.getItem("authToken");
}

function setAuthToken(token) {
    if (token) {
        window.localStorage.setItem("authToken", token);
    } else {
        window.localStorage.removeItem("authToken");
    }
}

function setCurrentUser(user) {
    if (user) {
        window.localStorage.setItem("currentUser", JSON.stringify(user));
    } else {
        window.localStorage.removeItem("currentUser");
    }
}

function getCurrentUser() {
    try {
        const raw = window.localStorage.getItem("currentUser");
        return raw ? JSON.parse(raw) : null;
    } catch {
        return null;
    }
}

// ==========================
// Login Function
// ==========================
async function login(email, password) {
    try {
        const response = await fetch(`${API_BASE_URL}/api/login`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ email, password })
        });

        if (!response.ok) {
            const errorData = await response.json();
            throw new Error(errorData.message || `Login failed with status ${response.status}`);
        }

        const data = await response.json();
        if (data.token) setAuthToken(data.token);
        if (data.user) setCurrentUser(data.user);

        return data;
    } catch (err) {
        console.error("Login Error:", err);
        throw err;
    }
}

// ==========================
// Logout Function
// ==========================
function logout() {
    setAuthToken(null);
    setCurrentUser(null);
    window.location.href = "login.html"; // redirect to login page
}

// ==========================
// Generic API Request Function
// ==========================
async function apiRequest(path, options = {}) {
    const url = `${API_BASE_URL}${path}`;
    const headers = new Headers(options.headers || {});

    // Set default Content-Type if not FormData
    if (!headers.has("Content-Type") && !(options.body instanceof FormData)) {
        headers.set("Content-Type", "application/json");
    }

    // Attach token if exists
    const token = getAuthToken();
    if (token) {
        headers.set("Authorization", `Bearer ${token}`);
    }

    const fetchOptions = {
        method: options.method || "GET",
        headers,
        body: options.body,
    };

    const response = await fetch(url, fetchOptions);

    if (response.status === 401) {
        // Unauthorized -> clear storage and redirect
        logout();
        throw new Error("Unauthorized");
    }

    const isJson = response.headers
        .get("Content-Type")
        ?.toLowerCase()
        .includes("application/json");

    const data = isJson ? await response.json() : await response.text();

    if (!response.ok) {
        const message = data?.message || `Request failed with status ${response.status}`;
        throw new Error(message);
    }

    return data;
}

// ==========================
// Example Usage
// ==========================

// Example login usage
// login('user', 'pass')
//     .then(data => console.log("Logged in:", data))
//     .catch(err => console.error(err));

// Example API usage
// apiRequest('/profile')
//     .then(data => console.log("Profile data:", data))
//     .catch(err => console.error(err));
