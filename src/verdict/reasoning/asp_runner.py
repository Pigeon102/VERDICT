"""Run clingo on asp/zone.lp + ontology facts + regulation facts.

Returns the zone (or abstention with its reason) per regulation. Needs the
`asp` extra (pip install clingo); import is lazy so the rest of the package
works without it.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple, Union

PathLike = Union[str, Path]


@dataclass
class ZoneResult:
    regulation: str
    zone: Optional[Tuple[float, float]] = None     # (s_start, s_end) metres; s_end None = open
    end_event: Optional[str] = None
    abstain: List[str] = field(default_factory=list)
    suppressed: bool = False                       # asp/priority.lp: another regulation prevails as a whole
    overridden_on: List[Tuple[str, str]] = field(default_factory=list)   # (aspect, by regulation)

    @property
    def decided(self) -> bool:
        return not self.abstain and self.zone is not None


def solve(programs: Iterable[PathLike], facts: Iterable[str], consts: Optional[Dict[str, int]] = None) -> List[str]:
    """Symbols (as strings) of the first model. `consts` override #const values (e.g. conf_min)."""
    import clingo

    args = ["--warn=none"] + [f"--const={k}={v}" for k, v in (consts or {}).items()]
    ctl = clingo.Control(args)
    for p in programs:
        ctl.load(str(p))
    ctl.add("base", [], "\n".join(facts))
    ctl.ground([("base", [])])
    out: List[str] = []
    ctl.solve(on_model=lambda m: out.extend(str(s) for s in m.symbols(shown=True)))
    return out


def _args(sym: str) -> List[str]:
    inner = sym[sym.index("(") + 1:-1]
    return [a.strip().strip('"') for a in inner.split(",")]


def interpret(symbols: Iterable[str], s_scale: int = 10) -> Dict[str, ZoneResult]:
    res: Dict[str, ZoneResult] = {}

    def get(r: str) -> ZoneResult:
        return res.setdefault(r, ZoneResult(r))

    for sym in symbols:
        name = sym.split("(", 1)[0]
        a = _args(sym)
        if name == "zone":
            get(a[0]).zone = (int(a[1]) / s_scale, int(a[2]) / s_scale)
        elif name == "zone_open":
            get(a[0]).zone = (int(a[1]) / s_scale, None)  # type: ignore[assignment]
        elif name == "zone_end_event":
            get(a[0]).end_event = a[1]
        elif name == "abstain":
            get(a[0]).abstain.append(a[1])
        elif name == "suppressed":
            get(a[0]).suppressed = True
        elif name == "prevails_on":
            get(a[1]).overridden_on.append((a[2], a[0]))
    return res


def run(facts: List[str], zone_lp: PathLike, ontology_facts: PathLike, s_scale: int = 10,
        consts: Optional[Dict[str, int]] = None, extra: Iterable[PathLike] = ()) -> Dict[str, ZoneResult]:
    """extra: more rule files solved together with zone.lp, e.g. asp/priority.lp."""
    return interpret(solve([zone_lp, ontology_facts, *extra], facts, consts), s_scale)
