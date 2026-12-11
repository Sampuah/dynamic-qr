function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function showBanner(element, message, isError = false) {
  if (!element) return;
  element.textContent = message;
  element.classList.remove(
    "hidden",
    "bg-red-50",
    "text-red-700",
    "border-red-200",
    "bg-emerald-50",
    "text-emerald-700",
    "border-emerald-200",
  );
  if (isError) {
    element.classList.add("bg-red-50", "text-red-700", "border-red-200");
  } else {
    element.classList.add(
      "bg-emerald-50",
      "text-emerald-700",
      "border-emerald-200",
    );
  }
}

function initAuthPage() {
  const loginForm = document.getElementById("login-form");
  const registerForm = document.getElementById("register-form");
  const tabLogin = document.getElementById("tab-login");
  const tabRegister = document.getElementById("tab-register");
  const alertBox = document.getElementById("auth-alert");

  if (!loginForm || !registerForm) return;

  tabLogin?.addEventListener("click", () => {
    loginForm.classList.remove("hidden");
    registerForm.classList.add("hidden");
    tabLogin.classList.add("bg-white", "text-slate-900", "shadow-xs");
    tabRegister?.classList.remove("bg-white", "text-slate-900", "shadow-xs");
    alertBox?.classList.add("hidden");
  });

  tabRegister?.addEventListener("click", () => {
    registerForm.classList.remove("hidden");
    loginForm.classList.add("hidden");
    tabRegister.classList.add("bg-white", "text-slate-900", "shadow-xs");
    tabLogin?.classList.remove("bg-white", "text-slate-900", "shadow-xs");
    alertBox?.classList.add("hidden");
  });

  loginForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const email = document.getElementById("login-email").value.trim();
    const password = document.getElementById("login-password").value;

    const res = await fetch("/api/auth/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email, password }),
    });
    const data = await res.json();
    if (!res.ok) {
      showBanner(alertBox, data.detail || "Gagal masuk.", true);
      return;
    }
    window.location.href = "/dashboard";
  });

  registerForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const email = document.getElementById("register-email").value.trim();
    const password = document.getElementById("register-password").value;

    const regRes = await fetch("/api/auth/register", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email, password }),
    });
    const regData = await regRes.json();
    if (!regRes.ok) {
      showBanner(alertBox, regData.detail || "Gagal mendaftar.", true);
      return;
    }

    const loginRes = await fetch("/api/auth/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email, password }),
    });
    if (loginRes.ok) {
      window.location.href = "/dashboard";
    }
  });
}

