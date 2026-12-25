# Contributing

Thanks for wanting to add to illustrate. The aim of the project is one thing: name a thing, and get a page that shows it cut open and working, in the manner of an illustrated reference book. A change that serves that aim is welcome.

## Good things to send

- **A page that came out wrong.** Open an issue with what you asked for, the model you used, the subject file (`.json`) and a screenshot. This is the most useful report there is.
- **A new finished example.** A subject file in `examples/` for a thing the skill does not show yet.
- **A missing shape, motion or material.** If you had to write a script to draw something the build should have drawn for you, say what it was.
- **A clearer message or guide.** If a build message sent you the wrong way, quote it.

## Before you open a pull request

1. Run the tests: `py tests/run_tests.py` (or `python3`). They take several minutes and must end with `all cases pass`.
2. Build your page and look at it: `py scripts/build.py your-subject.json`, then `py scripts/look.py your-subject.html`. The page's own check should say "no problems".
3. If you changed the runtime or the scripts, rebuild the jet engine example and make sure its page looks as it did.

## Rules of the house

- **A subject is data, not code.** A subject file is plain JSON; the validator decides what is allowed. A pull request that adds a new key also adds its check, its message and a test.
- **Standard library only.** The scripts need nothing but Python; the page needs no network.
- **Facts carry a source.** Every "Did you know?" has a link and a quote that stands on that page; `py scripts/quotes.py` checks it.
- **Your own drawing and your own words.** Do not copy artwork or text from books, sites or other projects.
- **Things, not ideas.** Whole people, whole animals and abstract ideas are out of scope for now.
- **One change at a time.** A small pull request with one purpose is reviewed sooner than a large one with several.

By sending a contribution you agree that it is released under the project's [MIT licence](LICENSE).
