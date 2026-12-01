const filter = document.querySelector("#repo-filter");
const query = document.querySelector("#repo-query");
const topic = document.querySelector("#repo-topic");
const sort = document.querySelector("#repo-sort");
const results = document.querySelector("#repo-results");
const list = document.querySelector("#repo-list");
const rows = [...list.querySelectorAll("li")];

function updateRepositories() {
  const term = query.value.trim().toLowerCase();
  let count = 0;
  for (const row of rows) {
    const name = row.querySelector("strong").textContent.toLowerCase();
    const matches = name.includes(term) && (!topic.value || row.dataset.topic === topic.value);
    row.hidden = !matches;
    count += Number(matches);
  }
  results.textContent = count ? `${count} of ${rows.length} public repositories` : "No matching repositories.";
}

function sortRepositories() {
  list.append(...(sort.value === "desc" ? [...rows].reverse() : rows));
}

filter.hidden = false;
query.addEventListener("input", updateRepositories);
topic.addEventListener("change", updateRepositories);
sort.addEventListener("change", sortRepositories);
document.querySelector("#repo-reset").addEventListener("click", () => {
  query.value = "";
  topic.value = "";
  sort.value = "asc";
  sortRepositories();
  updateRepositories();
  query.focus();
});
updateRepositories();
