# Blind Assist AI — Static Website

A static landing site for the project, built with HTML + Tailwind CSS. It mirrors your mock: hero, features, demo upload, workflow, about, and contact.

## Run locally

Open `web/index.html` in a browser, or serve the folder:

```bash
python -m http.server 8000 --directory web
# open http://localhost:8000
```

Tailwind is loaded via CDN, so no build step is required.

## Backend (FastAPI) for processing
Start the API that performs detection and narration (uses your YOLO + VITS):

```bash
pip install -r requirements.txt
python server.py
```

The website will POST to `http://localhost:8001/api/process` and render the processed video + audio on the same page.

## Customize
- Edit `web/styles.css` for brand colors and components.
- `web/app.js` handles smooth scrolling, mobile menu, and video preview.

## Deploy
Upload the `web/` directory to any static host (GitHub Pages, Netlify, Vercel, S3/CloudFront).

