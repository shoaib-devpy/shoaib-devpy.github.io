// Replace the built-in contribution count with GitHub's current public figure.
// The count includes private contributions because the profile setting
// "Include private contributions on my profile" is turned on.
(async () => {
  const count = document.querySelector("#gh-count");
  const period = document.querySelector("#gh-period");
  if (!count || !period) return;
  try {
    const response = await fetch("https://github-contributions-api.jogruber.de/v4/shoaib-devpy?y=last");
    if (!response.ok) return;
    const data = await response.json();
    const total = data && data.total && data.total.lastYear;
    // The service caches results, so a stale low figure can arrive. The built-in
    // figure is dated ("in 2026") and stays true, so only replace it with a
    // figure at least as large.
    const builtIn = Number(count.textContent.replace(/\D/g, ""));
    if (typeof total !== "number" || total < builtIn) return;
    count.textContent = `${total.toLocaleString("en-US")} contributions`;
    period.textContent = "in the last 12 months";
  } catch {
    // Keep the built-in figure if the service cannot be reached.
  }
})();