function initDashboardPage() {
  const qrList = document.getElementById("qr-list");
  const createForm = document.getElementById("create-qr-form");
  const toast = document.getElementById("dashboard-toast");
  const totalBadge = document.getElementById("qr-total-badge");
  const logoutBtn = document.getElementById("logout-btn");

  if (!qrList || !createForm) return;
  const baseUrl = qrList.dataset.baseUrl || window.location.origin;

  function renderCards(items) {
    if (totalBadge) {
      totalBadge.textContent = `${items.length} QR terdaftar`;
    }
    if (items.length === 0) {
      qrList.innerHTML =
        '<div class="bg-white border border-dashed border-slate-300 rounded-xl p-8 text-center text-sm text-slate-500">Belum ada QR Code. Buat QR pertama Anda di form atas.</div>';
      return;
    }

    qrList.innerHTML = items
      .map((item) => {
        const shortUrl = `${baseUrl}/r/${encodeURIComponent(item.slug)}`;
        const statusBadge = item.is_active
          ? '<span class="inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium bg-emerald-100 text-emerald-800">Aktif</span>'
          : '<span class="inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium bg-amber-100 text-amber-800">Nonaktif</span>';
        const toggleLabel = item.is_active ? "Nonaktifkan" : "Aktifkan";

        return `
          <article class="bg-white border border-slate-200 rounded-xl p-4 shadow-xs space-y-3" data-slug="${escapeHtml(item.slug)}">
            <div class="flex flex-wrap items-start justify-between gap-2">
              <div>
                <div class="flex items-center gap-2">
                  <h3 class="font-semibold text-slate-900">${escapeHtml(item.title)}</h3>
                  ${statusBadge}
                  <span class="text-xs font-medium text-slate-600 bg-slate-100 px-2 py-0.5 rounded-full">
                    ${Number(item.scan_count)}x scan
                  </span>
                </div>
                <p class="text-xs text-slate-500 mt-1 font-mono">${escapeHtml(shortUrl)}</p>
              </div>
              <div class="flex items-center gap-2">
                <a
                  href="/api/qr/${encodeURIComponent(item.slug)}/image"
                  class="rounded-lg bg-slate-900 text-white px-3 py-1.5 text-xs font-medium hover:bg-slate-800"
                >
                  Download PNG
                </a>
                <button
                  type="button"
                  data-action="toggle"
                  data-next-active="${!item.is_active}"
                  class="rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-100"
                >
                  ${toggleLabel}
                </button>
                <button
                  type="button"
                  data-action="delete"
                  class="rounded-lg border border-red-200 text-red-600 px-2.5 py-1.5 text-xs font-medium hover:bg-red-50"
                >
                  Hapus
                </button>
              </div>
            </div>

            <div class="flex flex-col sm:flex-row gap-2 pt-2 border-t border-slate-100">
              <input
                type="url"
                data-role="target-input"
                value="${escapeHtml(item.target_url)}"
                class="flex-1 rounded-lg border border-slate-300 px-3 py-1.5 text-sm focus:border-slate-900 focus:outline-none"
              />
              <button
                type="button"
                data-action="update-url"
                class="rounded-lg bg-slate-100 text-slate-900 border border-slate-300 px-3 py-1.5 text-xs font-medium hover:bg-slate-200"
              >
                Simpan Link Baru
              </button>
            </div>
          </article>
        `;
      })
      .join("");
  }

  async function loadQRs() {
    const res = await fetch("/api/qr");
    if (res.status === 401) {
      window.location.href = "/";
      return;
    }
    const items = await res.json();
    renderCards(items);
  }

  createForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const titleInput = document.getElementById("qr-title");
    const urlInput = document.getElementById("qr-target-url");

    const res = await fetch("/api/qr", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        title: titleInput.value.trim(),
        target_url: urlInput.value.trim(),
      }),
    });
    const data = await res.json();
    if (!res.ok) {
      showBanner(
        toast,
        data.detail?.[0]?.msg || data.detail || "URL tidak valid.",
        true,
      );
      return;
    }

    titleInput.value = "";
    urlInput.value = "";
    showBanner(
      toast,
      `QR "${data.title}" berhasil dibuat. Silakan download PNG-nya.`,
    );
    await loadQRs();
  });

  qrList.addEventListener("click", async (event) => {
    const button = event.target.closest("button[data-action]");
    if (!button) return;

    const card = button.closest("article[data-slug]");
    const slug = card?.dataset.slug;
    if (!slug) return;

    const action = button.dataset.action;

    if (action === "update-url") {
      const input = card.querySelector('input[data-role="target-input"]');
      const res = await fetch(`/api/qr/${encodeURIComponent(slug)}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ target_url: input.value.trim() }),
      });
      const data = await res.json();
      if (!res.ok) {
        showBanner(
          toast,
          data.detail?.[0]?.msg || data.detail || "Gagal update link.",
          true,
        );
        return;
      }
      showBanner(
        toast,
        "Link tujuan berhasil diperbarui. Stiker lama otomatis mengarah ke link baru.",
      );
      await loadQRs();
    }

    if (action === "toggle") {
      const nextActive = button.dataset.nextActive === "true";
      const res = await fetch(`/api/qr/${encodeURIComponent(slug)}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ is_active: nextActive }),
      });
      if (res.ok) {
        showBanner(
          toast,
          nextActive ? "QR diaktifkan kembali." : "QR dinonaktifkan sementara.",
        );
        await loadQRs();
      }
    }

    if (action === "delete") {
      if (!window.confirm("Hapus QR ini secara permanen?")) return;
      const res = await fetch(`/api/qr/${encodeURIComponent(slug)}`, {
        method: "DELETE",
      });
      if (res.ok) {
        showBanner(toast, "QR berhasil dihapus.");
        await loadQRs();
      }
    }
  });

  logoutBtn?.addEventListener("click", async () => {
    await fetch("/api/auth/logout", { method: "POST" });
    window.location.href = "/";
  });

  loadQRs();
}

document.addEventListener("DOMContentLoaded", () => {
  initAuthPage();
  initDashboardPage();
});
