import { apiFetch, escapeHTML, isLoggedIn, navigate, state, toast } from "./api.js";
import { fillDemoLogin, handleAuthSubmit, logout, renderAuth, togglePassword, updatePasswordRules } from "./auth.js";
import { createPost, deletePost, openEditPost, renderFeed, renderSidebar, savePost, toggleFollow, toggleLike } from "./feed.js";
import { createComment, deleteComment, openReply, renderPostDetail } from "./post.js";
import { renderFollowList, renderProfile, renderSettings, saveProfile } from "./profile.js";
import { renderNotifications } from "./notifications.js";

function themeIconHTML() {
  const isDark = document.documentElement.dataset.theme === "dark";
  return isDark ? `
    <svg class="theme-icon" viewBox="0 0 24 24" aria-hidden="true">
      <path d="M12 3v2.2M12 18.8V21M4.7 4.7l1.6 1.6M17.7 17.7l1.6 1.6M3 12h2.2M18.8 12H21M4.7 19.3l1.6-1.6M17.7 6.3l1.6-1.6"/>
      <circle cx="12" cy="12" r="4.2"/>
    </svg>
  ` : `
    <svg class="theme-icon" viewBox="0 0 24 24" aria-hidden="true">
      <path d="M20.5 15.6A8.2 8.2 0 0 1 8.4 3.5 8.8 8.8 0 1 0 20.5 15.6Z"/>
    </svg>
  `;
}

function themeLabel() {
  return document.documentElement.dataset.theme === "dark" ? "Switch to light theme" : "Switch to dark theme";
}

function syncThemeButton() {
  const button = document.querySelector("#themeToggle");
  if (!button) return;
  button.innerHTML = themeIconHTML();
  button.setAttribute("aria-label", themeLabel());
  button.setAttribute("title", themeLabel());
}

function navHTML() {
  const active = location.pathname;
  const isAuthPage = active === "/login" || active === "/register";
  const badge = `<span class="badge hidden" id="unreadBadge">0</span>`;
  return `
    <div class="nav-inner">
      <a class="brand" href="/">Sampark 1-1</a>
      <div class="search-box">
        <input class="search-input" id="navSearch" placeholder="Search" autocomplete="off">
        <div class="search-results hidden" id="liveSearch"></div>
      </div>
      <div class="nav-links">
        ${isAuthPage ? `
          <a class="nav-link" href="/explore">Explore</a>
          <a class="nav-link ${active === "/about" ? "active" : ""}" href="/about">About</a>
          <a class="nav-link ${active === "/login" ? "active" : ""}" href="/login">Login</a>
          <a class="nav-link ${active === "/register" ? "active" : ""}" href="/register">Register</a>
        ` : `
          <a class="nav-link ${active === "/feed" ? "active" : ""}" href="/feed">Home</a>
          <a class="nav-link ${active === "/explore" ? "active" : ""}" href="/explore">Explore</a>
          <a class="nav-link ${active === "/about" ? "active" : ""}" href="/about">About</a>
          ${isLoggedIn() ? `
            <a class="nav-link ${active === `/users/${state.user.id}` ? "active" : ""}" href="/users/${state.user.id}">My Profile</a>
            <a class="nav-link ${active === "/settings" ? "active" : ""}" href="/settings">Settings</a>
            <a class="nav-link ${active === "/notifications" ? "active" : ""}" href="/notifications">Bell ${badge}</a>
            <button class="nav-link logout-link" type="button" data-logout>Logout</button>
          ` : `<a class="nav-link" href="/login">Login</a>`}
        `}
        <button class="icon-btn theme-toggle" id="themeToggle" aria-label="${themeLabel()}" title="${themeLabel()}">${themeIconHTML()}</button>
        ${isLoggedIn() && !isAuthPage ? `<div class="dropdown">
          <button class="icon-btn" data-menu="profile"><img class="avatar" src="${state.user.avatar_url}" alt=""></button>
          <div class="dropdown-menu hidden" id="menu-profile">
            <a href="/users/${state.user.id}">Profile</a>
            <a href="/settings">Settings</a>
            <button id="logoutButton">Logout</button>
          </div>
        </div>` : ""}
      </div>
    </div>`;
}

function bottomNavHTML() {
  if (location.pathname === "/login" || location.pathname === "/register") return "";
  if (!isLoggedIn()) return `<a href="/login">Login</a><a href="/register">Join</a><a href="/explore">Explore</a><a href="/about">About</a>`;
  const active = location.pathname;
  return `
    <a class="${active === "/feed" ? "active" : ""}" href="/feed">Home</a>
    <a class="${active === "/explore" ? "active" : ""}" href="/explore">Explore</a>
    <a class="${active === "/about" ? "active" : ""}" href="/about">About</a>
    <a class="${active === "/notifications" ? "active" : ""}" href="/notifications">Alerts</a>
    <a class="${active.startsWith("/users") ? "active" : ""}" href="/users/${state.user.id}">Profile</a>
    <button type="button" data-logout>Logout</button>`;
}

