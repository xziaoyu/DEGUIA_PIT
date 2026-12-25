/* Connects the five Amuma HTML pages to the FastAPI backend.
 * User input is always rendered with textContent (never raw HTML).
 */
(() => {
    "use strict";

    const api = window.AmumaAPI;
    const page = document.body.dataset.page;
    const prefix = page === "feed" ? "" : "../";
    const expandedComments = new Set();
    let currentUser = null;
    let messageTimer;

    function select(selector) {
        return document.querySelector(selector);
    }

    function create(tag, className, text) {
        const node = document.createElement(tag);
        if (className) {
            node.className = className;
        }
        if (text !== undefined) {
            node.textContent = text;
        }
        return node;
    }

    function showMessage(text) {
        const message = select("#status-message");
        if (!message) {
            return;
        }
        clearTimeout(messageTimer);
        message.textContent = text;
        message.classList.add("visible");
        messageTimer = setTimeout(() => {
            message.classList.remove("visible");
        }, 4500);
    }

    function updateNavForAuth() {
        const nav = select("header nav");
        if (!nav) {
            return;
        }
        const existingLogout = select("#logout-button");
        if (existingLogout) {
            existingLogout.remove();
        }
        const loginLink = nav.querySelector('a[href$="login.html"]');
        const signupLink = nav.querySelector('a[href$="signup.html"]');

        if (currentUser) {
            if (loginLink) loginLink.style.display = "none";
            if (signupLink) signupLink.style.display = "none";

            const logoutBtn = create("button", "nav-logout", "Logout (" + currentUser.display_name + ")");
            logoutBtn.id = "logout-button";
            logoutBtn.type = "button";
            logoutBtn.addEventListener("click", () => {
                api.clearToken();
                currentUser = null;
                showMessage("You have logged out.");
                window.location.href = prefix + "pages/login.html";
            });
            nav.append(logoutBtn);
        } else {
            if (loginLink) loginLink.style.display = "";
            if (signupLink) signupLink.style.display = "";
        }
    }

    function updateProfileUI() {
        const nameNodes = document.querySelectorAll("[data-user-name]");
        const initialNodes = document.querySelectorAll("[data-user-initial]");

        if (currentUser) {
            nameNodes.forEach((n) => { n.textContent = currentUser.display_name; });
            initialNodes.forEach((n) => { n.textContent = api.initials(currentUser.display_name); });
            if (select("#profile-bio")) select("#profile-bio").textContent = currentUser.bio;
            if (select("#profile-email")) select("#profile-email").textContent = currentUser.email + " · Role: " + currentUser.role;
            if (select("#post-count")) select("#post-count").textContent = String(currentUser.post_count || 0);
            if (select("#profile-form")) {
                select("#display-name").value = currentUser.display_name;
                select("#bio").value = currentUser.bio;
            }
        }
    }

    function renderPosts(posts) {
        const list = select("#post-list");
        if (!list) {
            return;
        }
        list.replaceChildren();

        if (!posts.length) {
            const empty = create("section", "card empty-state");
            empty.append(create("h2", "", "No stories yet."));
            if (page === "profile") {
                const link = create("a", "", "Share your first story from the feed →");
                link.href = "../index.html";
                empty.append(link);
            }
            list.append(empty);
            return;
        }

        posts.forEach((post) => {
            const card = create("article", "card post");
            const header = create("div", "post-header");
            const avatar = create("span", "avatar", api.initials(post.author_name));
            avatar.setAttribute("aria-hidden", "true");
            const author = create("div");
            author.append(create("strong", "", post.author_name));
            const subtitle = post.author_role === "admin"
                ? "Moderator"
                : (currentUser && currentUser.id === post.author_id ? "Your post" : "Community member");
            author.append(create("small", "", subtitle));
            header.append(avatar, author);
            card.append(header);

            const bodyText = create("p", "post-text", post.text);
            card.append(bodyText);

            if (["community.png", "wellbeing.png", "creative.png"].includes(post.image)) {
                const image = create("img", "post-image");
                image.src = prefix + "assets/img/" + post.image;
                image.alt = post.image_alt || "Post illustration";
                image.loading = "lazy";
                card.append(image);
            }

            const actions = create("div", "post-actions");

            const like = create("button", "post-action", "Like · " + post.like_count);
            like.type = "button";
            like.setAttribute("aria-pressed", String(post.liked_by_me));
            like.addEventListener("click", async () => {
                if (!currentUser) {
                    showMessage("Please log in to like posts.");
                    return;
                }
                try {
                    await api.toggleLike(post.id);
                    await loadAndRenderPosts();
                } catch (err) {
                    showMessage(err.message);
                }
            });

            const commentsBtn = create("button", "post-action", "Comments · " + post.comments.length);
            commentsBtn.type = "button";
            commentsBtn.setAttribute("aria-expanded", String(expandedComments.has(post.id)));
            commentsBtn.addEventListener("click", () => {
                if (expandedComments.has(post.id)) {
                    expandedComments.delete(post.id);
                } else {
                    expandedComments.add(post.id);
                }
                renderPosts(posts);
            });

            actions.append(like, commentsBtn);

            if (post.can_edit) {
                const editBtn = create("button", "post-action", "Edit");
                editBtn.type = "button";
                editBtn.addEventListener("click", async () => {
                    const updated = window.prompt("Edit your story (max 600 characters):", post.text);
                    if (updated === null) return;
                    try {
                        await api.updatePost(post.id, updated);
                        showMessage("Post updated.");
                        await loadAndRenderPosts();
                    } catch (err) {
                        showMessage(err.message);
                    }
                });
                actions.append(editBtn);
            }

            if (post.can_delete) {
                const deleteBtn = create("button", "post-action delete-action", "Delete");
                deleteBtn.type = "button";
                deleteBtn.addEventListener("click", async () => {
                    if (!window.confirm("Delete this post and its comments?")) return;
                    try {
                        await api.deletePost(post.id);
                        expandedComments.delete(post.id);
                        showMessage("Post deleted.");
                        await refreshUser();
                        await loadAndRenderPosts();
                    } catch (err) {
                        showMessage(err.message);
                    }
                });
                actions.append(deleteBtn);
            }

            card.append(actions);

            if (expandedComments.has(post.id)) {
                const commentsSection = create("section", "comments");
                post.comments.forEach((comment) => {
                    const item = create("div", "comment");
                    const row = create("div", "comment-header");
                    row.append(create("strong", "", comment.author_name));
                    if (comment.can_delete) {
                        const delC = create("button", "comment-delete", "Delete");
                        delC.type = "button";
                        delC.addEventListener("click", async () => {
                            try {
                                await api.deleteComment(post.id, comment.id);
                                showMessage("Comment deleted.");
                                await loadAndRenderPosts();
                            } catch (err) {
                                showMessage(err.message);
                            }
                        });
                        row.append(delC);
                    }
                    item.append(row, create("p", "", comment.text));
                    commentsSection.append(item);
                });

                const form = create("form", "comment-form");
                const input = create("input");
                input.type = "text";
                input.maxLength = 240;
                input.required = true;
                input.placeholder = currentUser
                    ? "Add a thoughtful comment…"
                    : "Log in to add a comment";
                input.disabled = !currentUser;
                const send = create("button", "button", "Send");
                send.type = "submit";
                send.disabled = !currentUser;
                form.append(input, send);

                form.addEventListener("submit", async (event) => {
                    event.preventDefault();
                    if (!currentUser) {
                        showMessage("Please log in to comment.");
                        return;
                    }
                    try {
                        await api.addComment(post.id, input.value);
                        showMessage("Comment added.");
                        await loadAndRenderPosts();
                    } catch (err) {
                        showMessage(err.message);
                    }
                });

                commentsSection.append(form);
                card.append(commentsSection);
            }

            list.append(card);
        });
    }

    async function refreshUser() {
        if (!api.getToken()) {
            currentUser = null;
            updateNavForAuth();
            return;
        }
        try {
            currentUser = await api.me();
        } catch (err) {
            api.clearToken();
            currentUser = null;
        }
        updateNavForAuth();
        updateProfileUI();
    }

    async function loadAndRenderPosts() {
        const list = select("#post-list");
        if (!list) return;
        try {
            const posts = await api.listPosts(page === "profile");
            renderPosts(posts);
        } catch (err) {
            list.replaceChildren();
            const card = create("section", "card empty-state");
            card.append(create("p", "", "Could not load posts: " + err.message));
            list.append(card);
        }
    }

    function wireComposer() {
        const composerNotice = select("#composer-auth-notice");
        const postForm = select("#post-form");
        if (!postForm) return;

        if (!currentUser) {
            if (composerNotice) {
                composerNotice.style.display = "block";
            }
            select("#post-text").disabled = true;
            postForm.querySelector('button[type="submit"]').disabled = true;
        } else {
            if (composerNotice) {
                composerNotice.style.display = "none";
            }
            select("#post-text").disabled = false;
            postForm.querySelector('button[type="submit"]').disabled = false;
        }

        postForm.addEventListener("submit", async (event) => {
            event.preventDefault();
            if (!currentUser) {
                showMessage("Please log in to share a story.");
                return;
            }
            try {
                await api.createPost(select("#post-text").value);
                postForm.reset();
                showMessage("Your story was shared.");
                await loadAndRenderPosts();
            } catch (err) {
                showMessage(err.message);
            }
        });
    }

    function wireProfilePage() {
        if (page !== "profile") return;
        const guard = select("#profile-auth-guard");
        const content = select("#profile-content");

        if (!currentUser) {
            if (guard) guard.style.display = "block";
            if (content) content.style.display = "none";
            return;
        }
        if (guard) guard.style.display = "none";
        if (content) content.style.display = "block";

        const form = select("#profile-form");
        if (form) {
            form.addEventListener("submit", async (event) => {
                event.preventDefault();
                try {
                    currentUser = await api.updateProfile(
                        select("#display-name").value,
                        select("#bio").value
                    );
                    updateNavForAuth();
                    updateProfileUI();
                    await loadAndRenderPosts();
                    showMessage("Profile updated.");
                } catch (err) {
                    showMessage(err.message);
                }
            });
        }
    }

    function wirePasswordToggle() {
        const toggle = select("#toggle-password");
        if (!toggle) return;
        toggle.addEventListener("click", (event) => {
            const password = select("#password");
            const show = password.type === "password";
            password.type = show ? "text" : "password";
            event.currentTarget.textContent = show ? "Hide" : "Show";
            event.currentTarget.setAttribute("aria-pressed", String(show));
        });
    }

    function wireLoginForm() {
        const form = select("#login-form");
        if (!form) return;
        form.addEventListener("submit", async (event) => {
            event.preventDefault();
            const errorEl = select("#form-error");
            errorEl.textContent = "";
            try {
                const res = await api.login(select("#email").value, select("#password").value);
                api.setToken(res.access_token);
                window.location.href = "../index.html";
            } catch (err) {
                errorEl.textContent = err.message;
            }
        });
    }

    function wireSignupForm() {
        const form = select("#signup-form");
        if (!form) return;
        form.addEventListener("submit", async (event) => {
            event.preventDefault();
            const errorEl = select("#form-error");
            errorEl.textContent = "";

            if (select("#password").value !== select("#confirm-password").value) {
                errorEl.textContent = "The passwords do not match.";
                return;
            }

            try {
                const res = await api.register(
                    select("#display-name").value,
                    select("#email").value,
                    select("#password").value
                );
                api.setToken(res.access_token);
                window.location.href = "../index.html";
            } catch (err) {
                errorEl.textContent = err.message;
            }
        });
    }

    async function init() {
        wirePasswordToggle();
        wireLoginForm();
        wireSignupForm();
        await refreshUser();
        wireComposer();
        wireProfilePage();
        if (page === "feed" || (page === "profile" && currentUser)) {
            await loadAndRenderPosts();
        }
    }

    init();
})();
