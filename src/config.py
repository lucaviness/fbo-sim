"""Load config.yaml. Every entry is {value, units, source}; code only sees values.

Cfg gives attribute access:  cfg.demand.fbo_share  ->  0.5
cfg.override({"demand.demand_mult": 1.2}) returns a modified copy (used for sensitivity runs).
cfg.assumption_table() prints every parameter with its source tag for team review.
"""
import copy
import os
import yaml

DEFAULT_PATH = os.path.join(os.path.dirname(__file__), "..", "config.yaml")
VALID_SOURCES = {"DATA", "PUBLISHED", "ASSUMPTION"}


def _is_leaf(d):
    return isinstance(d, dict) and "value" in d and "source" in d


class Cfg:
    def __init__(self, raw):
        self._raw = raw

    def __getattr__(self, name):
        node = self._raw[name]
        return node["value"] if _is_leaf(node) else Cfg(node)

    def leaves(self, prefix=""):
        for k, v in self._raw.items():
            path = f"{prefix}{k}"
            if _is_leaf(v):
                yield path, v
            else:
                yield from Cfg(v).leaves(path + ".")

    def override(self, changes):
        raw = copy.deepcopy(self._raw)
        for path, val in changes.items():
            node = raw
            parts = path.split(".")
            for p in parts[:-1]:
                node = node[p]
            node[parts[-1]]["value"] = val
        return Cfg(raw)

    def assumption_table(self):
        rows = ["| parameter | value | units | source |", "|---|---|---|---|"]
        for path, leaf in self.leaves():
            rows.append(f"| {path} | {leaf['value']} | {leaf['units']} | {leaf['source']} |")
        return "\n".join(rows)


def load_config(path=DEFAULT_PATH):
    with open(path) as f:
        raw = yaml.safe_load(f)
    cfg = Cfg(raw)
    for p, leaf in cfg.leaves():
        if str(leaf["source"]).split(":")[0].strip() not in VALID_SOURCES:
            raise ValueError(f"{p}: source must be one of {VALID_SOURCES}")
    return cfg
