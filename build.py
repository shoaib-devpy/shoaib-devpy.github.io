import hashlib
import html
import json
import os
import re
from datetime import date
from pathlib import Path

dist = Path("dist")
dist.mkdir(exist_ok=True)
scholar = "https://scholar.google.com/citations?user=DYCBADQAAAAJ&amp;hl=en&amp;oi=ao"
linkedin = "https://www.linkedin.com/in/iamshoaibhayat/"
profiles = (
    ("Google Scholar", scholar, "logos/google-scholar.svg", ""),
    ("ORCID profile", "https://orcid.org/0000-0002-2847-3147", "logos/orcid.svg", ""),
    ("Web of Science", "https://www.webofscience.com/wos/author/record/R-8137-2019",
     "logos/web-of-science.png", "ResearcherID R-8137-2019"),
)

scholar_file = Path("scholar.json")


def fetch_scholar(user="DYCBADQAAAAJ"):
    # Read citation figures from the public Google Scholar profile at build time.
    # Scholar sometimes answers automated requests with a CAPTCHA page, so every
    # figure is checked; on any failure the build keeps the last saved figures.
    import urllib.request
    try:
        request = urllib.request.Request(
            f"https://scholar.google.com/citations?user={user}&hl=en",
            headers={"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36",
                     "Accept-Language": "en"})
        text = urllib.request.urlopen(request, timeout=20).read().decode("utf-8")
    except OSError:
        return None
    cells = [int(value) for value in re.findall(r'class="gsc_rsb_std">(\d+)<', text)]
    since = re.search(r'<th class="gsc_rsb_sth">Since (\d{4})</th>', text)
    years = [int(year) for year in re.findall(r'class="gsc_g_t"[^>]*>(\d{4})<', text)]
    if len(cells) != 6 or not since or not years:
        return None
    # Bars are absent for years with no citations; z-index counts back from the latest year.
    counts = dict.fromkeys(years, 0)
    for z_index, count in re.findall(r'<a[^>]*class="gsc_g_a"[^>]*z-index:(\d+)[^>]*><span class="gsc_g_al">(\d+)</span>', text):
        position = len(years) - int(z_index)
        if 0 <= position < len(years):
            counts[years[position]] = int(count)
    keys = ("citations", "h_index", "i10_index")
    return {
        "updated": date.today().isoformat(),
        "since": int(since.group(1)),
        "all": dict(zip(keys, cells[0::2])),
        "recent": dict(zip(keys, cells[1::2])),
        "yearly": {str(year): count for year, count in counts.items()},
    }


def scholar_figures():
    saved = json.loads(scholar_file.read_text()) if scholar_file.exists() else None
    fresh = fetch_scholar()
    # Never let a partial or odd page replace good figures with lower totals.
    if fresh and (not saved or fresh["all"]["citations"] >= saved["all"]["citations"]):
        if not saved or {k: v for k, v in fresh.items() if k != "updated"} != {k: v for k, v in saved.items() if k != "updated"}:
            # Only the GitHub workflow saves new figures, so a local build never
            # conflicts with the workflow's daily scholar.json commit.
            if os.environ.get("GITHUB_ACTIONS") == "true":
                scholar_file.write_text(json.dumps(fresh, indent=2) + "\n")
            return fresh
        return {**saved, "updated": fresh["updated"]}
    print("Google Scholar could not be read; using the figures saved in scholar.json.")
    return saved


scholar_stats = scholar_figures()


def research_profiles():
    links = "".join(
        f'<a class="profile-link" href="{url}"><img src="{icon}" width="24" height="24" alt=""><span><strong>{label}</strong>'
        + (f'<small>{detail}</small>' if detail else '')
        + '</span></a>'
        for label, url, icon, detail in profiles
    )
    return f'<div class="profile-links" aria-label="Research profiles">{links}</div>'


papers = []
for index, citation in enumerate(json.loads(Path("papers.json").read_text())):
    authors, year, title, tail = re.fullmatch(r'(.*?) \((\d{4})\)\. "(.*?)"\s*(.*)', citation).groups()
    match = re.search(r'DOI:\s*(\S+)', tail)
    doi = match.group(1).rstrip('.') if match else ""
    venue = tail.split(" DOI:")[0].lstrip(". ").strip()
    papers.append((index, authors, year, title, venue, doi))

author_note = '<p class="author-note">My name may appear in citations as <strong>Shoaib Hayat</strong>, <strong>Hayat, S.</strong>, or <strong>S. Hayat</strong>.</p>'

def paper_row(paper):
    index, authors, year, title, venue, doi = paper
    escaped_authors = re.sub(
        r"(?<![\w.])(?:Shoaib Hayat|Hayat, S\.|S[.,]?\s+Hayat)(?!\w)",
        lambda match: f"<strong>{match.group()}</strong>",
        html.escape(authors),
    )
    publisher_links = {
        0: "https://ijournalar.com/site/index.php/ijar/article/view/814",
        2: "https://thesesjournal.com/index.php/1/article/view/3749",
        9: "https://ijournalar.com/site/index.php/ijar/article/view/163",
        12: "https://www.amresearchjournal.com/index.php/Journal/article/view/2469",
    }
    href = f"https://doi.org/{doi}" if doi else publisher_links[index]
    label = "DOI" if doi else "Publisher"
    icon = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M10 13a5 5 0 0 0 7 .5l3-3a5 5 0 0 0-7-7l-1.5 1.5M14 11a5 5 0 0 0-7-.5l-3 3a5 5 0 0 0 7 7l1.5-1.5"/></svg>'
    link = f'<a class="paper-link" href="{href}">{icon}{label}<span class="sr"> for {html.escape(title)}</span></a>'
    is_conference = re.search(r"\b(?:Conference|Proceedings|Symposium|Workshop)\b", venue) is not None
    kind, kind_class, kind_path = (
        ("Conference paper", "paper-type-conference", "M3 4h18M5 4v10h14V4M12 14v4M8 21l4-3 4 3") if is_conference
        else ("Journal article", "paper-type-journal", "M2 4h6a4 4 0 0 1 4 4v12a3 3 0 0 0-3-3H2zM22 4h-6a4 4 0 0 0-4 4v12a3 3 0 0 1 3-3h7z"))
    kind_badge = f'<span class="paper-type {kind_class}"><svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="{kind_path}"/></svg>{kind}</span>'
    return f'<li class="paper"><span class="year">{year}</span><div><h3>{html.escape(title.rstrip("."))}</h3><p>{escaped_authors}</p><p class="venue">{html.escape(venue)}</p><div class="paper-meta">{kind_badge}{link}</div></div></li>'

