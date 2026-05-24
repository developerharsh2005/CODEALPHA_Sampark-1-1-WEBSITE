import { apiFetch, escapeHTML, isLoggedIn, navigate, relativeTime, state, toast } from "./api.js";

export function renderShell(title, subtitle = "") {
  document.querySelector("#app").innerHTML = `
    <section class="stack">
      <header class="row between">
        <div><h1>${escapeHTML(title)}</h1>${subtitle ? `<p class="muted">${escapeHTML(subtitle)}</p>` : ""}</div>
      </header>
      <div id="composerMount"></div>
      <div class="post-list" id="postList"><div class="skeleton"></div><div class="skeleton"></div></div>
      <button class="ghost-btn hidden" id="loadMore">Load more</button>
    </section>`;
}

export function renderComposer() {
  if (!isLoggedIn()) return "";
  return `
    <form class="composer stack" id="postComposer">
      <textarea class="field" name="content" maxlength="500" placeholder="Share something"></textarea>
      <div class="row between">
        <input class="field" type="file" name="image" accept="image/jpeg,image/png,image/webp">
        <button class="primary-btn" type="submit">Post</button>
      </div>
    </form>`;
}

export function linkify(text) {
  return escapeHTML(text).replace(/#([A-Za-z0-9_]{1,50})/g, `<a class="hashtag" href="/hashtag/$1">#$1</a>`);
}

export function postCard(post) {
  const own = post.can_edit ? `
    <div class="dropdown">
      <button class="icon-btn" data-menu="${post.id}" aria-label="Post menu">...</button>
      <div class="dropdown-menu hidden" id="menu-${post.id}">
        <button data-edit-post="${post.id}">Edit</button>
        <button data-delete-post="${post.id}">Delete</button>
      </div>
    </div>` : "";
  const follow = !post.author.is_self && isLoggedIn()
    ? `<button class="action-btn" data-follow="${post.author.id}">${post.author.is_following ? "Following" : "Follow"}</button>`
    : "";
  return `
    <article class="post-card" id="post-${post.id}">
      <header class="row between">
        <a class="row" href="/users/${post.author.id}">
          <img class="avatar" src="${post.author.avatar_url}" alt="">
          <span><strong>${escapeHTML(post.author.display_name)}</strong><br><span class="muted">@${escapeHTML(post.author.username)} · ${relativeTime(post.created_at)}</span></span>
        </a>
        <div class="row">${follow}${own}</div>
      </header>
      <p class="post-body">${linkify(post.content)}</p>
      ${post.image_url ? `<img class="post-media" loading="lazy" data-lightbox src="${post.image_url}" alt="">` : ""}
      <footer class="post-actions">
        <button class="action-btn ${post.liked_by_me ? "liked" : ""}" data-like="${post.id}" data-liked="${post.liked_by_me}">♥ <span data-like-count="${post.id}" title="${escapeHTML(post.liked_by_text)}">${post.like_count}</span></button>
        <a class="action-btn" href="/posts/${post.id}">💬 <span data-comment-count="${post.id}">${post.comment_count}</span></a>
        <button class="action-btn" data-share="${post.id}">Copy link</button>
      </footer>
    </article>`;
}

export async function loadPostList(endpoint, emptyText = "No posts yet") {
  const list = document.querySelector("#postList");
  const loadMore = document.querySelector("#loadMore");
  let cursor = "";
  async function load(reset = false) {
    if (reset) cursor = "";
    const data = await apiFetch(endpoint + (cursor ? `${endpoint.includes("?") ? "&" : "?"}cursor=${encodeURIComponent(cursor)}` : ""));
    if (reset) list.innerHTML = "";
    list.innerHTML += data.posts.map(postCard).join("");
    if (!data.posts.length && !list.querySelector(".post-card")) list.innerHTML = `<div class="empty">${emptyText}</div>`;
    cursor = data.next_cursor || "";
    loadMore.classList.toggle("hidden", !data.has_more);
  }
  loadMore.onclick = () => load(false).catch((error) => toast(error.message, "error"));
  await load(true);
}

export async function createPost(form) {
  const data = new FormData(form);
  const payload = await apiFetch("/api/posts", { method: "POST", body: data });
  document.querySelector("#postList").insertAdjacentHTML("afterbegin", postCard(payload.post));
  form.reset();
  toast("Post created");
}

export async function renderFeed(kind, tag = "") {
  renderShell(kind === "feed" ? "Home" : tag ? `#${tag}` : "Explore", kind === "feed" ? "Posts from you and people you follow" : "Newest public posts");
  document.querySelector("#composerMount").innerHTML = kind === "feed" ? renderComposer() : "";
  const endpoint = kind === "feed" ? "/api/posts/feed" : tag ? `/api/hashtags/${encodeURIComponent(tag)}/posts` : "/api/posts/explore";
  await loadPostList(endpoint, kind === "feed" ? "Not following anyone yet" : "No posts yet");
}

export async function renderSidebar() {
  const sidebar = document.querySelector("#sidebar");
  if (!isLoggedIn()) {
    sidebar.innerHTML = `<div class="panel"><strong>Join Sampark 1-1</strong><p class="muted">Sign in to post updates, follow people, like stories, and join the conversation.</p><a class="primary-btn" href="/login">Login</a></div>`;
    return;
  }
  try {
    const data = await apiFetch("/api/users/suggestions");
    sidebar.innerHTML = `<div class="panel stack"><strong>Suggested users</strong>${data.users.map(user => `
      <div class="suggestion">
        <img class="avatar" src="${user.avatar_url}" alt="">
        <a href="/users/${user.id}" style="flex:1"><strong>${escapeHTML(user.display_name)}</strong><br><span class="muted">@${escapeHTML(user.username)}</span></a>
        <button class="action-btn" data-follow="${user.id}">Follow</button>
      </div>`).join("") || `<p class="muted">No suggestions right now.</p>`}</div>`;
  } catch (_error) {
    sidebar.innerHTML = "";
  }
}

export async function toggleLike(button) {
  if (!isLoggedIn()) return navigate("/login");
  const id = button.dataset.like;
  const liked = button.dataset.liked === "true";
  const count = button.querySelector(`[data-like-count="${id}"]`);
  button.dataset.liked = String(!liked);
  button.classList.toggle("liked", !liked);
  if (!liked) button.classList.add("pulse");
  count.textContent = String(Math.max(0, Number(count.textContent) + (liked ? -1 : 1)));
  try {
    const data = await apiFetch(`/api/posts/${id}/like`, { method: liked ? "DELETE" : "POST" });
    count.textContent = data.post.like_count;
    count.title = data.post.liked_by_text;
  } catch (error) {
    button.dataset.liked = String(liked);
    button.classList.toggle("liked", liked);
    count.textContent = String(Math.max(0, Number(count.textContent) + (liked ? 1 : -1)));
    toast(error.message, "error");
  } finally {
    setTimeout(() => button.classList.remove("pulse"), 330);
  }
}

export async function toggleFollow(button) {
  if (!isLoggedIn()) return navigate("/login");
  const id = button.dataset.follow;
  const following = button.textContent.trim() === "Following";
  button.textContent = following ? "Follow" : "Following";
  try {
    await apiFetch(`/api/users/${id}/follow`, { method: following ? "DELETE" : "POST" });
    toast(following ? "Unfollowed" : "Following");
  } catch (error) {
    button.textContent = following ? "Following" : "Follow";
    toast(error.message, "error");
  }
}

export async function deletePost(id) {
  await apiFetch(`/api/posts/${id}`, { method: "DELETE" });
  document.querySelector(`#post-${id}`)?.remove();
  toast("Post deleted");
}

export function openEditPost(id) {
  const card = document.querySelector(`#post-${id}`);
  const content = card.querySelector(".post-body").textContent;
  document.querySelector("#modalRoot").innerHTML = `
    <div class="modal-backdrop" data-close-modal>
      <form class="modal stack" id="editPostForm" data-id="${id}">
        <h2>Edit post</h2>
        <textarea class="field" name="content" maxlength="500">${escapeHTML(content)}</textarea>
        <button class="primary-btn" type="submit">Save</button>
      </form>
    </div>`;
}

export async function savePost(form) {
  const id = form.dataset.id;
  const payload = await apiFetch(`/api/posts/${id}`, { method: "PUT", body: JSON.stringify({ content: form.content.value }) });
  document.querySelector(`#post-${id}`).outerHTML = postCard(payload.post);
  document.querySelector("#modalRoot").innerHTML = "";
  toast("Post updated");
}
