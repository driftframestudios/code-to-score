/** @param {string} file A published studio page with optional query or fragment. */
function studioPage(file) {
  if (!document.documentElement.hasAttribute("data-studio-routes")) return file;
  return file.replace(/(?:\.md)?\.html(?=$|[?#])/, "");
}

// A dynamic picker keeps its value for the player. A fixed value reads as text.
/** @param {HTMLSelectElement} select */
function showChoice(select) {
  let value = select.nextElementSibling;
  if (!value?.classList.contains("fixed-choice")) {
    value = document.createElement("span");
    value.className = "fixed-choice";
    select.after(value);
  }
  select.hidden = select.options.length === 1;
  value.toggleAttribute("hidden", !select.hidden);
  value.textContent = select.hidden ? select.options[0].text : "";
}