async function unreadCount() {
  if (!isLoggedIn()) return;
  try {
    const data = await apiFetch("/api/notifications");
    const badge = document.querySelector("#unreadBadge");
    if (badge && data.unread_count > 0) {
      badge.textContent = data.unread_count;
      badge.classList.remove("hidden");
    }
  } catch (_error) {}
}

function renderNav() {
  document.querySelector("#topNav").innerHTML = navHTML();
  document.querySelector("#bottomNav").innerHTML = bottomNavHTML();
  syncThemeButton();
  unreadCount();
}

async function route() {
  const path = location.pathname;
  const isAuthPage = path === "/login" || path === "/register";
  document.body.dataset.page = isAuthPage ? "auth" : "app";
  renderNav();
  if (isAuthPage) {
    document.querySelector("#sidebar").innerHTML = "";
  } else {
    renderSidebar();
  }
  try {
    if (path === "/") return navigate(isLoggedIn() ? "/feed" : "/login");
    if (path === "/login") return renderAuth("login");
    if (path === "/register") return renderAuth("register");
    if (path === "/feed") {
      if (!isLoggedIn()) return navigate("/login");
      return renderFeed("feed");
    }
    if (path === "/explore") return renderFeed("explore");
    if (path === "/about") return renderAbout();
    if (path.startsWith("/posts/")) return renderPostDetail(path.split("/")[2]);
    if (path.match(/^\/users\/\d+\/followers$/)) return renderFollowList(path.split("/")[2], "followers");
    if (path.match(/^\/users\/\d+\/following$/)) return renderFollowList(path.split("/")[2], "following");
    if (path.startsWith("/users/")) return renderProfile(path.split("/")[2]);
    if (path === "/notifications") {
      if (!isLoggedIn()) return navigate("/login");
      return renderNotifications();
    }
    if (path === "/settings") return renderSettings();
    if (path === "/search") return renderSearch();
    if (path.startsWith("/hashtag/")) return renderFeed("explore", decodeURIComponent(path.split("/")[2]));
    document.querySelector("#app").innerHTML = `<div class="empty">Page not found</div>`;
  } catch (error) {
    if (error.status === 401) navigate("/login");
    else {
      document.querySelector("#app").innerHTML = `<div class="empty">${escapeHTML(error.message)}</div>`;
      toast(error.message, "error");
    }
  }
}

function renderAbout() {
  document.querySelector("#app").innerHTML = `
    <section class="about-page">
      <div class="about-hero panel">
        <p class="eyebrow">About Sampark 1-1</p>
        <h1>Built for meaningful one-to-one connections.</h1>
        <p>
          Sampark 1-1 is a social platform designed for people who want a calmer, more personal way to stay connected. The name Sampark means connection, and the product is built around that idea: real profiles, thoughtful posts, simple conversations, and a feed that keeps people close without feeling noisy. Users can share updates, photos, ideas, local moments, and daily reflections while following people whose stories matter to them. Hashtags make discovery easy, comments keep discussion focused, and notifications help users respond at the right time. The platform is especially suited for students, creators, professionals, small communities, and families who want a clean digital space for genuine interaction. Instead of chasing endless scrolling, Sampark 1-1 encourages honest sharing, respectful replies, and stronger personal networks. Every feature, from profile editing to followers, likes, comments, search, and dark mode, is built to feel practical, friendly, and reliable. It is a modern social experience with an Indian heart and a simple promise: connect better, one person at a time.
        </p>
      </div>
      <article class="founder-card">
        <img class="founder-photo" src="/frontend/assets/founder-harsh.svg" alt="Founder portrait">
        <div class="founder-details">
          <p class="eyebrow">Founder</p>
          <h2>Harsh</h2>
          <p class="muted">Founder and Product Lead, Sampark 1-1</p>
          <div class="founder-links">
            <a href="tel:+917050242207">+91 70502 42207</a>
            <a href="mailto:harshb392pts@gmail.com">harshb392pts@gmail.com</a>
            <a href="https://www.linkedin.com/in/datawith-harsh" target="_blank" rel="noreferrer">linkedin.com/in/datawith-harsh</a>
          </div>
        </div>
      </article>
    </section>`;
}

