"""Tests for agent_feature_flags."""

from __future__ import annotations

import pytest

from agent_feature_flags import AgentFeatureFlags, FeatureFlag

# ---------------------------------------------------------------------------
# FeatureFlag
# ---------------------------------------------------------------------------


def test_flag_defaults():
    f = FeatureFlag(name="x")
    assert f.enabled is False
    assert f.description == ""
    assert f.tags == []
    assert f.metadata == {}


def test_flag_has_tag():
    f = FeatureFlag(name="x", tags=["beta", "experimental"])
    assert f.has_tag("beta") is True
    assert f.has_tag("stable") is False


def test_flag_to_dict():
    f = FeatureFlag(name="x", enabled=True, description="desc", tags=["a"])
    d = f.to_dict()
    assert d["name"] == "x"
    assert d["enabled"] is True
    assert d["description"] == "desc"
    assert d["tags"] == ["a"]


def test_flag_to_dict_tags_copy():
    f = FeatureFlag(name="x", tags=["a"])
    d = f.to_dict()
    d["tags"].append("mutated")
    assert f.tags == ["a"]


# ---------------------------------------------------------------------------
# Empty store
# ---------------------------------------------------------------------------


def test_empty_count():
    assert AgentFeatureFlags().count() == 0


def test_empty_names():
    assert AgentFeatureFlags().names() == []


def test_empty_enabled_names():
    assert AgentFeatureFlags().enabled_names() == []


def test_empty_len():
    assert len(AgentFeatureFlags()) == 0


def test_repr_empty():
    r = repr(AgentFeatureFlags())
    assert "count=0" in r
    assert "enabled=0" in r


# ---------------------------------------------------------------------------
# define()
# ---------------------------------------------------------------------------


def test_define_basic():
    f = AgentFeatureFlags()
    f.define("streaming")
    assert f.has("streaming")
    assert f.is_enabled("streaming") is False


def test_define_enabled_true():
    f = AgentFeatureFlags()
    f.define("streaming", enabled=True)
    assert f.is_enabled("streaming") is True


def test_define_duplicate_raises():
    f = AgentFeatureFlags().define("x")
    with pytest.raises(ValueError, match="already defined"):
        f.define("x")


def test_define_returns_self():
    f = AgentFeatureFlags()
    assert f.define("x") is f


def test_define_with_tags():
    f = AgentFeatureFlags().define("x", tags=["beta"])
    flag = f.get("x")
    assert flag is not None
    assert "beta" in flag.tags


def test_define_tags_are_copy():
    tags = ["a"]
    f = AgentFeatureFlags().define("x", tags=tags)
    tags.append("b")
    assert f.get("x").tags == ["a"]


def test_define_with_description():
    f = AgentFeatureFlags().define("x", description="My flag")
    assert f.get("x").description == "My flag"


def test_define_with_metadata():
    f = AgentFeatureFlags().define("x", metadata={"owner": "team-a"})
    assert f.get("x").metadata == {"owner": "team-a"}


# ---------------------------------------------------------------------------
# define_or_replace()
# ---------------------------------------------------------------------------


def test_define_or_replace_new():
    f = AgentFeatureFlags().define_or_replace("x", enabled=True)
    assert f.is_enabled("x") is True


def test_define_or_replace_existing():
    f = AgentFeatureFlags().define("x", enabled=False)
    f.define_or_replace("x", enabled=True)
    assert f.is_enabled("x") is True


def test_define_or_replace_returns_self():
    f = AgentFeatureFlags()
    assert f.define_or_replace("x") is f


# ---------------------------------------------------------------------------
# enable() / disable() / set()
# ---------------------------------------------------------------------------


def test_enable():
    f = AgentFeatureFlags().define("x", enabled=False)
    f.enable("x")
    assert f.is_enabled("x") is True


def test_disable():
    f = AgentFeatureFlags().define("x", enabled=True)
    f.disable("x")
    assert f.is_enabled("x") is False


def test_set_true():
    f = AgentFeatureFlags().define("x")
    f.set("x", True)
    assert f.is_enabled("x") is True


def test_set_false():
    f = AgentFeatureFlags().define("x", enabled=True)
    f.set("x", False)
    assert f.is_enabled("x") is False


def test_enable_missing_raises():
    with pytest.raises(KeyError):
        AgentFeatureFlags().enable("missing")


def test_disable_missing_raises():
    with pytest.raises(KeyError):
        AgentFeatureFlags().disable("missing")


def test_enable_returns_self():
    f = AgentFeatureFlags().define("x")
    assert f.enable("x") is f


def test_disable_returns_self():
    f = AgentFeatureFlags().define("x", enabled=True)
    assert f.disable("x") is f


# ---------------------------------------------------------------------------
# enable_all() / disable_all()
# ---------------------------------------------------------------------------


def test_enable_all():
    f = AgentFeatureFlags().define("a").define("b").define("c")
    f.enable_all()
    assert f.enabled_count() == 3


def test_disable_all():
    f = AgentFeatureFlags()
    f.define("a", enabled=True).define("b", enabled=True)
    f.disable_all()
    assert f.enabled_count() == 0


