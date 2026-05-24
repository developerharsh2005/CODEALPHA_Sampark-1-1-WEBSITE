import { apiFetch, escapeHTML, relativeTime } from "./api.js";

export async function renderNotifications() {
  const data = await apiFetch("/api/notifications?mark_read=1");
  document.querySelector("#app").innerHTML = `
    <section class="stack">
      <div class="row between"><h1>Notifications</h1><button class="ghost-btn" id="readAll">Mark all as read</button></div>
      <div class="panel stack">
        ${data.notifications.map(item => `
          <a class="notification-row" href="${item.url}">
            <img class="avatar" src="${item.actor.avatar_url}" alt="">
            <span><strong>${escapeHTML(item.actor.display_name)}</strong> ${escapeHTML(item.action)}
            ${item.target_preview ? `<br><span class="muted">${escapeHTML(item.target_preview)}</span>` : ""}
            <br><span class="muted">${relativeTime(item.created_at)}</span></span>
          </a>`).join("") || `<div class="empty">No notifications yet</div>`}
      </div>
    </section>`;
}
