for (const button of document.querySelectorAll("[data-copy]")) {
  const label = button.textContent;
  const status = button.closest(".package-terminal")?.querySelector(".copy-status");
  button.hidden = false;
  button.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(button.dataset.copy);
      button.textContent = "Copied";
      if (status) status.textContent = `Copied: ${button.dataset.copy}`;
    } catch {
      button.textContent = "Press Ctrl+C to copy";
    }
    setTimeout(() => {
      button.textContent = label;
      if (status) status.textContent = "";
    }, 2000);
  });
}
