async function handleLogin(event) {
    event.preventDefault();
    const email = document.getElementById("email").value.trim();
    const password = document.getElementById("password").value;

    if (!email || !password) {
        alert("Please enter email and password.");
        return;
    }

    showLoader();
    try {
        const data = await apiRequest("/api/login", {
            method: "POST",
            body: JSON.stringify({ email, password }),
        });

        setAuthToken(data.token);
        setCurrentUser(data.user);
        window.location.href = "trending.html";
    } catch (err) {
        alert(err.message || "Login failed.");
    } finally {
        hideLoader();
    }
}

async function handleRegister(event) {
    event.preventDefault();
    const name = document.getElementById("name").value.trim();
    const email = document.getElementById("email").value.trim();
    const password = document.getElementById("password").value;

    if (!name || !email || !password) {
        alert("Please fill all fields.");
        return;
    }

    showLoader();
    try {
        const data = await apiRequest("/api/register", {
            method: "POST",
            body: JSON.stringify({ name, email, password }),
        });

        setAuthToken(data.token);
        setCurrentUser(data.user);
        window.location.href = "trending.html";
    } catch (err) {
        alert(err.message || "Registration failed.");
    } finally {
        hideLoader();
    }
}


