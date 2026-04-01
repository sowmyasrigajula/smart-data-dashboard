async function loadComments() {
    requireAuth();
    initUserBadge();
    showLoader();
    try {
        const comments = await apiRequest("/api/comments");
        const tbody = document.getElementById("commentsTableBody");
        tbody.innerHTML = "";
        comments.forEach((c) => {
            const tr = document.createElement("tr");
            tr.innerHTML = `
                <td>${c.username}</td>
                <td>${c.comment_text}</td>
                <td><span class="pill">${c.platform}</span></td>
                <td>${c.created_at || " - "}</td>
                <td>
                    <button class="btn-secondary" data-id="${c.id}" data-post-id="${c.post_id ||
                        ""}" data-action="reply">Reply</button>
                    <button class="btn-danger" data-id="${c.id}" data-action="delete">Delete</button>
                </td>
            `;
            tbody.appendChild(tr);
        });
    } catch (err) {
        console.error(err);
        alert("Failed to load comments: " + err.message);
    } finally {
        hideLoader();
    }
}

async function onCommentsTableClick(event) {
    const btn = event.target.closest("button");
    if (!btn) return;
    const id = btn.getAttribute("data-id");
    const action = btn.getAttribute("data-action");
    if (!id || !action) return;

    if (action === "delete") {
        if (!confirm("Delete this comment?")) return;
        showLoader();
        try {
            await apiRequest(`/api/comments/${id}`, { method: "DELETE" });
            await loadComments();
        } catch (err) {
            console.error(err);
            alert("Failed to delete comment: " + err.message);
        } finally {
            hideLoader();
        }
    } else if (action === "reply") {
        const reply = prompt("Reply to this comment:");
        if (!reply) return;
        const postId = btn.getAttribute("data-post-id") || null;
        showLoader();
        try {
            await apiRequest("/api/comments", {
                method: "POST",
                body: JSON.stringify({
                    post_id: postId ? Number(postId) : null,
                    username: "You",
                    comment_text: reply,
                    platform: "Generic",
                    parent_comment_id: Number(id),
                }),
            });
            await loadComments();
        } catch (err) {
            console.error(err);
            alert("Failed to send reply: " + err.message);
        } finally {
            hideLoader();
        }
    }
}

document.addEventListener("DOMContentLoaded", () => {
    loadComments();
    document
        .getElementById("commentsTableBody")
        .addEventListener("click", onCommentsTableClick);
});

