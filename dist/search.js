const filter = document.querySelector(".filter");
const query = document.querySelector("#query");
const results = document.querySelector("#results");
const papers = [...document.querySelectorAll("#papers > li")];

function updateResults() {
  const terms = query.value.trim().toLowerCase().split(/\s+/);
  let visible = 0;
  for (const paper of papers) {
    const text = paper.textContent.toLowerCase();
    paper.hidden = !terms.every(term => text.includes(term));
    visible += Number(!paper.hidden);
  }
  results.textContent = visible ? `${visible} of ${papers.length} publications` : "No publications match your search.";
}

filter.hidden = false;
query.addEventListener("input", updateResults);
document.querySelector("#reset").addEventListener("click", () => {
  query.value = "";
  updateResults();
  query.focus();
});
updateResults();
