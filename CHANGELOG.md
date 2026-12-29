# Changelog

Newest first.

## Unreleased

- Turning a page is steadier: surfaces lying in one place no longer show by turns, outlines no longer hop, and thin vessels no longer break into dots.
- `fibres`: the direction of a muscle's fibres (`along`, `round`, `slant`).
- `wave`: a squeeze that travels along a hollow body, and food that follows it.
- `opaque`: a cut body that hides what passes behind it.
- Label lines stay on their parts when a body swells or empties. `look.py --lever` sets a control for a picture.
- The petrol engine example shows its left cam wheel on the opening page.
- A tall machine is framed in the layout that draws it larger.
- Short flows show, and a close-up shows each thing as the drawing does at that step.
- With the cutaway shut, the label of a covered part is pale and has no line.
- `coffee` and `coffee-grounds`: materials that stay dark where they are cut.
- The scripts print any letter on Windows, also into a file or pipe.
- Tried once in the Antigravity CLI with a Gemini model.

## 0.3.0 - 2026-12-28

- Pages in the language the person asks in. The page's own words come in English, Chinese, Spanish, Hindi, Portuguese, French, Russian, Japanese, German and Turkish; for another language the subject file brings them (`meta.words`). None has been checked by a native speaker yet.
- The petrol engine example is corrected and redrawn, now with its fuel tank, carburettor and ignition coil, in six steps.
- `simplified`: one to three sentences on what a drawing leaves out, enlarges or only estimates, shown at the top of the page's Sources.
- Where Chrome or Edge is installed, the build opens the finished page once and fails if the page stops with an error (`--unopened` leaves this out).
- Five more pages of the body on the site: brain, spine, skin, stomach and liver. The gallery shows machines and the body apart.
- `tests/test_package.py` and a check on GitHub that builds the examples.

## 0.2.0 - 2026-12-27

- Every source carries a quote, and a page lists all its sources with their quotes. `scripts/quotes.py` looks for each quote on its page.
- `reference/measures.json`: sizes, proportions and movements of the human body from published studies. `scripts/measures.py` prints them, and the build compares organs and joints with them.
- The ZIP from GitHub leaves out the tests and holds fewer than 200 files.

## 0.1.0 - 2026-12-23

- First public version: a subject file in JSON, a build that checks it, and one offline page with a drawing to play, cut open and turn round. It draws machines.
