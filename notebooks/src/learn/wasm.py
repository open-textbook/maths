"""Run a committed otkd kernel from Python, so a notebook uses the page's own engine.

The kernel directory is the one the book ships (`models/<name>/kernel/`): `kernel.json` is
the layout and `kernel.wasm` the module. The module is instantiated directly, with no
JavaScript, so the numbers here come from the same bytes a browser loads. Every block is an
`f64` slice of one arena addressed through the exported `MEM` global.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping, Sequence

import numpy as np
import wasmtime


@dataclass(frozen=True)
class Frame:
    """One solved pose: the unknowns, every world point, and the residual."""

    residual: float
    q: np.ndarray
    world: dict[str, np.ndarray]

    def point(self, name: str) -> np.ndarray:
        return self.world[name]


class Kernel:
    """A generated `otkd-kernel-2` module, addressed by the block names in its manifest."""

    def __init__(self, directory: str | Path) -> None:
        self.directory = Path(directory)
        self.manifest: dict[str, Any] = json.loads(
            (self.directory / "kernel.json").read_text(encoding="utf-8")
        )
        self.store = wasmtime.Store()
        module = wasmtime.Module.from_file(
            self.store.engine, str(self.directory / "kernel.wasm")
        )
        self.instance = wasmtime.Instance(self.store, module, [])
        self.exports = self.instance.exports(self.store)
        self.memory = self.exports["memory"]
        self.base = int(self.exports["MEM"].value(self.store))
        self.layout: dict[str, int] = self.manifest["layout"]["sizes"]
        self.offsets: dict[str, int] = self.manifest["layout"]["offsets"]
        self.posed = False

    def _read(self, block: str) -> np.ndarray:
        size = self.layout[block]
        start = self.base + 8 * self.offsets[block]
        raw = self.memory.read(self.store, start, start + 8 * size)
        return np.frombuffer(raw, dtype="<f8").copy()

    def _write(self, block: str, values: Sequence[float]) -> None:
        expected = self.layout[block]
        if len(values) != expected:
            raise ValueError(f"block {block!r} expects {expected} values, got {len(values)}")
        payload = np.asarray(values, dtype="<f8").tobytes()
        start = self.base + 8 * self.offsets[block]
        self.memory.write(self.store, payload, start)

    def geometry(
        self,
        points: Mapping[str, Sequence[float]] | None = None,
        axes: Mapping[str, Sequence[float]] | None = None,
        numbers: Sequence[float | None] | None = None,
    ) -> int:
        """Write raw geometry and let the kernel complete its frames; 0 means accepted."""
        default = self.manifest["default_geometry"]
        points = default["points"] | dict(points or {})
        axes = default["axes"] | dict(axes or {})
        numbers = list(default["numbers"] if numbers is None else numbers)
        self._write("pts", [v for name in self.manifest["points"] for v in points[name]])
        self._write("axs", [v for name in self.manifest["axes"] for v in axes[name]])
        self._write("num", [np.nan if v is None else v for v in numbers])
        if "ld" in self.layout:
            self.set_loads([load["force"] for load in self.manifest.get("loads", [])])
        self.posed = False
        return int(self.exports["pack"](self.store))

    def set_loads(self, loads: Sequence[Sequence[float]]) -> None:
        """Set the applied loads, three numbers per load: x, y, z in newtons."""
        if "ld" not in self.layout:
            raise ValueError("this kernel has no load slots")
        self._write("ld", [float(v) for load in loads for v in load])

    def _drive(self, drive: Mapping[str, float] | Sequence[float]) -> list[float]:
        names = self.manifest["drive"]
        if not isinstance(drive, Mapping):
            return [float(v) for v in drive]
        unknown = sorted(set(drive) - set(names))
        if unknown:
            raise KeyError(f"unknown drive(s) {unknown}; expected subset of {names}")
        values = self._read("t")
        for i, name in enumerate(names):
            if name in drive:
                values[i] = float(drive[name])
        return values.tolist()

    def solve(
        self,
        drive: Mapping[str, float] | Sequence[float],
        *,
        iterations: int = 80,
        reset: bool = False,
    ) -> Frame:
        """Solve from the last pose, which keeps a slider on one assembly branch."""
        if reset or not self.posed:
            self.exports["design"](self.store)
            self.posed = True
        self._write("t", self._drive(drive))
        residual = float(self.exports["solve"](self.store, iterations))
        self.exports["world"](self.store)
        names = self.manifest["points"]
        block = self._read("world").reshape(len(names), 3)
        return Frame(
            residual=residual,
            q=self._read("q"),
            world={name: block[i].copy() for i, name in enumerate(names)},
        )
