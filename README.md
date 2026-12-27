<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://boraiks.github.io/illustrate/docs/media/logo-dark.svg">
    <img src="https://boraiks.github.io/illustrate/docs/media/logo-light.svg" alt="illustrate" width="420">
  </picture>
</p>

<p align="center">An agent skill: name a machine or an organ of the body and get a page that explains it, with a drawing you can play, cut open and turn round.</p>

<p align="center"><a href="https://boraiks.github.io/illustrate/">boraiks.github.io/illustrate</a></p>

<p align="center">
  <img src="https://boraiks.github.io/illustrate/docs/media/tour.gif" alt="A tour of the petrol engine page: two steps play, a slider closes the engine and cuts it open again, two parts are picked, and the engine is turned once round">
</p>

## Gallery

Ten of the pages that come with the skill.

<table>
  <tr>
    <td width="50%"><a href="https://boraiks.github.io/illustrate/examples/petrol-engine.html"><img src="https://boraiks.github.io/illustrate/docs/media/petrol-engine.png" alt="The petrol engine page"></a><br><a href="https://boraiks.github.io/illustrate/examples/petrol-engine.html">Petrol engine</a></td>
    <td width="50%"><a href="https://boraiks.github.io/illustrate/examples/jet-engine.html"><img src="https://boraiks.github.io/illustrate/docs/media/jet-engine.png" alt="The jet engine page"></a><br><a href="https://boraiks.github.io/illustrate/examples/jet-engine.html">Jet engine</a></td>
  </tr>
  <tr>
    <td width="50%"><a href="https://boraiks.github.io/illustrate/examples/submarine.html"><img src="https://boraiks.github.io/illustrate/docs/media/submarine.png" alt="The submarine page"></a><br><a href="https://boraiks.github.io/illustrate/examples/submarine.html">Submarine</a></td>
    <td width="50%"><a href="https://boraiks.github.io/illustrate/examples/water-pump.html"><img src="https://boraiks.github.io/illustrate/docs/media/water-pump.png" alt="The water pump page"></a><br><a href="https://boraiks.github.io/illustrate/examples/water-pump.html">Water pump</a></td>
  </tr>
  <tr>
    <td width="50%"><a href="https://boraiks.github.io/illustrate/examples/blender.html"><img src="https://boraiks.github.io/illustrate/docs/media/blender.png" alt="The blender page"></a><br><a href="https://boraiks.github.io/illustrate/examples/blender.html">Blender</a></td>
    <td width="50%"><a href="https://boraiks.github.io/illustrate/examples/kettle.html"><img src="https://boraiks.github.io/illustrate/docs/media/kettle.png" alt="The electric kettle page"></a><br><a href="https://boraiks.github.io/illustrate/examples/kettle.html">Electric kettle</a></td>
  </tr>
  <tr>
    <td width="50%"><a href="https://boraiks.github.io/illustrate/examples/hair-dryer.html"><img src="https://boraiks.github.io/illustrate/docs/media/hair-dryer.png" alt="The hair dryer page"></a><br><a href="https://boraiks.github.io/illustrate/examples/hair-dryer.html">Hair dryer</a></td>
    <td width="50%"><a href="https://boraiks.github.io/illustrate/examples/ducted-fan.html"><img src="https://boraiks.github.io/illustrate/docs/media/ducted-fan.png" alt="The ducted fan page"></a><br><a href="https://boraiks.github.io/illustrate/examples/ducted-fan.html">Ducted fan</a></td>
  </tr>
  <tr>
    <td width="50%"><a href="https://boraiks.github.io/illustrate/examples/electric-drill.html"><img src="https://boraiks.github.io/illustrate/docs/media/electric-drill.png" alt="The electric drill page"></a><br><a href="https://boraiks.github.io/illustrate/examples/electric-drill.html">Electric drill</a></td>
    <td width="50%"><a href="https://boraiks.github.io/illustrate/examples/vacuum-cleaner.html"><img src="https://boraiks.github.io/illustrate/docs/media/vacuum-cleaner.png" alt="The vacuum cleaner page"></a><br><a href="https://boraiks.github.io/illustrate/examples/vacuum-cleaner.html">Vacuum cleaner</a></td>
  </tr>
</table>

## Install

Clone the repository into the skills folder of your agent (about 5 MB). The commands are the same in PowerShell on Windows and in a terminal on macOS and Linux.

Claude Code:

```
git clone --depth 1 https://github.com/boraiks/illustrate "$HOME/.claude/skills/illustrate"
```

Codex (CLI, desktop app and IDE extension):

```
git clone --depth 1 https://github.com/boraiks/illustrate "$HOME/.agents/skills/illustrate"
```

