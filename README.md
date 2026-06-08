# agent-feature-flags

Typed feature flag store for LLM agents. Define named boolean flags with descriptions and tags, toggle them at runtime, and gate agent behavior cleanly.

## Install

```bash
pip install agent-feature-flags
```

## Usage

```python
from agent_feature_flags import AgentFeatureFlags

flags = AgentFeatureFlags()
flags.define("streaming", enabled=True, description="Stream tokens to client")
flags.define("caching", enabled=False, tags=["experimental"])
flags.define("debug_mode", enabled=False, tags=["dev"])

if flags.is_enabled("streaming"):
    # use streaming
    ...

flags.enable_tagged("experimental")  # turn on all experimental flags
flags.disable_all()                   # kill switch
```

The store also supports membership tests and iteration:

```python
if "streaming" in flags:           # __contains__
    ...

for flag in flags:                 # __iter__, sorted by name
    print(flag.name, flag.enabled)
```

## Methods

| Method | Description |
|--------|-------------|
| `.define(name, *, enabled, description, tags, metadata)` | Define a new flag |
| `.define_or_replace(name, ...)` | Define or overwrite a flag |
| `.enable(name)` / `.disable(name)` | Toggle a flag |
| `.set(name, value)` | Set enabled state explicitly |
| `.enable_all()` / `.disable_all()` | Bulk toggle (kill switch) |
| `.enable_tagged(tag)` | Enable all flags carrying `tag` |
| `.disable_tagged(tag)` | Disable all flags carrying `tag` |
| `.is_enabled(name)` | True if flag is defined and enabled |
| `.has(name)` | True if flag is defined |
| `.get(name)` | Return `FeatureFlag` or `None` |
| `.names()` | Sorted list of all flag names |
| `.enabled_names()` / `.disabled_names()` | Filtered name lists |
| `.count()` / `.enabled_count()` | Counts |
| `.filter_by_tag(tag)` | Flags with a given tag |
| `.all_tags()` | All distinct tags |
| `.remove(name)` / `.clear()` | Delete flags |
| `.to_dict()` | Snapshot as plain dict |

Dunder support: `len(flags)`, `name in flags`, and `for flag in flags`
(iterates `FeatureFlag` objects in sorted name order).

Most mutating methods return `self`, so calls can be chained:

```python
flags.define("a").define("b", enabled=True).enable("a")
```

## Typing

This package ships a [PEP 561](https://peps.python.org/pep-0561/) `py.typed`
marker, so type checkers such as mypy and pyright use the inline type hints
when you depend on it.

## Development

Tests use only the Python standard library (`unittest`) — no third-party test
runner is required:

```bash
python -m unittest discover -s tests
```

Linting uses [ruff](https://docs.astral.sh/ruff/):

```bash
pip install -e ".[dev]"
ruff check src tests
```

## License

MIT
