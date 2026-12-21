(function() {
    "use strict";

    //  Auth forms: inline "required" errors; no request while a field is empty
    function setError(form, input, msg) {
        var el = form.querySelector('[data-error-for="' + input.name + '"]');
        if (!el) return;
        el.textContent = msg;
        el.hidden = !msg;
        if (msg) input.setAttribute("aria-invalid", "true");
        else input.removeAttribute("aria-invalid");
        var control = input.closest(".control");
        if (control) control.classList.toggle("invalid", !!msg);
    }

    document.addEventListener("submit", function(e) {
        var form = e.target;
        if (!form.matches("form[data-validate]")) return;
        var firstBad = null;
        form.querySelectorAll("[required]").forEach(function(input) {
            var empty = input.value.trim() === "";
            if (empty) setError(form, input, "This field is required.");
            if (empty && !firstBad) firstBad = input;
        });
        if (firstBad) {
            e.preventDefault();
            firstBad.focus();
        }
    });

    document.addEventListener("input", function(e) {
        var form = e.target.form;
        if (form && form.matches("form[data-validate]") && e.target.value.trim() !== "") {
            setError(form, e.target, "");
        }
    });

    //  Clicks: show/hide password, close dialog
    document.addEventListener("click", function(e) {
        var eye = e.target.closest("[data-toggle-password]");
        if (eye) {
            var input = document.getElementById(eye.getAttribute("data-toggle-password"));
            if (!input) return;
            var show = input.type === "password";
            input.type = show ? "text" : "password";
            eye.setAttribute("aria-label", show ? "Hide password" : "Show password");
            eye.setAttribute("aria-pressed", String(show));
            return;
        }

        var closer = e.target.closest("[data-close-dialog]");
        if (closer) closer.closest("dialog").close();
    });

    //  After HTMX swaps
    document.addEventListener("htmx:afterSwap", function(e) {
        var target = e.detail.target;

        // Delete-confirm modal
        if (target.id === "modal") {
            var dialog = target.querySelector("dialog");
            if (!dialog) return;
            dialog.addEventListener("close", function() {
                var modal = document.getElementById("modal");
                if (modal) modal.innerHTML = "";
            });
            dialog.addEventListener("click", function(ev) {
                if (ev.target === dialog) dialog.close(); // backdrop click
            });
            dialog.showModal(); // focuses Cancel (autofocus): the safe default
            return;
        }

        // A list was created: put the cursor back in the "Name a new list" box
        if (target.id === "lists") {
            var input = document.getElementById("new-list-name");
            if (input) input.focus();
        }
    });

    //  After adding an item: clear + refocus the input
    document.addEventListener("itemAdded", function() {
        var f = document.getElementById("add-item-form");
        if (!f) return;
        f.reset();
        f.querySelector("input[name=name]").focus();
    });

    //  Session expired mid-HTMX request: go to the login page
    document.addEventListener("htmx:beforeSwap", function(e) {
        var url = (e.detail.xhr && e.detail.xhr.responseURL) || "";
        if (url.indexOf("/login/") !== -1) {
            e.detail.shouldSwap = false;
            window.location.href = url;
        }
    });

    //  Network / server errors
    function showToast(msg) {
        var box = document.querySelector(".messages");
        if (!box) {
            box = document.createElement("div");
            box.className = "messages";
            box.setAttribute("role", "status");
            var main = document.querySelector("main") || document.querySelector(".auth-box");
            if (!main) return;
            main.prepend(box);
        }
        var b = document.createElement("div");
        b.className = "banner banner-error";
        b.textContent = msg;
        box.appendChild(b);
        setTimeout(function() { b.remove(); }, 5000);
    }

    document.addEventListener("htmx:responseError", function() {
        showToast("Something went wrong. Please try again.");
    });
    document.addEventListener("htmx:sendError", function() {
        showToast("Can't reach the server. Check your connection.");
    });
})();
