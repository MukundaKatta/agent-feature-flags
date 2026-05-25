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

## Methods

| Method | Description |
|--------|-------------|
| `.define(name, *, enabled, description, tags, metadata)` | Define a new flag |
| `.define_or_replace(name, ...)` | Define or overwrite a flag |
| `.enable(name)` / `.disable(name)` | Toggle a flag |
| `.set(name, value)` | Set enabled state explicitly |
| `.enable_all()` / `.disable_all()` | Bulk toggle |
| `.enable_tagged(tag)` / `.disable_tagged(tag)` | Toggle flags by tag |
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

## License

MIT
