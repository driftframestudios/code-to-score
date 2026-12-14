/** @param {string} file A published studio page with optional query or fragment. */
function studioPage(file) {
  if (!document.documentElement.hasAttribute("data-studio-routes")) return file;
  return file.replace(/(?:\.md)?\.html(?=$|[?#])/, "");
}