def test_enable_all_returns_self():
    f = AgentFeatureFlags()
    assert f.enable_all() is f


def test_disable_all_returns_self():
    f = AgentFeatureFlags()
    assert f.disable_all() is f


# ---------------------------------------------------------------------------
# enable_tagged() / disable_tagged()
# ---------------------------------------------------------------------------


def test_enable_tagged():
    f = AgentFeatureFlags()
    f.define("a", tags=["beta"])
    f.define("b", tags=["stable"])
    f.define("c", tags=["beta"])
    f.enable_tagged("beta")
    assert f.is_enabled("a") is True
    assert f.is_enabled("b") is False
    assert f.is_enabled("c") is True


def test_disable_tagged():
    f = AgentFeatureFlags()
    f.define("a", enabled=True, tags=["dev"])
    f.define("b", enabled=True, tags=["prod"])
    f.disable_tagged("dev")
    assert f.is_enabled("a") is False
    assert f.is_enabled("b") is True


def test_enable_tagged_no_match_is_noop():
    f = AgentFeatureFlags().define("x")
    f.enable_tagged("nonexistent")
    assert f.is_enabled("x") is False


def test_enable_tagged_returns_self():
    f = AgentFeatureFlags()
    assert f.enable_tagged("t") is f


# ---------------------------------------------------------------------------
# is_enabled() / has() / get()
# ---------------------------------------------------------------------------


def test_is_enabled_missing_returns_false():
    assert AgentFeatureFlags().is_enabled("missing") is False


def test_has_existing():
    f = AgentFeatureFlags().define("x")
    assert f.has("x") is True


def test_has_missing():
    assert AgentFeatureFlags().has("missing") is False


def test_get_existing():
    f = AgentFeatureFlags().define("x", enabled=True)
    flag = f.get("x")
    assert flag is not None
    assert flag.enabled is True


def test_get_missing_returns_none():
    assert AgentFeatureFlags().get("missing") is None


# ---------------------------------------------------------------------------
# names() / enabled_names() / disabled_names()
# ---------------------------------------------------------------------------


def test_names_sorted():
    f = AgentFeatureFlags().define("z").define("a").define("m")
    assert f.names() == ["a", "m", "z"]


def test_enabled_names():
    f = AgentFeatureFlags()
    f.define("a", enabled=True)
    f.define("b", enabled=False)
    f.define("c", enabled=True)
    assert f.enabled_names() == ["a", "c"]


def test_disabled_names():
    f = AgentFeatureFlags()
    f.define("a", enabled=True)
    f.define("b", enabled=False)
    assert f.disabled_names() == ["b"]


def test_enabled_count():
    f = AgentFeatureFlags()
    f.define("a", enabled=True)
    f.define("b", enabled=False)
    f.define("c", enabled=True)
    assert f.enabled_count() == 2


# ---------------------------------------------------------------------------
# filter_by_tag() / all_tags()
# ---------------------------------------------------------------------------


def test_filter_by_tag():
    f = AgentFeatureFlags()
    f.define("a", tags=["beta"])
    f.define("b", tags=["stable"])
    f.define("c", tags=["beta", "experimental"])
    flags = f.filter_by_tag("beta")
    assert len(flags) == 2
    assert all(fl.has_tag("beta") for fl in flags)


def test_filter_by_tag_empty():
    f = AgentFeatureFlags().define("x")
    assert f.filter_by_tag("missing") == []


def test_all_tags():
    f = AgentFeatureFlags()
    f.define("a", tags=["x", "y"])
    f.define("b", tags=["y", "z"])
    assert f.all_tags() == ["x", "y", "z"]


def test_all_tags_empty():
    assert AgentFeatureFlags().all_tags() == []


# ---------------------------------------------------------------------------
# remove() / clear()
# ---------------------------------------------------------------------------


def test_remove():
    f = AgentFeatureFlags().define("x")
    f.remove("x")
    assert not f.has("x")


def test_remove_missing_is_noop():
    f = AgentFeatureFlags().define("x")
    f.remove("nonexistent")
    assert f.count() == 1


def test_remove_returns_self():
    f = AgentFeatureFlags()
    assert f.remove("x") is f


def test_clear():
    f = AgentFeatureFlags().define("a").define("b")
    f.clear()
    assert f.count() == 0


def test_clear_returns_self():
    f = AgentFeatureFlags()
    assert f.clear() is f


# ---------------------------------------------------------------------------
# to_dict()
# ---------------------------------------------------------------------------


def test_to_dict_sorted():
    f = AgentFeatureFlags().define("z").define("a")
    d = f.to_dict()
    assert list(d.keys()) == ["a", "z"]


def test_to_dict_flag_structure():
    f = AgentFeatureFlags().define("x", enabled=True, description="D")
    d = f.to_dict()
    assert d["x"]["enabled"] is True
    assert d["x"]["description"] == "D"


# ---------------------------------------------------------------------------
# repr
# ---------------------------------------------------------------------------


def test_repr_with_entries():
    f = AgentFeatureFlags()
    f.define("a", enabled=True).define("b")
    r = repr(f)
    assert "count=2" in r
    assert "enabled=1" in r
