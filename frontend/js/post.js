import { apiFetch, escapeHTML, isLoggedIn, navigate, relativeTime, toast } from "./api.js";
import { postCard } from "./feed.js";

function commentHTML(comment, reply = false) {
  return `
    <div class="comment-card ${reply ? "reply" : ""}" id="comment-${comment.id}">
      <div class="row between">
        <a class="row" href="/users/${comment.author.id}">
          <img class="avatar" src="${comment.author.avatar_url}" alt="">
          <span><strong>${escapeHTML(comment.author.display_name)}</strong> <span class="muted">${relativeTime(comment.created_at)}</span></span>
        </a>
        ${comment.can_delete ? `<button class="action-btn" data-delete-comment="${comment.id}">Delete</button>` : ""}
      </div>
      <p>${escapeHTML(comment.body)}</p>
      ${!reply && isLoggedIn() ? `<button class="ghost-btn" data-reply-to="${comment.id}">Reply</button>` : ""}
      <div>${(comment.replies || []).map(item => commentHTML(item, true)).join("")}</div>
    </div>`;
}

export async function renderPostDetail(id) {
  const app = document.querySelector("#app");
  app.innerHTML = `<div class="skeleton"></div>`;
  const data = await apiFetch(`/api/posts/${id}`);
  app.innerHTML = `
    <div class="post-list">${postCard(data.post)}</div>
    ${isLoggedIn() ? `
      <form class="composer stack" id="commentForm" data-post="${id}">
        <textarea class="field" name="body" maxlength="300" placeholder="Add a comment"></textarea>
        <button class="primary-btn" type="submit">Comment</button>
      </form>` : `<div class="empty"><a class="primary-btn" href="/login">Login to comment</a></div>`}
    <section class="comment-thread" id="comments"><div class="skeleton"></div></section>
    <button class="ghost-btn hidden" id="loadMoreComments">Load more comments</button>`;
  await loadComments(id);
}

export async function loadComments(postId) {
  const target = document.querySelector("#comments");
  const data = await apiFetch(`/api/posts/${postId}/comments`);
  target.innerHTML = data.comments.map(comment => commentHTML(comment)).join("") || `<div class="empty">No comments yet</div>`;
}

export async function createComment(form) {
  if (!isLoggedIn()) return navigate("/login");
  const payload = {
    post_id: form.dataset.post,
    body: form.body.value,
    parent_id: form.dataset.parent || null,
  };
  const data = await apiFetch("/api/comments", { method: "POST", body: JSON.stringify(payload) });
  if (payload.parent_id) {
    document.querySelector(`#comment-${payload.parent_id}`).insertAdjacentHTML("beforeend", commentHTML(data.comment, true));
    document.querySelector("#modalRoot").innerHTML = "";
  } else {
    document.querySelector("#comments").insertAdjacentHTML("beforeend", commentHTML(data.comment));
    form.reset();
  }
  document.querySelector(`[data-comment-count="${payload.post_id}"]`).textContent = data.comment_count;
  toast("Comment posted");
}

export function openReply(parentId, postId) {
  document.querySelector("#modalRoot").innerHTML = `
    <div class="modal-backdrop" data-close-modal>
      <form class="modal stack" id="replyForm" data-post="${postId}" data-parent="${parentId}">
        <h2>Reply</h2>
        <textarea class="field" name="body" maxlength="300"></textarea>
        <button class="primary-btn" type="submit">Reply</button>
      </form>
    </div>`;
}

export async function deleteComment(id) {
  const data = await apiFetch(`/api/comments/${id}`, { method: "DELETE" });
  const node = document.querySelector(`#comment-${id}`);
  const postId = document.querySelector("#commentForm")?.dataset.post;
  node?.remove();
  if (postId) document.querySelector(`[data-comment-count="${postId}"]`).textContent = data.comment_count;
  toast("Comment deleted");
}
