import { apiFetch, escapeHTML, isLoggedIn, navigate, state, toast } from "./api.js";
import { loadPostList } from "./feed.js";

export async function renderProfile(id) {
  const app = document.querySelector("#app");
  app.innerHTML = `<div class="skeleton"></div>`;
  const data = await apiFetch(`/api/users/${id}`);
  const user = data.user;
  app.innerHTML = `
    <section class="profile-header">
      <img class="avatar large" src="${user.avatar_url}" alt="">
      <div class="stack">
        <div class="row between">
          <div><h1>${escapeHTML(user.display_name)}</h1><p class="muted">@${escapeHTML(user.username)}</p></div>
          ${user.is_self ? `<button class="primary-btn" data-edit-profile>Settings</button>` : isLoggedIn() ? `<button class="primary-btn" data-follow="${user.id}">${user.is_following ? "Following" : "Follow"}</button>` : ""}
        </div>
        <p>${escapeHTML(user.bio || "")}</p>
        <p class="muted">${[user.location, user.website].filter(Boolean).map(escapeHTML).join(" | ")}</p>
        <div class="stats">
          <a class="stat" href="/users/${user.id}"><strong>${user.stats.posts}</strong><span class="muted">Posts</span></a>
          <a class="stat" href="/users/${user.id}/followers"><strong>${user.stats.followers}</strong><span class="muted">Followers</span></a>
          <a class="stat" href="/users/${user.id}/following"><strong>${user.stats.following}</strong><span class="muted">Following</span></a>
        </div>
      </div>
    </section>
    <div class="post-list" id="postList"><div class="skeleton"></div></div>
    <button class="ghost-btn hidden" id="loadMore">Load more</button>`;
  await loadPostList(`/api/users/${id}/posts`, "No posts yet");
}

export async function renderFollowList(id, kind) {
  const data = await apiFetch(`/api/users/${id}/${kind}`);
  document.querySelector("#app").innerHTML = `
    <section class="stack">
      <h1>${kind === "followers" ? "Followers" : "Following"}</h1>
      <div class="panel stack">
        ${data.users.map(user => `
          <div class="user-row">
            <img class="avatar" src="${user.avatar_url}" alt="">
            <a style="flex:1" href="/users/${user.id}"><strong>${escapeHTML(user.display_name)}</strong><br><span class="muted">@${escapeHTML(user.username)}</span></a>
            ${!user.is_self && isLoggedIn() ? `<button class="action-btn" data-follow="${user.id}">${user.is_following ? "Following" : "Follow"}</button>` : ""}
          </div>`).join("") || `<div class="empty">Nothing to show yet</div>`}
      </div>
    </section>`;
}

export async function renderSettings() {
  if (!isLoggedIn()) return navigate("/login");
  const user = state.user;
  document.querySelector("#app").innerHTML = profileForm(user);
}

export function profileForm(user) {
  return `
    <form class="settings-card stack" id="profileForm" enctype="multipart/form-data">
      <div class="row between">
        <div>
          <h1>Account settings</h1>
          <p class="muted">Update your public profile and login credentials.</p>
        </div>
        <a class="ghost-btn" href="/users/${user.id}">View my profile</a>
      </div>
      <section class="settings-section">
        <h2>Public profile</h2>
        <input class="field" name="display_name" value="${escapeHTML(user.display_name || "")}" maxlength="80" placeholder="Display name">
        <textarea class="field" name="bio" maxlength="160" placeholder="Bio">${escapeHTML(user.bio || "")}</textarea>
        <input class="field" name="location" value="${escapeHTML(user.location || "")}" maxlength="80" placeholder="Location">
        <input class="field" name="website" value="${escapeHTML(user.website || "")}" placeholder="https://example.com">
        <input class="field" type="file" name="avatar" accept="image/jpeg,image/png,image/webp">
      </section>
      <section class="settings-section">
        <h2>Login credentials</h2>
        <input class="field" name="username" value="${escapeHTML(user.username || "")}" maxlength="40" placeholder="Username">
        <input class="field" type="email" name="email" value="${escapeHTML(user.email || "")}" placeholder="Email">
        <input class="field" type="password" name="current_password" autocomplete="current-password" placeholder="Current password required for password changes">
        <input class="field" type="password" name="new_password" autocomplete="new-password" placeholder="New password">
        <input class="field" type="password" name="confirm_password" autocomplete="new-password" placeholder="Confirm new password">
      </section>
      <button class="primary-btn" type="submit">Save changes</button>
    </form>`;
}

export async function saveProfile(form) {
  if (form.new_password.value && form.new_password.value !== form.confirm_password.value) {
    toast("New password and confirmation do not match", "error");
    return;
  }
  const payload = await apiFetch(`/api/users/${state.user.id}`, { method: "PUT", body: new FormData(form) });
  state.user = payload.user;
  localStorage.setItem("currentUser", JSON.stringify(payload.user));
  toast("Account settings saved");
  navigate(`/users/${payload.user.id}`);
}
