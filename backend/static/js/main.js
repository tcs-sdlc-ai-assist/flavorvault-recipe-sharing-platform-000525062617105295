/**
 * FlavorVault — Main JavaScript
 *
 * Handles: mobile menu toggle, flash dismiss, dynamic ingredient/step rows,
 * star rating interaction, delete confirmation, user dropdown, and
 * auto-dismiss flash messages.
 */

document.addEventListener("DOMContentLoaded", function () {
  initMobileMenu();
  initFlashDismiss();
  initUserDropdown();
  initStarRating();
  initDeleteConfirmation();
  autoFlashDismiss();
});

/* --------------------------------------------------------------------------
   Mobile Menu Toggle
   -------------------------------------------------------------------------- */
function initMobileMenu() {
  var btn = document.getElementById("mobile-menu-btn");
  var menu = document.getElementById("mobile-menu");
  if (!btn || !menu) return;

  btn.addEventListener("click", function () {
    var isHidden = menu.classList.contains("hidden");
    if (isHidden) {
      menu.classList.remove("hidden");
      btn.setAttribute("aria-expanded", "true");
    } else {
      menu.classList.add("hidden");
      btn.setAttribute("aria-expanded", "false");
    }
  });
}

/* --------------------------------------------------------------------------
   Flash Message Dismiss
   -------------------------------------------------------------------------- */
function initFlashDismiss() {
  var dismissButtons = document.querySelectorAll(".flash-dismiss");
  dismissButtons.forEach(function (btn) {
    btn.addEventListener("click", function () {
      var flashEl = btn.closest("#flash-message");
      if (flashEl) {
        flashEl.style.opacity = "0";
        flashEl.style.transition = "opacity 0.3s ease-in-out";
        setTimeout(function () {
          flashEl.remove();
        }, 300);
      }
    });
  });
}

/* --------------------------------------------------------------------------
   Auto-dismiss Flash after 5 seconds
   -------------------------------------------------------------------------- */
function autoFlashDismiss() {
  var flashEl = document.getElementById("flash-message");
  if (!flashEl) return;

  setTimeout(function () {
    flashEl.style.opacity = "0";
    flashEl.style.transition = "opacity 0.3s ease-in-out";
    setTimeout(function () {
      flashEl.remove();
    }, 300);
  }, 5000);
}

/* --------------------------------------------------------------------------
   User Dropdown
   -------------------------------------------------------------------------- */
function initUserDropdown() {
  var btn = document.getElementById("user-dropdown-btn");
  var menu = document.getElementById("user-dropdown-menu");
  if (!btn || !menu) return;

  btn.addEventListener("click", function (e) {
    e.stopPropagation();
    menu.classList.toggle("hidden");
  });

  // Close dropdown when clicking outside
  document.addEventListener("click", function (e) {
    var wrapper = document.getElementById("user-dropdown-wrapper");
    if (wrapper && !wrapper.contains(e.target)) {
      menu.classList.add("hidden");
    }
  });
}

/* --------------------------------------------------------------------------
   Dynamic Ingredient Rows
   -------------------------------------------------------------------------- */
function addIngredient() {
  var container = document.getElementById("ingredients-container");
  if (!container) return;

  var row = document.createElement("div");
  row.className = "ingredient-row flex items-center gap-2 mb-2";
  row.innerHTML =
    '<input type="text" name="ingredients" placeholder="e.g. 2 cups flour" ' +
    'class="flex-1 rounded-md border border-neutral-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-primary-500">' +
    '<button type="button" onclick="removeIngredient(this)" ' +
    'class="text-red-500 hover:text-red-700 text-sm font-medium flex-shrink-0" ' +
    'aria-label="Remove ingredient">' +
    '<svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">' +
    '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"/>' +
    "</svg></button>";
  container.appendChild(row);
}

function removeIngredient(btn) {
  var row = btn.closest(".ingredient-row");
  if (!row) return;

  // Keep at least one row
  var container = document.getElementById("ingredients-container");
  if (container && container.querySelectorAll(".ingredient-row").length > 1) {
    row.remove();
  }
}

/* --------------------------------------------------------------------------
   Dynamic Step Rows
   -------------------------------------------------------------------------- */
function addStep() {
  var container = document.getElementById("steps-container");
  if (!container) return;

  var stepCount = container.querySelectorAll(".step-row").length + 1;

  var row = document.createElement("div");
  row.className = "step-row flex items-start gap-2 mb-2";
  row.innerHTML =
    '<span class="step-number mt-2 text-sm font-semibold text-neutral-500 w-8 flex-shrink-0">' +
    stepCount +
    ".</span>" +
    '<textarea name="steps" rows="2" placeholder="Describe this step..." ' +
    'class="flex-1 rounded-md border border-neutral-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-primary-500"></textarea>' +
    '<button type="button" onclick="removeStep(this)" ' +
    'class="text-red-500 hover:text-red-700 text-sm font-medium flex-shrink-0 mt-2" ' +
    'aria-label="Remove step">' +
    '<svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">' +
    '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"/>' +
    "</svg></button>";
  container.appendChild(row);
  renumberSteps();
}

function removeStep(btn) {
  var row = btn.closest(".step-row");
  if (!row) return;

  var container = document.getElementById("steps-container");
  if (container && container.querySelectorAll(".step-row").length > 1) {
    row.remove();
    renumberSteps();
  }
}

function renumberSteps() {
  var container = document.getElementById("steps-container");
  if (!container) return;

  var numbers = container.querySelectorAll(".step-number");
  numbers.forEach(function (el, idx) {
    el.textContent = idx + 1 + ".";
  });
}

/* --------------------------------------------------------------------------
   Star Rating Interaction
   -------------------------------------------------------------------------- */
function initStarRating() {
  var ratingContainers = document.querySelectorAll(".star-rating");
  ratingContainers.forEach(function (container) {
    var inputs = container.querySelectorAll("input[type='radio']");
    var labels = container.querySelectorAll("label");

    inputs.forEach(function (input) {
      input.addEventListener("change", function () {
        // Update visual state — the CSS handles it via :checked ~ label,
        // but we also set a data attribute for JS consumers.
        container.setAttribute("data-rating", input.value);
      });
    });

    // Hover preview
    labels.forEach(function (label) {
      label.addEventListener("mouseenter", function () {
        var value = parseInt(label.getAttribute("for").replace("star", ""), 10);
        labels.forEach(function (l) {
          var lValue = parseInt(l.getAttribute("for").replace("star", ""), 10);
          if (lValue <= value) {
            l.style.color = "#f59e0b";
          } else {
            l.style.color = "#d4d4d4";
          }
        });
      });

      label.addEventListener("mouseleave", function () {
        // Reset to checked state
        var checked = container.querySelector("input:checked");
        var checkedValue = checked ? parseInt(checked.value, 10) : 0;
        labels.forEach(function (l) {
          var lValue = parseInt(l.getAttribute("for").replace("star", ""), 10);
          if (lValue <= checkedValue) {
            l.style.color = "#f59e0b";
          } else {
            l.style.color = "#d4d4d4";
          }
        });
      });
    });
  });
}

/* --------------------------------------------------------------------------
   Delete Confirmation
   -------------------------------------------------------------------------- */
function initDeleteConfirmation() {
  var deleteForms = document.querySelectorAll("form[data-confirm]");
  deleteForms.forEach(function (form) {
    form.addEventListener("submit", function (e) {
      var message =
        form.getAttribute("data-confirm") ||
        "Are you sure you want to delete this? This action cannot be undone.";
      if (!confirm(message)) {
        e.preventDefault();
      }
    });
  });
}
