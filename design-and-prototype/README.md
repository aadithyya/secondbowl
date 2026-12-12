# SecondBowl - UI package

This ZIP contains the complete contents of the uploaded SecondBowl UI export, plus a normalized runnable copy, brand reference boards and a project status report.

## Start here

1. Open `prototype/index.html` in a browser, or serve the package folder with a local HTTP server.
2. The screen launcher links to all 10 supplied UI screens.
3. Read `docs/SECOND BOWL PROJECT STATUS REPORT.md` (or its PDF version) for the scope, completion assessment and remaining work.

For a local server, from this directory run:

```bash
python3 -m http.server 8000
```

Then open `http://localhost:8000/prototype/`.

## What is included

- `prototype/`: 10 navigable HTML UI screens. Internal page paths were normalized because the original export's link targets did not match the filenames in the ZIP.
- `original-ui-export/`: unmodified copy of the source export.
- `brand/`: original visual reference boards.
- `docs/`: design-system file, project status report and implementation roadmap.

## Important limitation

This is a **UI prototype package**, not a complete deployable SecondBowl platform. It does not contain backend code, database schema/migrations, API services, payment credentials/integration, email/SMS delivery, production deployment configuration or automated tests. UI interactions use illustrative hard-coded data and client-side JavaScript. External internet access is needed for some fonts, icons, CSS and sample images.

No production-readiness claim is made by this package.
