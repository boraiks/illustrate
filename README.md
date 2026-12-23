# illustrate

An agent skill that makes one self-contained, offline HTML page explaining how a machine works: a turnable 3D cutaway in the middle, plain labels round it, a short story in steps with a spotlight and a close-up lens, a cutaway slider, a working control, and sourced side boxes and facts with small pen and wash drawings.

The agent never writes drawing or page code. It writes one small JSON file that describes the subject; a fixed runtime draws it, and a validator refuses bad data before anything is built.

## Install

The repository root is the skill folder. Clone it into your Claude Code skills directory:

```
git clone https://github.com/boraiks/illustrate ~/.claude/skills/illustrate
```

Update with `git pull`. The only requirement is Python 3 (standard library only). Nothing is installed or downloaded.

The skill is written for and tested with Claude Code. Other agents are on the roadmap.

## Use

Ask your agent, for example:

```
illustrate a jet engine
```

The agent follows `SKILL.md`: it writes a subject file, then runs

```
python scripts/build.py subject.json -o subject.html
```

which validates the data and writes one HTML file that works without a network.

## Repository layout

- `SKILL.md` - the procedure the agent follows
- `reference/` - the data format (`spec.md`), how to describe a machine (`authoring.md`), the picture library (`library.md`)
- `assets/runtime/` - the fixed player
- `assets/three/`, `assets/fonts/` - bundled third-party files with their licences
- `scripts/` - `build.py`, `validate.py` and helpers
- `examples/` - subject files and their built pages
- `tests/` - validator cases, layout and lens checks, a fuzzer

## Tests

```
python tests/run_tests.py
```

## What it can draw today

Machines built round one main axis, lying down or standing up: jet engines, fans, pumps, small appliances, vessels with liquid inside. Also upright machines with one cylinder and a crank (petrol, diesel or steam engine, piston pump) with cams, valves and plain gears; and a submarine, its hull opened by several windows. Boxy machines (a toaster, a radio) work too, drawn more plainly from flat plates. Several cylinders, belts, bevel gears, clockwork and vehicle bodies are not supported yet, and the build says so. `reference/spec.md` has the current scope.

## Roadmap

- A site that collects finished pages, like a small encyclopedia of how things work.
- Larger pages that hold more information about a subject.
- Support for agents other than Claude Code.
- Spoken narration for the steps.

## Licence

MIT, see `LICENSE`. Bundled third-party files keep their own licences.

## Third-party

- three.js r170, MIT licence (`assets/three/LICENSE`)
- Cabin typeface, SIL Open Font License 1.1 (`assets/fonts/OFL.txt`)