Antigravity (app, CLI and IDE):

```
git clone --depth 1 https://github.com/boraiks/illustrate "$HOME/.gemini/config/skills/illustrate"
```

Or let the `skills` installer put it into the project you are in (add `-a codex` or `-a antigravity` to choose the agent):

```
npx skills add boraiks/illustrate
```

Where a skill is uploaded as a ZIP, or may hold only so many files, take the ZIP from GitHub (Code, then Download ZIP): it leaves out the tests and holds about 110 files in 1.3 MB.

It needs Python 3 and no packages, and Chrome or Edge for the agent to look at its own page. So far it is tested with Claude models in Claude Code only; for Codex and Antigravity it follows their documented skill format, but it has not been tried there yet.

Then ask, for example:

```
illustrate a water pump
```

To start it by name, type `/illustrate a water pump` in Claude Code and Antigravity, or `$illustrate a water pump` in Codex (in the ChatGPT desktop app, `@` picks a skill). The Codex CLI may show its model only the names of skills, so there the name is the surest way.

What you may need to allow:

- **Codex** runs commands without network access by default, and may start read-only in a folder that is not under version control. Choose a mode that may write to the folder (`/permissions` in the CLI), and approve `quotes.py` (it reads web pages) and `look.py` (it opens Chrome or Edge without a window) when it asks to run them outside the sandbox.
- **Antigravity** asks before it reads a web page, and its sandbox has no network access. Approve the same two scripts when it asks. If its sandbox cannot read the skill's scripts, install the skill into the project instead.

## How to ask

- Name the thing precisely: "a two-slot toaster", "a hand-held hair dryer", "the human eye".
- Name a real example if you have one in mind; the proportions then come from it.
- Say what you want to see ("how it switches itself off") and who it is for ("for a seven-year-old").
- You can give a photograph as a hint for the outside: what the thing is, its shape, its proportions and its own colours. Nothing is traced or reconstructed from it; the inside comes from knowledge and sources.
- The layout and the colours are fixed. The machine, its steps and its words are yours to steer.

## How it works

- The agent writes one data file about the machine: its parts, its steps, its labels, and facts with their sources.
- A validator checks the file and says what to change.
- A fixed runtime draws the page. The agent writes no drawing code.
- The result is one HTML file of about 1.6 MB that works offline.

### Where the facts come from

- **What the build demands.** Every fact, side box and measured proportion names a page, its web address and a quote from it. The build refuses one without them, but does not open the page.
- **What a second script checks.** `py scripts/quotes.py subject.json` opens each address and looks for the quote there, word for word. It reports a quote that is missing and a page it could not read.
- **What no script checks.** Whether the quote really supports the sentence is left to you. A fact has its link on the page, and the page's Sources list shows every source with its quote, those of the side boxes and proportions too, under what the drawing simplifies. The labels and steps carry no source.

## What it can draw today

Any thing you can name, cut open: it needs no finished example to copy.

- **Machines and tools.** Engines, pumps, drills, fans, a submarine, and also a camera, a door lock, a pendulum clock, a sewing machine, a music box, a stapler, a toaster, a hand drill.
- **Moving parts that drive one another.** Gears that mesh, belts, cranks and rods, springs, an escapement, a worm, pins that pluck; the build works out the timing.
- **Organs and joints.** The eye and the heart come as finished examples; a kidney, a lung, a tooth, a knee or an elbow is drawn from its starter. Joints are the weakest kind so far.
- **Things you set by hand.** A throttle on an engine, a pace on the heart, a slider that bends a knee or pushes a key into a lock.

A page holds one machine or one organ, with about ten to fifteen named parts, in the manner of a book cutaway and not of an engineering model. A jet engine fits well; a very large thing, such as a space station or a whole car, comes out coarse, so ask for one part or one system of it at a time.

It draws things, not ideas, and no whole people or animals. A page takes a capable model several builds, usually ten to twenty-five minutes. [`reference/spec.md`](reference/spec.md) has the full list.

## Roadmap

- A site that collects finished pages, like a small encyclopedia of how things work.
- Larger pages that hold more information about a subject.
- Abstract ideas explained through something concrete you can see working.
- Trying the skill in Codex and Antigravity, which it now installs into.
- Spoken narration for the steps.

## Contributing

Issues and pull requests are welcome; a page that came out wrong is the most useful report. See [CONTRIBUTING.md](CONTRIBUTING.md).

## Licence

[MIT](LICENSE). Bundled: three.js ([MIT](assets/three/LICENSE)) and the Cabin typeface ([OFL 1.1](assets/fonts/OFL.txt)).
