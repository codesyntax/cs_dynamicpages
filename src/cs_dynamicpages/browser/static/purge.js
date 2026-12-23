(function () {
  "use strict";

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initPurge);
  } else {
    initPurge();
  }

  function initPurge() {
    if (
      !document.body.classList.contains("template-dynamic-view") ||
      !document.body.classList.contains("can_edit")
    ) {
      return;
    }

    const purgeBtn = document.getElementById("purge-content");
    const successMsg = document.getElementById("purge-success-message");

    if (!purgeBtn) {
      return;
    }

    purgeBtn.addEventListener("click", async () => {
      const url = purgeBtn.dataset.url;
      const successMessage = successMsg
        ? successMsg.textContent.trim()
        : "Purged successfully.";

      purgeBtn.disabled = true;
      try {
        const response = await fetch(url, {
          method: "POST",
          headers: {
            Accept: "application/json",
            "Content-Type": "application/json",
            "X-CSRF-TOKEN":
              document.querySelector('input[name="_authenticator"]')?.value || "",
          },
          credentials: "same-origin",
        });

        if (response.ok) {
          showPurgeToast(successMessage);
        }
      } catch (error) {
        console.error("Purge failed:", error);
      } finally {
        purgeBtn.disabled = false;
      }
    });

    function showPurgeToast(message) {
      const toastEl = document.getElementById("liveToast");
      if (toastEl && typeof bootstrap !== "undefined") {
        const toastBody = toastEl.querySelector(".toast-body");
        if (toastBody) {
          toastBody.textContent = message;
        }
        bootstrap.Toast.getOrCreateInstance(toastEl).show();
        return;
      }
      sessionStorage.setItem("toast-message", message);
    }
  }
})();
