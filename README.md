# Shoaib Hayat portfolio

Live site: https://shoaib-devpy.github.io/

Run `python3 build.py` to regenerate pages and `python3 -m http.server 8000 --directory dist` to preview them. Edit `papers.json` for the bibliography, `build.py` for profile and research copy, and `dist/style.css` for design. The site uses relative URLs and can be served from a domain root or a repository subpath.

## Deployment

The GitHub Actions workflow in `.github/workflows/pages.yml` runs `build.py` and publishes `dist` to GitHub Pages on every push to `main`, once a day (to refresh the GitHub contribution count), and on demand from the Actions tab. In the repository settings, Pages → Source must be set to "GitHub Actions".

Each build also reads citation figures from the public Google Scholar profile. If Scholar blocks the request, the build uses the last good figures saved in `scholar.json`, which the workflow commits back to the repository whenever they change.

The CV page has a "Download CV (PDF)" button that prints a plain, single-column version of the CV.
