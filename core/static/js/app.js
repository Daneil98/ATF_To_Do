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

    //  New list inline form 
    function newListForm() { return document.getElementById("new-list-form"); }

    function openNewList() {
        var f = newListForm();
        if (!f) return;
        f.hidden = false;
        f.querySelector("input[name=name]").focus();
    }

    function closeNewList() {
        var f = newListForm();
        if (!f) return;
        var input = f.querySelector("input[name=name]");
        input.value = "";
        input.removeAttribute("aria-invalid");
        f.querySelectorAll(".field-error").forEach(function(el) { el.remove(); });
        f.hidden = true;
    }

    //  Clicks: menus, new list, dialog 
    document.addEventListener("click", function(e) {
        // Close open ⋯ menus on outside click or after picking an item.
        document.querySelectorAll("details.menu[open]").forEach(function(menu) {
            if (!menu.contains(e.target) || e.target.closest(".menu-item")) menu.removeAttribute("open");
        });

        if (e.target.closest("[data-open-new-list]")) return openNewList();
        if (e.target.closest("[data-close-new-list]")) return closeNewList();

        var closer = e.target.closest("[data-close-dialog]");
        if (closer) closer.closest("dialog").close();
    });

    document.addEventListener("keydown", function(e) {
        if (e.key !== "Escape") return;
        if (e.target.closest && e.target.closest("#new-list-form")) closeNewList();
        document.querySelectorAll("details.menu[open]").forEach(function(menu) {
            menu.removeAttribute("open");
            menu.querySelector("summary").focus();
        });
    });

    //  Delete-confirm modal 
    document.addEventListener("htmx:afterSwap", function(e) {
        if (e.detail.target.id !== "modal") return;
        var dialog = e.detail.target.querySelector("dialog");
        if (!dialog) return;
        dialog.addEventListener("close", function() {
            var modal = document.getElementById("modal");
            if (modal) modal.innerHTML = "";
        });
        dialog.addEventListener("click", function(ev) {
            if (ev.target === dialog) dialog.close(); // backdrop click
        });
        dialog.showModal(); // focuses Cancel (autofocus): the safe default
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
            document.querySelector("main").prepend(box);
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