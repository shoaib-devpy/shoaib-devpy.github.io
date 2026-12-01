const printButton = document.querySelector("#print");
printButton.hidden = false;
printButton.addEventListener("click", () => {
  // The document title becomes the suggested PDF file name.
  const title = document.title;
  document.title = "Shoaib_Hayat_CV";
  window.addEventListener("afterprint", () => { document.title = title; }, { once: true });
  window.print();
});
