async function loadPosts() {
    requireAuth();
    initUserBadge();
    showLoader();
    try {
        const posts = await apiRequest("/api/posts");
        const tbody = document.getElementById("postsTableBody");
        tbody.innerHTML = "";
        posts.forEach((post) => {
            const tr = document.createElement("tr");
            const preview = (post.content || "").slice(0, 60) + ((post.content || "").length > 60 ? "..." : "");
            const scheduled = post.scheduled_at
                ? '<span style="color:#38bdf8;font-weight:600;">' + post.scheduled_at + '</span>'
                : '<span style="color:#6b7280;">Not scheduled</span>';
            tr.innerHTML =
                '<td>' + post.title + '</td>' +
                '<td style="font-size:12px;color:#9ca3af;">' + preview + '</td>' +
                '<td>' + scheduled + '</td>' +
                '<td style="font-size:11px;color:#6b7280;">' + (post.created_at || " - ") + '</td>' +
                '<td>' +
                    '<button class="btn-secondary" data-id="' + post.id + '" data-content="' + encodeURIComponent(post.content || "") + '" data-scheduled="' + (post.scheduled_at || "") + '" data-title="' + encodeURIComponent(post.title || "") + '" data-action="edit">Edit</button> ' +
                    '<button class="btn-danger" data-id="' + post.id + '" data-action="delete">Delete</button>' +
                '</td>';
            tbody.appendChild(tr);
        });
    } catch (err) {
        console.error(err);
        alert("Failed to load posts: " + err.message);
    } finally {
        hideLoader();
    }
}

async function handlePostSubmit(event) {
    event.preventDefault();
    const id = document.getElementById("postId").value;
    const title = document.getElementById("postTitle").value.trim();
    const content = document.getElementById("postContent").value.trim();
    const scheduledAt = document.getElementById("postScheduledAt").value || null;

    if (!title || !content) {
        alert("Please fill in title and content.");
        return;
    }

    const payload = { title, content, platform: "Generic", scheduled_at: scheduledAt };

    showLoader();
    try {
        if (id) {
            await apiRequest("/api/posts/" + id, { method: "PUT", body: JSON.stringify(payload) });
        } else {
            await apiRequest("/api/posts", { method: "POST", body: JSON.stringify(payload) });
        }
        resetPostForm();
        await loadPosts();
    } catch (err) {
        console.error(err);
        alert("Failed to save post: " + err.message);
    } finally {
        hideLoader();
    }
}

function resetPostForm() {
    document.getElementById("postId").value = "";
    document.getElementById("postTitle").value = "";
    document.getElementById("postContent").value = "";
    document.getElementById("postScheduledAt").value = "";
    document.getElementById("postSubmitBtn").textContent = "Schedule Post";
}

async function onPostsTableClick(event) {
    const btn = event.target.closest("button");
    if (!btn) return;
    const id = btn.getAttribute("data-id");
    const action = btn.getAttribute("data-action");
    if (!id || !action) return;

    if (action === "edit") {
        document.getElementById("postId").value = id;
        document.getElementById("postTitle").value = decodeURIComponent(btn.getAttribute("data-title") || "");
        document.getElementById("postContent").value = decodeURIComponent(btn.getAttribute("data-content") || "");
        document.getElementById("postScheduledAt").value = btn.getAttribute("data-scheduled") || "";
        document.getElementById("postSubmitBtn").textContent = "Update Post";
        document.getElementById("postTitle").focus();
    } else if (action === "delete") {
        if (!confirm("Delete this post? This cannot be undone.")) return;
        showLoader();
        try {
            await apiRequest("/api/posts/" + id, { method: "DELETE" });
            await loadPosts();
        } catch (err) {
            console.error(err);
            alert("Failed to delete post: " + err.message);
        } finally {
            hideLoader();
        }
    }
}

document.addEventListener("DOMContentLoaded", () => {
    loadPosts();
    document.getElementById("postForm").addEventListener("submit", handlePostSubmit);
    document.getElementById("postsTableBody").addEventListener("click", onPostsTableClick);
});
