# Shoaib Hayat portfolio

Run `python3 build.py` to regenerate pages and `python3 -m http.server 8000 --directory dist` to preview them. Edit `papers.json` for the bibliography, `build.py` for profile and research copy, and `dist/style.css` for design. The site uses relative URLs and can be served from a domain root or a repository subpath, including by publishing the contents of `dist` with GitHub Pages.

The CV page offers a printable, public-facing summary of the résumé. To add an approved PDF or a real headshot, place the asset in `dist` and add the corresponding markup in `build.py`.
