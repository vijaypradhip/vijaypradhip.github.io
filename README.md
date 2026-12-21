# Vijay Pradeep — Applied AI Solution Architect

Personal site: services, industries, experience, an **Insights** library of visual deep dives on production AI, and a **Live News** feed on AI, hacking and global tech.

Live at https://vijaypradhip.github.io/

## Updating the Insights library
1. Save the new carousel HTML (and PDF) in the carousels folder.
2. Add a row for it to `DECKS` in `tools/build_insights.py`.
3. Run `python tools/build_insights.py`, then with a local server on port 8765 run `python tools/make_thumbs.py`.
4. Commit and push.

Static HTML/CSS/JS, no build step.

## Live news
`tools/fetch_news.py` collects headlines from 20+ public RSS feeds and the Hacker News API into `news/news.json`.
The GitHub Action in `.github/workflows/deploy.yml` runs it every 30 minutes and redeploys the site, so no commits are needed.
To add or remove a source, edit `FEEDS` in `tools/fetch_news.py`.
