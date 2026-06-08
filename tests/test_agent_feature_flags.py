"""Test suite for agent_feature_flags.

Written against the Python standard-library ``unittest`` framework so the
package can be tested with no third-party dependencies::

    python3 -m unittest discover -s tests
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

# Make the ``src/`` layout package importable when the suite is run in place
# (``python3 -m unittest discover -s tests``) without installing the package.
_SRC = Path(__file__).resolve().parent.parent / "src"
if _SRC.is_dir() and str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from agent_feature_flags import AgentFeatureFlags, FeatureFlag  # noqa: E402


class FeatureFlagTests(unittest.TestCase):
    def test_defaults(self) -> None:
        f = FeatureFlag(name="x")
        self.assertFalse(f.enabled)
        self.assertEqual(f.description, "")
        self.assertEqual(f.tags, [])
        self.assertEqual(f.metadata, {})

    def test_has_tag(self) -> None:
        f = FeatureFlag(name="x", tags=["beta", "experimental"])
        self.assertTrue(f.has_tag("beta"))
        self.assertFalse(f.has_tag("stable"))

    def test_to_dict(self) -> None:
        f = FeatureFlag(name="x", enabled=True, description="desc", tags=["a"])
        d = f.to_dict()
        self.assertEqual(d["name"], "x")
        self.assertTrue(d["enabled"])
        self.assertEqual(d["description"], "desc")
        self.assertEqual(d["tags"], ["a"])

    def test_to_dict_tags_are_copy(self) -> None:
        f = FeatureFlag(name="x", tags=["a"])
        d = f.to_dict()
        d["tags"].append("mutated")
        self.assertEqual(f.tags, ["a"])

    def test_to_dict_metadata_is_deep_copy(self) -> None:
        f = FeatureFlag(name="x", metadata={"nested": {"k": 1}})
        d = f.to_dict()
        d["metadata"]["nested"]["k"] = 999
        self.assertEqual(f.metadata, {"nested": {"k": 1}})


class EmptyStoreTests(unittest.TestCase):
    def test_count(self) -> None:
        self.assertEqual(AgentFeatureFlags().count(), 0)

    def test_names(self) -> None:
        self.assertEqual(AgentFeatureFlags().names(), [])

    def test_enabled_names(self) -> None:
        self.assertEqual(AgentFeatureFlags().enabled_names(), [])

    def test_len(self) -> None:
        self.assertEqual(len(AgentFeatureFlags()), 0)

    def test_repr(self) -> None:
        r = repr(AgentFeatureFlags())
        self.assertIn("count=0", r)
        self.assertIn("enabled=0", r)


class DefineTests(unittest.TestCase):
    def test_basic(self) -> None:
        f = AgentFeatureFlags()
        f.define("streaming")
        self.assertTrue(f.has("streaming"))
        self.assertFalse(f.is_enabled("streaming"))

    def test_enabled_true(self) -> None:
        f = AgentFeatureFlags().define("streaming", enabled=True)
        self.assertTrue(f.is_enabled("streaming"))

    def test_duplicate_raises(self) -> None:
        f = AgentFeatureFlags().define("x")
        with self.assertRaises(ValueError):
            f.define("x")

    def test_returns_self(self) -> None:
        f = AgentFeatureFlags()
        self.assertIs(f.define("x"), f)

    def test_with_tags(self) -> None:
        flag = AgentFeatureFlags().define("x", tags=["beta"]).get("x")
        assert flag is not None
        self.assertIn("beta", flag.tags)

    def test_tags_are_copy(self) -> None:
        tags = ["a"]
        f = AgentFeatureFlags().define("x", tags=tags)
        tags.append("b")
        flag = f.get("x")
        assert flag is not None
        self.assertEqual(flag.tags, ["a"])

    def test_with_description(self) -> None:
        flag = AgentFeatureFlags().define("x", description="My flag").get("x")
        assert flag is not None
        self.assertEqual(flag.description, "My flag")

    def test_with_metadata(self) -> None:
        flag = AgentFeatureFlags().define("x", metadata={"owner": "team-a"}).get("x")
        assert flag is not None
        self.assertEqual(flag.metadata, {"owner": "team-a"})

    def test_metadata_is_copy(self) -> None:
        meta = {"owner": "team-a"}
        f = AgentFeatureFlags().define("x", metadata=meta)
        meta["owner"] = "team-b"
        flag = f.get("x")
        assert flag is not None
        self.assertEqual(flag.metadata, {"owner": "team-a"})


class DefineOrReplaceTests(unittest.TestCase):
    def test_new(self) -> None:
        f = AgentFeatureFlags().define_or_replace("x", enabled=True)
        self.assertTrue(f.is_enabled("x"))

    def test_existing(self) -> None:
        f = AgentFeatureFlags().define("x", enabled=False)
        f.define_or_replace("x", enabled=True)
        self.assertTrue(f.is_enabled("x"))

    def test_returns_self(self) -> None:
        f = AgentFeatureFlags()
        self.assertIs(f.define_or_replace("x"), f)


class ToggleTests(unittest.TestCase):
    def test_enable(self) -> None:
        f = AgentFeatureFlags().define("x", enabled=False)
        f.enable("x")
        self.assertTrue(f.is_enabled("x"))

    def test_disable(self) -> None:
        f = AgentFeatureFlags().define("x", enabled=True)
        f.disable("x")
        self.assertFalse(f.is_enabled("x"))

    def test_set_true(self) -> None:
        f = AgentFeatureFlags().define("x")
        f.set("x", True)
        self.assertTrue(f.is_enabled("x"))

    def test_set_false(self) -> None:
        f = AgentFeatureFlags().define("x", enabled=True)
        f.set("x", False)
        self.assertFalse(f.is_enabled("x"))

    def test_enable_missing_raises(self) -> None:
        with self.assertRaises(KeyError):
            AgentFeatureFlags().enable("missing")

    def test_disable_missing_raises(self) -> None:
        with self.assertRaises(KeyError):
            AgentFeatureFlags().disable("missing")

    def test_set_missing_raises(self) -> None:
        with self.assertRaises(KeyError):
            AgentFeatureFlags().set("missing", True)

    def test_enable_returns_self(self) -> None:
        f = AgentFeatureFlags().define("x")
        self.assertIs(f.enable("x"), f)


class BulkToggleTests(unittest.TestCase):
    def test_enable_all(self) -> None:
        f = AgentFeatureFlags().define("a").define("b").define("c")
        f.enable_all()
        self.assertEqual(f.enabled_count(), 3)

    def test_disable_all(self) -> None:
        f = AgentFeatureFlags()
        f.define("a", enabled=True).define("b", enabled=True)
        f.disable_all()
        self.assertEqual(f.enabled_count(), 0)

    def test_enable_all_returns_self(self) -> None:
        f = AgentFeatureFlags()
        self.assertIs(f.enable_all(), f)


class TaggedToggleTests(unittest.TestCase):
    def test_enable_tagged(self) -> None:
        f = AgentFeatureFlags()
        f.define("a", tags=["beta"])
        f.define("b", tags=["stable"])
        f.define("c", tags=["beta"])
        f.enable_tagged("beta")
        self.assertTrue(f.is_enabled("a"))
        self.assertFalse(f.is_enabled("b"))
        self.assertTrue(f.is_enabled("c"))

    def test_disable_tagged(self) -> None:
        f = AgentFeatureFlags()
        f.define("a", enabled=True, tags=["dev"])
        f.define("b", enabled=True, tags=["prod"])
        f.disable_tagged("dev")
        self.assertFalse(f.is_enabled("a"))
        self.assertTrue(f.is_enabled("b"))

    def test_enable_tagged_no_match_is_noop(self) -> None:
        f = AgentFeatureFlags().define("x")
        f.enable_tagged("nonexistent")
        self.assertFalse(f.is_enabled("x"))

    def test_disable_tagged_returns_self(self) -> None:
        f = AgentFeatureFlags()
        self.assertIs(f.disable_tagged("t"), f)


class ReadTests(unittest.TestCase):
    def test_is_enabled_missing_returns_false(self) -> None:
        self.assertFalse(AgentFeatureFlags().is_enabled("missing"))

    def test_has(self) -> None:
        f = AgentFeatureFlags().define("x")
        self.assertTrue(f.has("x"))
        self.assertFalse(f.has("missing"))

    def test_get(self) -> None:
        f = AgentFeatureFlags().define("x", enabled=True)
        flag = f.get("x")
        assert flag is not None
        self.assertTrue(flag.enabled)

    def test_get_missing_returns_none(self) -> None:
        self.assertIsNone(AgentFeatureFlags().get("missing"))

    def test_names_sorted(self) -> None:
        f = AgentFeatureFlags().define("z").define("a").define("m")
        self.assertEqual(f.names(), ["a", "m", "z"])

    def test_enabled_names(self) -> None:
        f = AgentFeatureFlags()
        f.define("a", enabled=True)
        f.define("b", enabled=False)
        f.define("c", enabled=True)
        self.assertEqual(f.enabled_names(), ["a", "c"])

    def test_disabled_names(self) -> None:
        f = AgentFeatureFlags()
        f.define("a", enabled=True)
        f.define("b", enabled=False)
        self.assertEqual(f.disabled_names(), ["b"])

    def test_enabled_count(self) -> None:
        f = AgentFeatureFlags()
        f.define("a", enabled=True)
        f.define("b", enabled=False)
        f.define("c", enabled=True)
        self.assertEqual(f.enabled_count(), 2)


class TagQueryTests(unittest.TestCase):
    def test_filter_by_tag(self) -> None:
        f = AgentFeatureFlags()
        f.define("a", tags=["beta"])
        f.define("b", tags=["stable"])
        f.define("c", tags=["beta", "experimental"])
        flags = f.filter_by_tag("beta")
        self.assertEqual(len(flags), 2)
        self.assertTrue(all(fl.has_tag("beta") for fl in flags))

    def test_filter_by_tag_sorted_order(self) -> None:
        f = AgentFeatureFlags()
        f.define("z", tags=["t"])
        f.define("a", tags=["t"])
        self.assertEqual([fl.name for fl in f.filter_by_tag("t")], ["a", "z"])

    def test_filter_by_tag_empty(self) -> None:
        f = AgentFeatureFlags().define("x")
        self.assertEqual(f.filter_by_tag("missing"), [])

    def test_all_tags(self) -> None:
        f = AgentFeatureFlags()
        f.define("a", tags=["x", "y"])
        f.define("b", tags=["y", "z"])
        self.assertEqual(f.all_tags(), ["x", "y", "z"])

    def test_all_tags_empty(self) -> None:
        self.assertEqual(AgentFeatureFlags().all_tags(), [])


class RemoveClearTests(unittest.TestCase):
    def test_remove(self) -> None:
        f = AgentFeatureFlags().define("x")
        f.remove("x")
        self.assertFalse(f.has("x"))

    def test_remove_missing_is_noop(self) -> None:
        f = AgentFeatureFlags().define("x")
        f.remove("nonexistent")
        self.assertEqual(f.count(), 1)

    def test_clear(self) -> None:
        f = AgentFeatureFlags().define("a").define("b")
        f.clear()
        self.assertEqual(f.count(), 0)

    def test_clear_returns_self(self) -> None:
        f = AgentFeatureFlags()
        self.assertIs(f.clear(), f)


class SerializationTests(unittest.TestCase):
    def test_to_dict_sorted(self) -> None:
        f = AgentFeatureFlags().define("z").define("a")
        self.assertEqual(list(f.to_dict().keys()), ["a", "z"])

    def test_to_dict_flag_structure(self) -> None:
        f = AgentFeatureFlags().define("x", enabled=True, description="D")
        d = f.to_dict()
        self.assertTrue(d["x"]["enabled"])
        self.assertEqual(d["x"]["description"], "D")


class DunderTests(unittest.TestCase):
    def test_len(self) -> None:
        f = AgentFeatureFlags().define("a").define("b")
        self.assertEqual(len(f), 2)

    def test_repr_with_entries(self) -> None:
        f = AgentFeatureFlags()
        f.define("a", enabled=True).define("b")
        r = repr(f)
        self.assertIn("count=2", r)
        self.assertIn("enabled=1", r)

    def test_contains_true(self) -> None:
        f = AgentFeatureFlags().define("streaming")
        self.assertIn("streaming", f)

    def test_contains_false(self) -> None:
        f = AgentFeatureFlags().define("streaming")
        self.assertNotIn("missing", f)

    def test_iter_yields_flags_in_sorted_order(self) -> None:
        f = AgentFeatureFlags().define("z").define("a").define("m")
        names = [flag.name for flag in f]
        self.assertEqual(names, ["a", "m", "z"])

    def test_iter_yields_feature_flag_instances(self) -> None:
        f = AgentFeatureFlags().define("x", enabled=True)
        flags = list(f)
        self.assertEqual(len(flags), 1)
        self.assertIsInstance(flags[0], FeatureFlag)
        self.assertTrue(flags[0].enabled)

    def test_iter_empty(self) -> None:
        self.assertEqual(list(AgentFeatureFlags()), [])


class ChainingScenarioTests(unittest.TestCase):
    """End-to-end scenario exercising the documented README workflow."""

    def test_readme_workflow(self) -> None:
        flags = AgentFeatureFlags()
        flags.define("streaming", enabled=True, description="Stream tokens")
        flags.define("caching", enabled=False, tags=["experimental"])
        flags.define("debug_mode", enabled=False, tags=["dev"])

        self.assertTrue(flags.is_enabled("streaming"))

        flags.enable_tagged("experimental")
        self.assertTrue(flags.is_enabled("caching"))

        flags.disable_all()
        self.assertEqual(flags.enabled_count(), 0)
        self.assertEqual(flags.count(), 3)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