async function renderSearch() {
  const q = new URLSearchParams(location.search).get("q") || "";
  document.querySelector("#app").innerHTML = `<section class="stack"><h1>Search</h1><form class="row" id="searchPageForm"><input class="field" name="q" value="${escapeHTML(q)}"><button class="primary-btn">Search</button></form><div id="searchResults"></div></section>`;
  if (!q) return;
  const data = await apiFetch(`/api/search?type=posts&q=${encodeURIComponent(q)}`);
  const { postCard } = await import("./feed.js");
  document.querySelector("#searchResults").innerHTML = `<div class="post-list">${data.posts.map(postCard).join("") || `<div class="empty">No results</div>`}</div>`;
}

let searchTimer;
document.addEventListener("input", (event) => {
  if (event.target.name === "password") updatePasswordRules(event.target);
  if (event.target.id === "navSearch") {
    clearTimeout(searchTimer);
    searchTimer = setTimeout(async () => {
      const q = event.target.value.trim();
      const box = document.querySelector("#liveSearch");
      if (q.length < 2) return box.classList.add("hidden");
      const data = await apiFetch(`/api/search?type=users&q=${encodeURIComponent(q)}`);
      box.innerHTML = data.users.map(user => `<a class="user-row" href="/users/${user.id}"><img class="avatar" src="${user.avatar_url}" alt=""><span><strong>${escapeHTML(user.display_name)}</strong><br><span class="muted">@${escapeHTML(user.username)}</span></span></a>`).join("") + `<a class="user-row" href="/search?q=${encodeURIComponent(q)}">Search posts for "${escapeHTML(q)}"</a>`;
      box.classList.remove("hidden");
    }, 300);
  }
});

document.addEventListener("submit", async (event) => {
  const form = event.target;
  if (["loginForm", "registerForm", "postComposer", "editPostForm", "commentForm", "replyForm", "profileForm", "searchPageForm"].includes(form.id)) event.preventDefault();
  try {
    if (form.id === "loginForm" || form.id === "registerForm") await handleAuthSubmit(form);
    if (form.id === "postComposer") await createPost(form);
    if (form.id === "editPostForm") await savePost(form);
    if (form.id === "commentForm" || form.id === "replyForm") await createComment(form);
    if (form.id === "profileForm") await saveProfile(form);
    if (form.id === "searchPageForm") navigate(`/search?q=${encodeURIComponent(form.q.value)}`);
  } catch (error) {
    toast(error.message, "error");
  }
});

document.addEventListener("click", async (event) => {
  const link = event.target.closest("a[href^='/']");
  if (link && !event.ctrlKey && !event.metaKey) {
    event.preventDefault();
    return navigate(link.getAttribute("href"));
  }
  const target = event.target;
  if (target.closest("[data-lightbox]")) {
    const src = target.closest("[data-lightbox]").src;
    document.querySelector("#modalRoot").innerHTML = `<div class="lightbox" data-close-modal><img src="${src}" alt=""></div>`;
  }
  if (target.dataset.closeModal !== undefined) document.querySelector("#modalRoot").innerHTML = "";
  if (target.id === "logoutButton" || target.dataset.logout !== undefined) return logout();
  if (target.dataset.togglePassword !== undefined) return togglePassword(target);
  if (target.dataset.demoLogin !== undefined) return fillDemoLogin(target);
  const themeButton = target.closest("#themeToggle");
  if (themeButton) {
    const next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
    document.documentElement.dataset.theme = next;
    localStorage.setItem("theme", next);
    syncThemeButton();
    document.body.classList.remove("theme-swapping");
    void document.body.offsetWidth;
    document.body.classList.add("theme-swapping");
  }
  if (target.dataset.menu) document.querySelector(`#menu-${target.dataset.menu}`)?.classList.toggle("hidden");
  if (target.closest("[data-like]")) return toggleLike(target.closest("[data-like]"));
  if (target.closest("[data-follow]")) return toggleFollow(target.closest("[data-follow]"));
  if (target.dataset.share) {
    await navigator.clipboard.writeText(`${location.origin}/posts/${target.dataset.share}`);
    return toast("Link copied");
  }
  if (target.dataset.deletePost) return deletePost(target.dataset.deletePost);
  if (target.dataset.editPost) return openEditPost(target.dataset.editPost);
  if (target.dataset.replyTo) return openReply(target.dataset.replyTo, document.querySelector("#commentForm").dataset.post);
  if (target.dataset.deleteComment) return deleteComment(target.dataset.deleteComment);
  if (target.dataset.editProfile !== undefined) return navigate("/settings");
  if (target.id === "readAll") {
    await apiFetch("/api/notifications/read-all", { method: "PATCH" });
    toast("Notifications marked read");
  }
});

document.addEventListener("keydown", (event) => {
  if (event.ctrlKey && event.key === "Enter" && event.target.closest("#commentForm, #replyForm")) {
    event.target.closest("form").requestSubmit();
  }
});

document.documentElement.dataset.theme = localStorage.getItem("theme") || "light";
window.addEventListener("popstate", route);
window.addEventListener("route", route);
route();
