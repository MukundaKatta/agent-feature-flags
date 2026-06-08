"""Typed feature flag store for LLM agents.

Define named boolean flags, attach descriptions and tags, and toggle them
at runtime to gate agent behavior.

Example::

    from agent_feature_flags import AgentFeatureFlags

    flags = AgentFeatureFlags()
    flags.define("streaming", enabled=True, description="Stream tokens to client")
    flags.define("caching", enabled=False, tags=["experimental"])
    flags.define("debug_mode", enabled=False, tags=["dev"])

    if flags.is_enabled("streaming"):
        # use streaming API
        ...

    flags.enable_tagged("experimental")   # turn on all experimental flags
    flags.disable_all()                    # global kill switch
"""

from __future__ import annotations

from collections.abc import Iterator
from copy import deepcopy
from dataclasses import dataclass, field
from typing import Any


@dataclass
class FeatureFlag:
    """A named feature flag with metadata.

    Attributes:
        name:        Flag identifier.
        enabled:     Current on/off state.
        description: Human-readable description.
        tags:        List of tag strings for grouping.
        metadata:    Arbitrary extra data.
    """

    name: str
    enabled: bool = False
    description: str = ""
    tags: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)

    def has_tag(self, tag: str) -> bool:
        """``True`` if *tag* is in this flag's tag list."""
        return tag in self.tags

    def to_dict(self) -> dict[str, Any]:
        """Return flag as a plain dict."""
        return {
            "name": self.name,
            "enabled": self.enabled,
            "description": self.description,
            "tags": list(self.tags),
            "metadata": deepcopy(self.metadata),
        }