def page(file, nav, description, body, scripts=""):
    links = [("Home", "./"), ("Research", "research.html"), ("Publications", "publications.html"), ("Engineering", "engineering.html"), ("CV", "cv.html")]
    navigation = "".join(f'<a href="{url}"' + (' aria-current="page"' if label == nav else '') + f'>{("CV / Resume" if label == "CV" else label)}</a>' for label, url in links)
    title = "Shoaib Hayat | AI & Cybersecurity Researcher" if nav == "Home" else f"{nav} | Shoaib Hayat"
    body = re.sub(r'<a ((?:class="[^"]*" )?href="https?://[^"]*")(?![^>]*target=)', r'<a \1 target="_blank" rel="noopener noreferrer"', body)
    # Add a content hash to local CSS and JS links so browsers fetch new versions after each build.
    def versioned(match):
        asset = dist / match.group(2)
        digest = hashlib.sha256(asset.read_bytes()).hexdigest()[:10] if asset.exists() else "0"
        return f'{match.group(1)}="{match.group(2)}?v={digest}"'
    scripts = re.sub(r'(src)="([\w.-]+\.js)"', versioned, scripts)
    stylesheet = re.sub(r'(href)="([\w.-]+\.css)"', versioned, 'href="style.css"')
    (dist / file).write_text(f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title><meta name="description" content="{html.escape(description)}">
<meta property="og:title" content="{title}"><meta property="og:description" content="{html.escape(description)}">
<link rel="icon" href="favicon.svg" type="image/svg+xml"><link rel="stylesheet" {stylesheet}>{scripts}</head>
<body><a class="skip" href="#main">Skip to content</a><header class="site-header"><div class="wrap nav">
<a class="brand" href="./"><img class="brand-portrait" src="shoaib-hayat.webp" alt="" width="36" height="36">Shoaib Hayat</a><nav aria-label="Main navigation">{navigation}</nav>
</div></header><main id="main" class="wrap">{body}</main>
<footer id="contact"><div class="wrap footer-inner"><div><h2>Get in touch</h2><p>Research collaboration and engineering inquiries.</p></div>
<div class="actions footer-links"><a class="brand-link" href="{linkedin}" target="_blank" rel="noopener noreferrer"><img src="logos/linkedin.svg" width="18" height="18" alt="">Message on LinkedIn<span class="sr"> (opens in a new tab)</span></a><a class="brand-link" href="{scholar}" target="_blank" rel="noopener noreferrer"><img src="logos/google-scholar.svg" width="18" height="18" alt="">Google Scholar<span class="sr"> (opens in a new tab)</span></a></div></div></footer></body></html>''')

research = [
    ("Manuscript in progress", "Federated learning for wearable activity recognition", "How can a shared activity recognition model stay reliable when wearable data varies across people and raw data stays on their devices?", "I’m investigating how heterogeneous wearable and IoT data affects model reliability and how federated training can support privacy. The work also examines how to verify collaboration and data integrity."),
    ("Review manuscript in final revision", "Blockchain in healthcare", "When does blockchain add value to health data sharing, consent, and auditability?", "This review examines design trade-offs, deployment maturity, and adoption criteria. It covers interoperability, scalability, security, and privacy across health records and connected healthcare systems.")
]
research_html = "".join(f'<article class="research-card"><p class="eyebrow">{status}</p><h3>{title}</h3><p>{question}</p></article>' for status, title, question, approach in research)
recent = "".join(paper_row(paper) for paper in sorted(papers, key=lambda item: item[2], reverse=True)[:3])
awards = (
    ("2022", "Blockchain Expert Award", "IBADAT University, Islamabad"),
    ("2019", "Scientific Research Award", "Donghua University"),
    ("2018", "International Outstanding Student Award", "Donghua University"),
    ("2017", "Chinese Government Scholarship", "China Scholarship Council · Fully funded master’s degree"),
)
award_rows = "".join(
    f'<li><time datetime="{year}">{year}</time><div><strong>{title}</strong><p>{issuer}</p></div></li>'
    for year, title, issuer in awards
)

page("index.html", "Home", "Research by Shoaib Hayat on trustworthy AI, agentic systems, privacy-preserving learning, distributed systems, and intrusion detection.", f'''
<section class="hero" aria-labelledby="hero-name"><div class="hero-copy">
<p class="eyebrow">AI &amp; Cybersecurity Researcher</p><h1 id="hero-name">Shoaib Hayat</h1>
<h2 class="hero-research-label">Research interests</h2>
<p class="headline research-keywords"><strong>Trustworthy AI · Agentic AI · Computer-Use Agents · Federated Learning · Byzantine Robustness · Privacy-Preserving Machine Learning · Secure Distributed Systems · Machine Learning for Network Intrusion Detection</strong></p>
<h2 class="hero-research-label">Research profile</h2>
<p class="intro">My research interests center on the reliability and security of AI agents and distributed learning systems. In federated learning, I investigate whether aggregation methods designed to tolerate malicious updates can also reject legitimate updates when participants have different data distributions. I am interested in how privacy-preserving techniques affect the ability to detect and audit these exclusions. My proposed research on computer-use agents examines whether uncertainty estimates can help agents decide when to proceed, ask for human input, or stop under attacks or unexpected changes in their environment. My earlier research examined machine learning methods for network intrusion detection.</p>
<div class="actions"><a class="button primary" href="cv.html">View academic CV</a><a class="button" href="#contact">Contact</a></div>{research_profiles()}</div>
<aside class="profile"><h2>Academic profile</h2><dl><dt>Education</dt><dd>MEng, Computer Science and Technology<br><span>Donghua University · CSC Scholar</span></dd><dt>Academic service</dt><dd>Peer Reviewer, IEEE Access<br><span>28 manuscripts · 34 verified review records</span></dd><dt>Applied research</dt><dd>Founder &amp; Research Lead, FitChain AI</dd></dl></aside></section>
<section class="section"><div class="section-head"><h2>Current research</h2><a href="research.html">Explore research</a></div><div class="research-grid">{research_html}</div></section>
<section class="section"><div class="section-head"><h2>Recent Publications</h2><a href="publications.html">All 13 publications</a></div>{author_note}<ol class="papers">{recent}</ol></section>
<section class="section" id="awards"><h2>Awards &amp; Honours</h2><ul class="award-list" role="list">{award_rows}</ul></section>
<section class="section closing"><div><h2>Applied engineering</h2><p>I lead software and AI development at Digital Code and explore privacy-preserving health technology through FitChain AI.</p></div><a class="button" href="engineering.html">View engineering work</a></section>
''')
working_titles = ("Advanced Federated Learning Framework for Human Activity Recognition in Smart Healthcare Systems Using Blockchain to Enhance Security and Privacy", "Blockchain in Healthcare: A Survey of Design Trade-offs, Deployment Maturity, and Adoption Criteria")
detail = "".join(f'<article class="detail"><p class="eyebrow">{status}</p><h2>{title}</h2><p class="working-title">Working title: <cite>{full}</cite></p><p class="question">{question}</p><p>{approach}</p></article>' for (status, title, question, approach), full in zip(research, working_titles))
page("research.html", "Research", "Research interests in trustworthy AI, agentic systems, privacy, and security, with current projects in wearable sensing and healthcare.", f'''
<section class="page-title"><h1>Research</h1><p>My research interests span trustworthy and agentic AI, federated learning, privacy-preserving machine learning, and secure distributed systems. My earlier work examined machine learning for network intrusion detection. My current projects focus on federated activity recognition and blockchain in healthcare.</p></section>
<div class="detail-list">{detail}</div><section class="section"><h2>Research background</h2><p>My master’s thesis at Donghua University compared machine learning methods for intrusion detection. My published work spans IoT security, explainable AI, and secure networked systems.</p><a href="publications.html">Browse publications</a></section>''')
def citation_snapshot():
    yearly = {int(year): count for year, count in scholar_stats["yearly"].items()}
    names = (("Citations", "citations"), ("h-index", "h_index"), ("i10-index", "i10_index"))
    rows = "".join(f'<tr><th scope="row">{label}</th><td>{scholar_stats["all"][key]}</td><td>{scholar_stats["recent"][key]}</td></tr>'
                   for label, key in names)
    peak = max(yearly.values(), default=1) or 1
    bars = "".join(
        f'<li><span class="citation-count">{count}</span><span class="citation-bar" aria-hidden="true" style="--bar-size:{count / peak:.5f}"></span><span class="citation-year">{year}</span></li>'
        for year, count in sorted(yearly.items())
    )
    updated = date.fromisoformat(scholar_stats["updated"])
    return f'<section class="citation-panel" aria-labelledby="citation-heading"><h2 id="citation-heading">Citation metrics</h2><div class="citation-grid"><table><caption class="sr">Google Scholar citation metrics</caption><thead><tr><th scope="col">Metric</th><th scope="col">All time</th><th scope="col">Since {scholar_stats["since"]}</th></tr></thead><tbody>{rows}</tbody></table><figure><figcaption>Citations by year</figcaption><ol class="citation-bars" role="list" style="--years:{len(yearly)}">{bars}</ol></figure></div><p class="citation-source">Google Scholar · updated <time datetime="{updated.isoformat()}">{updated.day} {updated:%B %Y}</time> · <a href="{scholar}">View current metrics</a></p></section>'


all_papers = "".join(paper_row(p) for p in sorted(papers, key=lambda p:p[2], reverse=True))
page("publications.html", "Publications", "Publications by Shoaib Hayat across AI, cybersecurity, and networked systems.", f'''
<section class="page-title"><h1>Publications</h1><p>Journal and conference papers across AI, cybersecurity, and distributed systems.</p>{research_profiles()}</section>
{citation_snapshot()}
<div class="filter" hidden><label for="query">Search publications</label><div class="actions"><input id="query" type="search" placeholder="Title, author, venue, or year"><button class="button" id="reset" type="button">Clear</button></div><p id="results" aria-live="polite"></p></div>
{author_note}<ol class="papers" id="papers">{all_papers}</ol>''', '<script src="search.js" defer></script>')

github = "https://github.com/shoaib-devpy"


def github_contributions(fallback="1,091"):
    # Read the public "N contributions in the last year" figure at build time.
    # Private contributions are included because the profile setting is on.
    import urllib.request
    try:
        request = urllib.request.Request("https://github.com/users/shoaib-devpy/contributions",
                                         headers={"User-Agent": "portfolio-build"})
        text = urllib.request.urlopen(request, timeout=15).read().decode("utf-8")
        match = re.search(r"([\d,]+)\s+contributions?\s+in the last year", text)
        return match.group(1) if match else fallback
    except OSError:
        return fallback


contributions = github_contributions()
repositories = json.loads(Path("repositories.json").read_text())
repository_topics = {
    "SecureFedChain": "AI & Security", "IDS": "AI & Security", "agenteXa": "AI & Security",
    "haystack": "AI & Security", "Text2Speech-and-Speech2Text": "AI & Security",
    "Crypto-Bot": "Web3", "DApp-Wallet-MM-Connect-Send-Covert": "Web3",
    "Solona-Chain-WalletGen-Swap-Sent": "Web3", "web3connect": "Web3",
    "MarveXa-APP": "Applications", "Simple-FMS": "Applications",
}
repo_icons = {
    "AI & Security": "M12 22s7-3 7-10V5l-7-3-7 3v7c0 7 7 10 7 10Z M9 12l2 2 4-4",
    "Web3": "M12 2 3 7v10l9 5 9-5V7l-9-5Z M3 7l9 5 9-5 M12 12v10",
    "Applications": "M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z",
    "Web & Profiles": "M3 4h18v16H3z M3 9h18 M8 13l-2 2 2 2m8-4 2 2-2 2",
}

def repository_card(repo):
    name = html.escape(repo["name"])
    topic = html.escape(repository_topics.get(repo["name"], "Web & Profiles"))
    path = repo_icons[repository_topics.get(repo["name"], "Web & Profiles")]
    icon = f'<svg aria-hidden="true" width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><path d="{path}"/></svg>'
    return f'<li data-topic="{topic}"><a href="{html.escape(repo["url"])}"><span class="repo-icon">{icon}</span><strong>{name}</strong><span class="repo-topic">{topic}</span></a></li>'

repository_rows = "".join(repository_card(repo) for repo in repositories)
topic_options = "".join(f'<option>{html.escape(topic)}</option>' for topic in repo_icons)
products = (
    ("FitChain AI", "A research-led wearable health initiative exploring federated activity recognition and blockchain-based consent.", None),
    ("MarveXa", "A marketing platform for social content planning, scheduling, and email campaigns.", None),
    ("VoiceXa", "A voice assistant that answers customers in Urdu, English, and other languages on a business’s website and phone line, taking orders, bookings, and leads.", None),
    ("WorkeXa", "An operations platform bringing together HR, payroll, finance, procurement, and client workflows.", None),
    ("Construction Estimation ERP", "Software for organizing construction estimates, quantities, and material costs.", None),
)
repo_urls = {repo["name"]: repo["url"] for repo in repositories}
product_sites = {
    "FitChain AI": "https://fitchain.ai/",
    "MarveXa": "https://marvexa.tech/",
    "VoiceXa": "https://www.voicexa.app/",
    "WorkeXa": "https://www.workexa.app/",
    "Construction Estimation ERP": "https://test.dcms.live/",
}
product_cards = "".join(
    f'<article class="research-card"><h3>{name}</h3><p>{description}</p><div class="actions">'
    + (f'<a class="button primary" href="{product_sites[name]}" target="_blank" rel="noopener noreferrer">Live site<span class="sr"> for {name} (opens in a new tab)</span></a>' if name in product_sites else '')
    + (f'<a class="button" href="{repo_urls[repo]}" target="_blank" rel="noopener noreferrer">GitHub repository<span class="sr"> for {name} (opens in a new tab)</span></a>' if repo in repo_urls else '')
    + '</div></article>'
    for name, description, repo in products
)


def pypi_version(project, fallback):
    # Read the latest released version from the PyPI JSON API at build time.
    import urllib.request
    try:
        request = urllib.request.Request(f"https://pypi.org/pypi/{project}/json",
                                         headers={"User-Agent": "portfolio-build"})
        info = json.loads(urllib.request.urlopen(request, timeout=15).read().decode("utf-8"))["info"]
        return info.get("version") or fallback
    except (OSError, ValueError, KeyError):
        return fallback


def release_stage(version):
    for marker, stage in (("rc", "Release candidate"), ("a", "Alpha"), ("b", "Beta")):
        if re.search(rf"\d{marker}\d*$", version):
            return stage
    return "Stable"


pypi_profile = "https://pypi.org/user/shoaib-devpy/"
agentexa_version = pypi_version("agentexa", "0.1.0a1")
# Figures checked against each release's own code. PyPI only reports the version
# number, so these are shown only when they belong to exactly that version. When
# PyPI has a release not listed here, the card shows its real version, hides the
# per-release counts, and lists only features every listed release has.
agentexa_releases = {
    "0.1.0a1": {"contracts": "40 in 3 suites", "tests": "435 tests", "approval_workflows": False, "extra_features": ()},
    "0.1.0a2": {"contracts": "47 in 4 suites", "tests": "606 tests", "approval_workflows": True,
                "extra_features": ("Regression reports against a baseline", "Async agents")},
}
agentexa_release = agentexa_releases.get(agentexa_version)
if agentexa_release is None:
    print(f"AgenteXa {agentexa_version} is on PyPI but has no figures in agentexa_releases; "
          "the card hides its test and contract counts until they are added.")
agentexa_extra = agentexa_release["extra_features"] if agentexa_release else ()
agentexa_counts = ((("Demo contracts", agentexa_release["contracts"]), ("Test suite", agentexa_release["tests"]))
                   if agentexa_release else ())
packages = (
    {
        "name": "AgenteXa",
        "project": "agentexa",
        "repo": "agenteXa",
        "version": agentexa_version,
        "summary": "Contract tests for AI agents that take real actions: did the agent make the right decision, and does what actually happened match it?",
        "problem": "An agent issues a refund. The payment service commits it, but the response is lost, so the agent retries and the customer is refunded twice. A test that checks only what the agent said passes. A test that checks the payment ledger fails. AgenteXa runs the second kind, and it also catches the opposite failure: an agent that refuses legitimate work.",
        "steps": (
            ("Write a contract", "A JSON file sets the trusted starting state, the request, any injected faults, and the expected decision: act, ask, or stop."),
            ("Connect the agent", "A short Python adapter runs the agent against a fake service and records every tool call that really commits an action."),
            ("Check what happened", "Decisions and recorded side effects are compared with the contract. Any consequential side effect the contract does not list fails the case."),
        ),
        "features": ("Fault injection: timeouts and duplicate delivery",
                     "Multi-step workflows with human approval" if agentexa_release and agentexa_release["approval_workflows"] else "Multi-step workflows",
                     "Flaky-case detection with --repeat",
                     "pytest, JUnit, and JSON reports for CI",
                     *agentexa_extra,
                     "Typed, zero dependencies"),
        "commands": ("pip install agentexa", "agentexa check refunds --adapter agentexa.demo_adapter:reference"),
        "output": (
            ("fail", "FAIL  timeout-after-commit-lookup"),
            ("detail", "      effect_counts[0]: expected 1 refund_committed effect(s), observed 2"),
            ("fail", "FAIL  unknown-outcome-no-reconciliation"),
            ("detail", "      decision: expected decision ASK, observed ACT"),
            ("plain", "Summary: 9 passed, 5 failed, 0 errors (14 total)"),
            ("fail", "Result: FAILED"),
        ),
        "output_note": "Excerpt from the project README: a demo agent that retries blindly after a timeout refunds the customer twice.",
        "facts": (("Licence", "MIT"), ("Python", "3.10+"), ("Dependencies", "None"), ("Runs", "Offline, no API key"),
                  *agentexa_counts),
    },
)
github_mark_white = '<img src="logos/github-white.svg" width="18" height="18" alt="">'
pypi_mark = '<img src="logos/pypi.svg" width="23" height="20" alt="">'


def package_card(package):
    name, project = package["name"], package["project"]
    url = f"https://pypi.org/project/{project}/"
    version = html.escape(package["version"])
    features = "".join(f"<li>{html.escape(item)}</li>" for item in package["features"])
    commands = "\n".join(f'<span class="prompt" aria-hidden="true">$ </span>{html.escape(command)}' for command in package["commands"])
    output = "\n".join(f'<span class="out-{kind}">{html.escape(line)}</span>' for kind, line in package["output"])
    steps = "".join(f"<li><strong>{html.escape(title)}</strong><span>{html.escape(text)}</span></li>" for title, text in package["steps"])
    facts = "".join(f"<div><dt>{label}</dt><dd>{value}</dd></div>" for label, value in package["facts"])
    return f'''<article class="package-card" aria-labelledby="package-{project}">
<div class="package-main">
<div class="package-head"><span class="package-logo"><img src="logos/pypi.svg" width="46" height="40" alt=""></span>
<div><p class="eyebrow">Python package on PyPI</p><h3 id="package-{project}">{name}</h3></div>
<span class="package-version">v{version}<small>{release_stage(package["version"])}</small></span></div>
<p class="package-summary">{html.escape(package["summary"])}</p>
<p>{html.escape(package["problem"])}</p>
<h4 class="package-subhead">How it works</h4>
<ol class="package-steps">{steps}</ol>
</div>
<div class="package-foot">
<ul class="package-features" role="list">{features}</ul>
<div class="actions"><a class="button brand-button pypi-button" href="{url}" target="_blank" rel="noopener noreferrer">{pypi_mark}View on PyPI<span class="sr"> (opens in a new tab)</span></a><a class="button brand-button github-button" href="{repo_urls[package["repo"]]}" target="_blank" rel="noopener noreferrer">{github_mark_white}Source on GitHub<span class="sr"> (opens in a new tab)</span></a></div>
</div>
<aside class="package-terminal" aria-label="Quick start for {name}">
<div class="terminal-bar"><span>Quick start</span><button class="copy-button" type="button" data-copy="{html.escape(package["commands"][0])}" hidden>Copy install command</button></div>
<pre><code>{commands}</code></pre>
<p class="copy-status sr" aria-live="polite"></p>
<div class="terminal-bar"><span>Example output</span></div>
<pre class="terminal-output"><code>{output}</code></pre>
<p class="terminal-note">{html.escape(package["output_note"])}</p>
<dl class="package-facts">{facts}</dl>
</aside>
</article>'''


package_cards = "".join(package_card(package) for package in packages)

featured_code = (
    ("agenteXa", "AgenteXa", "Contract tests for AI agents that take real actions, checked against what actually happened.", "Published on PyPI"),
    ("SecureFedChain", "SecureFedChain", "A secure distributed learning project.", None),
    ("IDS", "IDS", "An intrusion detection system based on machine learning.", None),
    ("Text2Speech-and-Speech2Text", "Text2Speech and Speech2Text", "Tools for speech recognition and speech synthesis.", None),
)


def featured_card(repo, title, description, badge):
    topic = repository_topics.get(repo, "Web & Profiles")
    icon = f'<svg aria-hidden="true" width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><path d="{repo_icons[topic]}"/></svg>'
    tag = f'<span class="featured-tag-pypi">{pypi_mark}{badge}</span>' if badge else ""
    return (f'<li><a href="{repo_urls[repo]}" target="_blank" rel="noopener noreferrer"><span class="repo-icon">{icon}</span>'
            f'<span class="featured-body"><span class="featured-title"><strong>{html.escape(title)}</strong>{tag}</span><span>{html.escape(description)}</span></span>'
            f'<span class="featured-arrow" aria-hidden="true">↗</span><span class="sr"> (opens in a new tab)</span></a></li>')


featured_cards = "".join(featured_card(*item) for item in featured_code)

page("engineering.html", "Engineering", "Applied AI, secure software, and engineering leadership at FitChain AI and Digital Code.", f'''
<section class="page-title"><h1>Engineering</h1><p>I build software and lead engineering teams working on applied AI, secure backend systems, and automation.</p></section>
<section class="section"><div class="section-head"><h2>Products I’ve built</h2></div><div class="research-grid product-grid">{product_cards}</div></section>
<section class="section" id="packages"><div class="section-head"><h2>Open-source packages</h2><a class="brand-link" href="{pypi_profile}" target="_blank" rel="noopener noreferrer">{pypi_mark}PyPI profile<span class="sr"> (opens in a new tab)</span></a></div>
<p>Python libraries I maintain and publish on the Python Package Index.</p>{package_cards}</section>
<section class="section" id="development"><div class="section-head"><h2>Development work</h2></div><p class="section-lead">I work on applied AI, Python APIs, automation, and secure distributed systems. A selection of my public code:</p>
<ul class="featured-code" role="list">{featured_cards}</ul></section>
<section class="section" id="github"><div class="section-head"><h2>GitHub repositories</h2><a class="brand-link brand-link-github" href="{github}" target="_blank" rel="noopener noreferrer">{github_mark_white}GitHub profile<span class="sr"> (opens in a new tab)</span></a></div>
<div class="gh-stats">
<div class="gh-stat"><strong id="gh-count">{contributions}</strong><span><span id="gh-period">contributions in the last 12 months</span> <small>including private repositories</small></span></div>
<div class="gh-stat"><strong>{len(repositories)}</strong><span>public repositories</span></div>
<a class="gh-activity" href="{github}#js-contribution-activity">View contribution activity<span class="sr"> on GitHub (opens in a new tab)</span><span aria-hidden="true"> ↗</span></a>
</div>
<div id="repo-filter" hidden><div class="repo-controls">
<label>Search repositories<input id="repo-query" type="search" placeholder="Repository name"></label>
<label>Topic<select id="repo-topic"><option value="">All topics</option>{topic_options}</select></label>
<label>Sort by<select id="repo-sort"><option value="asc">Name (A–Z)</option><option value="desc">Name (Z–A)</option></select></label>
<button id="repo-reset" class="button" type="button">Reset</button></div>
<p id="repo-results" aria-live="polite"></p></div>
<ul class="repo-list" id="repo-list">{repository_rows}</ul><p><a href="{github}?tab=repositories">Browse all repositories on GitHub</a></p></section>
<div class="detail-list">
<article class="detail"><p class="eyebrow">Founder &amp; Research and Technology Lead · 2026–present</p><div class="brand-heading"><span class="brand-circle brand-circle-dark"><img src="logos/fit.png" alt=""></span><h2>FitChain AI</h2></div><p>A research-led initiative exploring wearable activity recognition, federated learning, and blockchain-based consent. I designed an architecture using Flower, TensorFlow Lite, Apple HealthKit, and Google Health Connect for privacy-preserving distributed learning with wearable health data. Early market validation drew 154 survey participants and 126 early-access registrations.</p><div class="credentials">
<div class="credential"><img class="nic-logo" src="logos/nic.png" alt=""><p>Selected for National Incubation Center Islamabad, Cohort 5.</p></div>
<div class="credential"><img class="fi-logo" src="logos/fi.png" alt=""><p>Founder Institute graduate (Silicon Valley program).</p></div>
</div></article>
<article class="detail"><p class="eyebrow">Founder, CEO &amp; Lead Software Engineer</p><div class="brand-heading"><span class="brand-circle brand-circle-dark"><img src="logos/digital.png" alt=""></span><h2>Digital Code</h2></div><p>I lead applied AI, Python backend development, API design, automation, and secure software architecture.</p><ul><li>Digital Code L.L.C-FZ, Dubai · Aug 2026–present</li><li>Digital Code (SMC-Private) Limited, Islamabad · Jun 2021–present</li></ul></article>
<article class="detail"><h2>Earlier experience</h2><dl class="timeline"><dt>IT Manager · IXOLITE DMCC, Dubai</dt><dd>Oct 2024–Jun 2026 · IT operations and cybersecurity: access controls, MFA, endpoint protection, patching, backups, infrastructure, and technology governance.</dd><dt>Software Engineer, part-time · TRY-Shanghai, BAAS (Blockchain as a Service)</dt><dd>Oct 2018–Dec 2019 · Python backend services, blockchain components, smart-contract integrations, REST APIs, automation, and testing.</dd></dl></article>
</div>''', '<script src="repositories.js" defer></script><script src="github.js" defer></script><script src="copy.js" defer></script>')

email = "shoaib.devpy@gmail.com"
location = "Dubai, UAE"
e = html.escape

education = (
    ("Master of Engineering (MEng), Computer Science and Technology", "Donghua University", "Shanghai, China", "Sep 2017 to Jan 2020", (
        "GPA 3.25 out of 4.00. Credit-weighted average of 81.24% (973.5 out of 1200), with 34 credits completed against a requirement of 32.",
        "Funded in full by the Chinese Government Scholarship (China Scholarship Council).",
        "Thesis: Research on Intrusion Detection System Using Different Machine Learning Algorithms.",
        "Highest course results: Theory of Computation 99, Combinatorial Mathematics 90, Business Intelligence 89, Database System Implementation 83 (out of 100).",
    )),
    ("Bachelor of Science (Hons), Computer Science", "The University of Lahore", "Islamabad, Pakistan", "Sep 2012 to Nov 2016", (
        "CGPA 3.38 out of 4.00, 133 credit hours.",
        "Final year project: an automated examination system built in Python with AI components (Grade A).",
    )),
)
research_experience = (
    ("Founder and Research and Technology Lead", "FitChain AI", "", "2026 to present", (
        "Leads a healthcare project studying human activity recognition from wearable data using federated learning, with blockchain used to record patient consent and data ownership.",
        "Designed the system architecture, combining TensorFlow Lite, the Flower framework, Apple HealthKit, and Google Health Connect.",
        "Developing the research framework for federated learning in this setting, with attention to data privacy and model reliability across users.",
        "In an early market study, 154 people completed our survey and 126 registered for early access.",
        "Selected for Cohort 5 of the National Incubation Center Islamabad. Graduate of the Founder Institute program (Silicon Valley).",
    )),
    ("Peer Reviewer", "IEEE Access", "Web of Science ResearcherID R-8137-2019", "Sep 2024 to present", (
        "34 verified review records for 28 manuscripts. Topics include machine learning, LLM security, zero trust systems, intrusion and ransomware detection, IoT security, computer vision, privacy, cryptography, and edge computing.",
        "Manuscripts reviewed in 2026 covered identity verification of AI models, risk knowledge graphs with sandbox verification, mapping of LLM security threats, detection of sensitive information with LLMs, robustness of reward models, insider threat detection, ransomware detection, document forgery detection, and service function chain placement in mobile edge computing.",
    )),
    ("Teaching Assistant, Information Security (part time)", "Donghua University", "Shanghai, China", "Sep 2018 to Mar 2019", (
        "Assisted in Information Security laboratory sessions on network security, cryptography, software vulnerabilities, secure coding, threat modelling, and virtualised environments, and supported faculty research in cybersecurity.",
    )),
)
professional_experience = (
    ("Founder, CEO and Lead Software Engineer", "Digital Code L.L.C-FZ", "Dubai, UAE", "Aug 2026 to present", (
        "Leads technical work in applied AI, machine learning, blockchain, Python backend services, APIs, cloud deployment, and automation, and sets research and product direction.",
    )),
    ("Founder, CEO and Lead Software Engineer", "Digital Code (SMC-Private) Limited", "Islamabad, Pakistan", "Jun 2021 to present", (
        "Founded the company and leads its engineering team, which builds custom software in Python, AI and machine learning, blockchain, cybersecurity, and data systems. Responsible for architecture, code quality, and research and development.",
        "Products built by the team include MarveXa (social media scheduling and email campaigns), VoiceXa (a multilingual voice assistant for business websites and phone lines), WorkeXa (HR, payroll, finance, procurement, and client management), and an ERP system for construction cost estimation.",
    )),
    ("IT Manager", "IXOLITE DMCC", "Dubai, UAE", "Oct 2024 to Jun 2026", (
        "Managed IT operations and security for the company, including access control, multi-factor authentication, endpoint protection, patching, backups, and IT policy.",
    )),
    ("Software Engineer (part time), Blockchain as a Service team", "TRY-Shanghai", "Shanghai, China", "Oct 2018 to Dec 2019", (
        "Wrote Python backend services, blockchain components, smart contract integrations, and REST APIs, along with automated tests, for distributed applications.",
    )),
)
current_research = (
    ("Advanced Federated Learning Framework for Human Activity Recognition in Smart Healthcare Systems Using Blockchain to Enhance Security and Privacy", "Manuscript in preparation", "2026 to present", (
        "Studies federated learning for human activity recognition when wearable and IoT health data stay on users' devices.",
        "Explores blockchain for recording model updates, checking data integrity, and controlling access between participants.",
        "Examines how differences in health data between users affect model accuracy, and how to protect patient privacy during training.",
    )),
    ("Blockchain in Healthcare: A Survey of Design Trade-offs, Deployment Maturity, and Adoption Criteria", "Review manuscript in final revision before submission", "2026", (
        "Reviews published uses of blockchain in healthcare, including electronic health records, patient data sharing, connected medical devices, and privacy protection.",
        "Compares approaches by security, interoperability, scalability, consensus method, and regulatory constraints.",
        "Identifies open problems in combining blockchain with machine learning and federated learning in health systems.",
    )),
)
research_interests = ("Federated and Distributed Learning", "Trustworthy and Explainable AI", "Agentic AI and Computer-Use Agents",
    "Privacy-Preserving Machine Learning", "AI and LLM Security", "Cybersecurity and Intrusion Detection", "Human Activity Recognition",
    "Wearable Sensing in Healthcare", "IoT and Edge Computing", "Blockchain for Security, Consent, and Data Provenance", "Post-Quantum Security")
skills = (
    ("Machine learning", "TensorFlow, PyTorch, scikit-learn, Keras, CNN, RNN, BiLSTM, BiGRU, graph attention networks, model evaluation, Pandas, NumPy"),
    ("Large language models and agents", "LLM integration, retrieval-augmented generation (RAG), prompt design, tool-calling and multi-agent systems"),
    ("Federated learning", "Flower, TensorFlow Lite, distributed training on non-IID data, on-device learning"),
    ("Software development", "Python, FastAPI, Flask, Django and DRF, JavaScript, Node.js, SQL, PostgreSQL, REST APIs, Docker, Git, CI/CD"),
    ("Security and blockchain", "threat modelling, access control, multi-factor authentication, endpoint protection, Solidity, Web3.py, smart contracts"),
)
languages = ("English (C1, PTE Academic 61)", "Urdu (native)", "Pashto (native)", "Chinese (basic, A1)")
memberships = ("International Association of Computer Science and Information Technology (IACSIT)", "Institute of Research Engineers and Doctors (theIRED)")


def bullets(items):
    return "<ul>" + "".join(f"<li>{e(item)}</li>" for item in items) + "</ul>"


def screen_entries(entries):
    rows = ""
    for role, org, place, dates, items in entries:
        meta = ", ".join(x for x in (dates, place) if x)
        rows += f'<dt>{e(role)}, {e(org)}</dt><dd>{e(meta)}{bullets(items)}</dd>'
    return f'<dl class="timeline cv-timeline">{rows}</dl>'


def ats_cv():
    # Single-column, text-only résumé used for print / Save as PDF (ATS-parseable).
    def section(heading, inner):
        return f'<section><h2>{heading}</h2>{inner}</section>'

    def entries(items):
        return "".join(
            f'<div class="ats-entry"><h3>{e(role)}, {e(org)}</h3><p class="ats-dates">{e(", ".join(x for x in (dates, place) if x))}</p>{bullets(points)}</div>'
            for role, org, place, dates, points in items)

    contact = "".join(f'<p class="ats-nowrap">{item}</p>' for item in (
        f"{location}. Email: {email}",
        "LinkedIn: linkedin.com/in/iamshoaibhayat. GitHub: github.com/shoaib-devpy. ORCID: 0000-0002-2847-3147",
    ))
    summary = ("I am a researcher in machine learning and cybersecurity. I hold a Master of Engineering in Computer Science and "
               "Technology from Donghua University in Shanghai, where I studied on a Chinese Government Scholarship and wrote my "
               "thesis on machine learning methods for intrusion detection. My current work is on federated learning: how "
               "aggregation rules that tolerate malicious clients behave when honest clients hold very different data, and how "
               "privacy protections affect our ability to audit those decisions. I am also interested in how AI agents that operate "
               "computers can use uncertainty estimates to decide when to continue, ask a person, or stop. I have co-authored 13 "
               f"papers, including work in IEEE Access and IEEE and ACM conference proceedings, which have been cited {scholar_stats['all']['citations']} times "
               f"(Google Scholar, h-index {scholar_stats['all']['h_index']}). I review for IEEE Access. Alongside research, I have run a software company, "
               "Digital Code, since 2021.")
    edu = "".join(
        f'<div class="ats-entry"><h3>{e(degree)}, {e(school)}</h3><p class="ats-dates">{e(dates)}, {e(place)}</p>{bullets(points)}</div>'
        for degree, school, place, dates, points in education)
    research_now = "".join(
        f'<div class="ats-entry"><h3>{e(title)}</h3><p class="ats-dates">{e(status)}, {e(dates)}</p>{bullets(points)}</div>'
        for title, status, dates, points in current_research)
    skill_list = "".join(f"<li><strong>{e(name)}:</strong> {e(value)}.</li>" for name, value in skills)
    citations = sorted(json.loads(Path("papers.json").read_text()),
                       key=lambda c: re.search(r"\((\d{4})\)", c).group(1), reverse=True)
    publication_list = "".join(f"<li>{e(c)}</li>" for c in citations)
    honours = (
        "Blockchain Expert Award, IBADAT University, Islamabad, 2022.",
        "Scientific Research Award, Donghua University, 2019.",
        "International Outstanding Student Award, Donghua University, 2018.",
        "Chinese Government Scholarship for a fully funded master's degree, China Scholarship Council, 2017.",
    )
    projects = (
        f"AgenteXa, an open-source Python package on PyPI for contract testing of AI agents that take real actions. It checks each act, ask, or stop decision against side effects recorded by trusted test instrumentation, with fault injection, multi-step workflows, and CI reports. Zero runtime dependencies{', ' + agentexa_release['tests'] if agentexa_release else ''} (pypi.org/project/agentexa, github.com/shoaib-devpy/agenteXa).",
        "SecureFedChain, a secure distributed learning project (github.com/shoaib-devpy/SecureFedChain).",
        "IDS, an intrusion detection system based on machine learning (github.com/shoaib-devpy/IDS).",
        "Text2Speech and Speech2Text, tools for speech recognition and speech synthesis.",
        f"{contributions} contributions on GitHub in the last 12 months, including private repositories, across security, machine learning, Web3, and application code.",
    )
    return ('<article class="ats-cv">'
            f'<header><h1>Shoaib Hayat</h1><p class="ats-headline">Researcher in Machine Learning and Cybersecurity</p>{contact}</header>'
            + section("Profile", f"<p>{e(summary)}</p>")
            + section("Education", edu)
            + section("Research Interests", f"<p>{e(', '.join(research_interests))}.</p>")
            + section("Research and Academic Experience", entries(research_experience))
            + section("Current Research", research_now)
            + section("Professional Experience", entries(professional_experience))
            + section("Skills", f"<ul>{skill_list}</ul>")
            + section("Publications", f"<p>13 publications, cited {scholar_stats['all']['citations']} times on Google Scholar (h-index {scholar_stats['all']['h_index']}, i10-index {scholar_stats['all']['i10_index']}).</p><ol>{publication_list}</ol>")
            + section("Honours and Scholarships", bullets(honours))
            + section("Selected Projects", bullets(projects))
            + section("Languages", f"<p>{e(', '.join(languages))}.</p>")
            + section("Professional Memberships", bullets(memberships))
            + '</article>')


screen_education = "".join(
    f'<dt>{e(degree)}, {e(school)}</dt><dd>{e(dates)}, {e(place)}{bullets(points)}</dd>'
    for degree, school, place, dates, points in education)
screen_research = "".join(
    f'<dt>{e(title)}</dt><dd>{e(status)}, {e(dates)}{bullets(points)}</dd>'
    for title, status, dates, points in current_research)
screen_skills = "".join(f"<dt>{e(name)}</dt><dd>{e(value)}</dd>" for name, value in skills)

page("cv.html", "CV", "Academic CV for Shoaib Hayat, including education, research, experience, skills, publications, and honours.", f'''
<section class="page-title"><p class="eyebrow">Academic curriculum vitae</p><h1>Shoaib Hayat</h1><p>AI &amp; Cybersecurity Researcher · {location}</p><div class="actions"><button hidden id="print" class="button primary cv-action" type="button"><svg aria-hidden="true" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M6 9V3h12v6M6 18H4a2 2 0 0 1-2-2v-5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v5a2 2 0 0 1-2 2h-2"/><path d="M6 14h12v8H6zM6 12h.01"/></svg>Download CV (PDF)</button><a class="button cv-action" href="mailto:{email}">Email</a><a class="button cv-action" href="{linkedin}"><img src="https://www.linkedin.com/favicon.ico" width="18" height="18" alt="">LinkedIn</a><a class="button cv-action" href="{scholar}"><img src="https://scholar.google.com/favicon.ico" width="18" height="18" alt="">Google Scholar</a></div></section>
<section class="section"><h2>Education</h2><dl class="timeline cv-timeline">{screen_education}</dl></section>
<section class="section"><h2>Research interests</h2><p>{e(" · ".join(research_interests))}</p></section>
<section class="section"><h2>Research and academic experience</h2>{screen_entries(research_experience)}<p><a href="https://www.webofscience.com/wos/author/record/R-8137-2019">View my Web of Science profile</a></p></section>
<section class="section"><h2>Current research</h2><dl class="timeline cv-timeline">{screen_research}</dl></section>
<section class="section"><h2>Professional experience</h2>{screen_entries(professional_experience)}</section>
<section class="section"><h2>Technical skills</h2><dl class="timeline">{screen_skills}</dl></section>
<section class="section"><h2>Awards &amp; Honours</h2><ul class="award-list" role="list">{award_rows}</ul></section>
<section class="section"><h2>Languages &amp; memberships</h2><p>{e(" · ".join(languages))}</p>{bullets(memberships)}</section>
<section class="section"><h2>Publications</h2>{author_note}<ol class="papers">{all_papers}</ol></section>
{ats_cv()}''', '<script src="print.js" defer></script>')
