/* API helper for connecting the Amuma frontend to the FastAPI backend.
 * Stores ONLY the JWT access token in localStorage; passwords are never stored.
 */
window.AmumaAPI = (() => {
    "use strict";

    const TOKEN_KEY = "amuma_access_token";
    // When served by FastAPI on http://127.0.0.1:8000, use same-origin "".
    // If opened via Live Server (e.g., port 5500), point to http://127.0.0.1:8000.
    const API_BASE = window.location.port === "8000" ? "" : "http://127.0.0.1:8000";

    function getToken() {
        try {
            return window.localStorage.getItem(TOKEN_KEY) || "";
        } catch (err) {
            return "";
        }
    }

    function setToken(token) {
        try {
            if (token) {
                window.localStorage.setItem(TOKEN_KEY, token);
            } else {
                window.localStorage.removeItem(TOKEN_KEY);
            }
        } catch (err) {
            // Storage may be blocked in private browsing.
        }
    }

    function clearToken() {
        setToken("");
    }

    async function request(path, options = {}) {
        const headers = Object.assign({ "Content-Type": "application/json" }, options.headers || {});
        const token = getToken();
        if (token) {
            headers["Authorization"] = "Bearer " + token;
        }

        const response = await fetch(API_BASE + path, Object.assign({}, options, { headers }));

        if (response.status === 204) {
            return null;
        }

        let data = null;
        try {
            data = await response.json();
        } catch (err) {
            data = null;
        }

        if (!response.ok) {
            const detail = data && data.detail
                ? (typeof data.detail === "string" ? data.detail : JSON.stringify(data.detail))
                : "Request failed (" + response.status + ")";
            const error = new Error(detail);
            error.status = response.status;
            throw error;
        }

        return data;
    }

    function initials(name) {
        return String(name || "?")
            .trim()
            .split(/\s+/)
            .slice(0, 2)
            .map((word) => word.charAt(0))
            .join("")
            .toUpperCase();
    }

    return {
        API_BASE,
        getToken,
        setToken,
        clearToken,
        initials,
        // Auth
        register: (display_name, email, password) =>
            request("/auth/register", {
                method: "POST",
                body: JSON.stringify({ display_name, email, password })
            }),
        login: (email, password) =>
            request("/auth/login", {
                method: "POST",
                body: JSON.stringify({ email, password })
            }),
        me: () => request("/auth/me"),
        // Users
        updateProfile: (display_name, bio) =>
            request("/users/me", {
                method: "PUT",
                body: JSON.stringify({ display_name, bio })
            }),
        // Posts
        listPosts: (mine = false) => request("/posts" + (mine ? "?mine=true" : "")),
        createPost: (text) =>
            request("/posts", {
                method: "POST",
                body: JSON.stringify({ text })
            }),
        updatePost: (postId, text) =>
            request("/posts/" + postId, {
                method: "PUT",
                body: JSON.stringify({ text })
            }),
        deletePost: (postId) =>
            request("/posts/" + postId, {
                method: "DELETE"
            }),
        toggleLike: (postId) =>
            request("/posts/" + postId + "/like", {
                method: "POST"
            }),
        addComment: (postId, text) =>
            request("/posts/" + postId + "/comments", {
                method: "POST",
                body: JSON.stringify({ text })
            }),
        deleteComment: (postId, commentId) =>
            request("/posts/" + postId + "/comments/" + commentId, {
                method: "DELETE"
            })
    };
})();