class AgentFeatureFlags:
    """Store and control named feature flags.

    Example::

        flags = AgentFeatureFlags()
        flags.define("streaming", enabled=True)
        flags.define("beta_ui", enabled=False, tags=["beta"])

        flags.is_enabled("streaming")   # True
        flags.enable_tagged("beta")
        flags.disable("streaming")
        flags.enabled_names()           # ["beta_ui"]
    """

    def __init__(self) -> None:
        self._flags: dict[str, FeatureFlag] = {}

    # ------------------------------------------------------------------
    # Define
    # ------------------------------------------------------------------

    def define(
        self,
        name: str,
        *,
        enabled: bool = False,
        description: str = "",
        tags: list[str] | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> AgentFeatureFlags:
        """Define a new feature flag.

        Raises :class:`ValueError` if *name* already exists. Use
        :meth:`define_or_replace` to overwrite.

        Args:
            name:        Flag name (unique).
            enabled:     Initial state (default ``False``).
            description: Human-readable description.
            tags:        Optional tag list for grouping.
            metadata:    Optional extra data.

        Returns:
            ``self`` for chaining.
        """
        if name in self._flags:
            raise ValueError(f"Flag {name!r} already defined; use define_or_replace()")
        self._flags[name] = FeatureFlag(
            name=name,
            enabled=enabled,
            description=description,
            tags=list(tags) if tags else [],
            metadata=deepcopy(metadata) if metadata else {},
        )
        return self

    def define_or_replace(
        self,
        name: str,
        *,
        enabled: bool = False,
        description: str = "",
        tags: list[str] | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> AgentFeatureFlags:
        """Define a flag, replacing it if it already exists.

        Returns:
            ``self`` for chaining.
        """
        self._flags[name] = FeatureFlag(
            name=name,
            enabled=enabled,
            description=description,
            tags=list(tags) if tags else [],
            metadata=deepcopy(metadata) if metadata else {},
        )
        return self

    # ------------------------------------------------------------------
    # Toggle
    # ------------------------------------------------------------------

    def enable(self, name: str) -> AgentFeatureFlags:
        """Enable a flag.

        Raises :class:`KeyError` if *name* is not defined.

        Returns:
            ``self`` for chaining.
        """
        self._get_or_raise(name).enabled = True
        return self

    def disable(self, name: str) -> AgentFeatureFlags:
        """Disable a flag.

        Raises :class:`KeyError` if *name* is not defined.

        Returns:
            ``self`` for chaining.
        """
        self._get_or_raise(name).enabled = False
        return self

    def set(self, name: str, value: bool) -> AgentFeatureFlags:
        """Set the enabled state of a flag explicitly.

        Raises :class:`KeyError` if *name* is not defined.

        Returns:
            ``self`` for chaining.
        """
        self._get_or_raise(name).enabled = bool(value)
        return self

    def enable_all(self) -> AgentFeatureFlags:
        """Enable all defined flags.

        Returns:
            ``self`` for chaining.
        """
        for flag in self._flags.values():
            flag.enabled = True
        return self

    def disable_all(self) -> AgentFeatureFlags:
        """Disable all defined flags.

        Returns:
            ``self`` for chaining.
        """
        for flag in self._flags.values():
            flag.enabled = False
        return self

    def enable_tagged(self, tag: str) -> AgentFeatureFlags:
        """Enable all flags that have *tag*.

        Returns:
            ``self`` for chaining.
        """
        for flag in self._flags.values():
            if flag.has_tag(tag):
                flag.enabled = True
        return self

    def disable_tagged(self, tag: str) -> AgentFeatureFlags:
        """Disable all flags that have *tag*.

        Returns:
            ``self`` for chaining.
        """
        for flag in self._flags.values():
            if flag.has_tag(tag):
                flag.enabled = False
        return self

    # ------------------------------------------------------------------
    # Read
    # ------------------------------------------------------------------

    def is_enabled(self, name: str) -> bool:
        """``True`` if *name* is defined and enabled.

        Returns ``False`` (rather than raising) if *name* is not defined.
        """
        flag = self._flags.get(name)
        return flag is not None and flag.enabled

    def get(self, name: str) -> FeatureFlag | None:
        """Return the :class:`FeatureFlag` for *name*, or ``None``."""
        return self._flags.get(name)

    def has(self, name: str) -> bool:
        """``True`` if a flag named *name* has been defined."""
        return name in self._flags

    def names(self) -> list[str]:
        """Sorted list of all defined flag names."""
        return sorted(self._flags)

    def enabled_names(self) -> list[str]:
        """Sorted names of all enabled flags."""
        return sorted(n for n, f in self._flags.items() if f.enabled)

    def disabled_names(self) -> list[str]:
        """Sorted names of all disabled flags."""
        return sorted(n for n, f in self._flags.items() if not f.enabled)

    def count(self) -> int:
        """Total number of defined flags."""
        return len(self._flags)

    def enabled_count(self) -> int:
        """Number of enabled flags."""
        return sum(1 for f in self._flags.values() if f.enabled)

    def filter_by_tag(self, tag: str) -> list[FeatureFlag]:
        """Return all flags that have *tag* (in sorted name order)."""
        return [
            f for n, f in sorted(self._flags.items()) if f.has_tag(tag)
        ]

    def all_tags(self) -> list[str]:
        """Sorted list of all distinct tags across all flags."""
        tags: set[str] = set()
        for flag in self._flags.values():
            tags.update(flag.tags)
        return sorted(tags)

    # ------------------------------------------------------------------
    # Remove / clear
    # ------------------------------------------------------------------

    def remove(self, name: str) -> AgentFeatureFlags:
        """Remove a flag by name (no-op if not defined).

        Returns:
            ``self`` for chaining.
        """
        self._flags.pop(name, None)
        return self

    def clear(self) -> AgentFeatureFlags:
        """Remove all flags.

        Returns:
            ``self`` for chaining.
        """
        self._flags.clear()
        return self

    # ------------------------------------------------------------------
    # Serialization
    # ------------------------------------------------------------------

    def to_dict(self) -> dict[str, Any]:
        """Return a snapshot of all flags as a plain dict.

        Keys are flag names; values are from :meth:`FeatureFlag.to_dict`.
        """
        return {name: flag.to_dict() for name, flag in sorted(self._flags.items())}

    # ------------------------------------------------------------------
    # Dunder
    # ------------------------------------------------------------------

    def __len__(self) -> int:
        return self.count()

    def __contains__(self, name: object) -> bool:
        """``True`` if a flag named *name* has been defined.

        Enables ``"streaming" in flags`` membership tests.
        """
        return name in self._flags

    def __iter__(self) -> Iterator[FeatureFlag]:
        """Iterate over the defined :class:`FeatureFlag` objects.

        Flags are yielded in sorted name order so iteration is deterministic.
        """
        for _, flag in sorted(self._flags.items()):
            yield flag

    def __repr__(self) -> str:
        return (
            f"AgentFeatureFlags(count={self.count()}, "
            f"enabled={self.enabled_count()})"
        )

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------

    def _get_or_raise(self, name: str) -> FeatureFlag:
        if name not in self._flags:
            raise KeyError(f"Flag {name!r} not defined")
        return self._flags[name]
