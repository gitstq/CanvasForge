# Contributing to CanvasForge

Thanks for your interest in improving CanvasForge! This document explains how
to set up a development environment and the conventions we follow.

## Development setup

CanvasForge has **zero runtime dependencies** and needs only Python 3.8+.

```bash
git clone https://github.com/gitstq/CanvasForge.git
cd CanvasForge
python3 -m unittest discover -s tests -v
```

No installation is required to run from source. For an editable install:

```bash
pip install -e .
```

## Running the tests

```bash
python3 -m unittest discover -s tests -v
```

Please add tests for any new feature or bug fix and make sure the full suite
passes before opening a pull request.

## Code style

- Follow [PEP 8](https://peps.python.org/pep-0008/); keep lines under 100 chars.
- Use type hints on public functions and methods.
- All transforms must be **pure** (never mutate their input) and **deterministic**.
- Add a short docstring to every public module, class and function.
- Do not introduce third-party runtime dependencies.

## Commit convention

We follow the [Angular commit convention](https://www.conventionalcommits.org/):

| Type       | Use for |
|------------|---------|
| `feat`     | A new feature |
| `fix`      | A bug fix |
| `docs`     | Documentation only |
| `test`     | Adding or fixing tests |
| `refactor` | Code change that neither fixes a bug nor adds a feature |
| `perf`     | Performance improvement |
| `chore`    | Build process or auxiliary tooling |

Example: `feat(graph): add cycle enumeration`

## Pull requests

1. Fork the repository and create a topic branch.
2. Make your change with tests and documentation.
3. Ensure `python3 -m unittest discover -s tests` passes.
4. Open a pull request describing *what* and *why*.

## Reporting issues

When reporting a bug, include the JSON Canvas file (or a minimal reproduction),
the command you ran, the expected result, and the actual result. Please mention
your Python version.
