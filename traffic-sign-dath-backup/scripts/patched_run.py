"""
Wrapper to run any script with the NVIDIA NGC torch version string normalized.
See prior version's docstring for why. Also mimics 'python script.py' semantics
by adding the target script's directory to sys.path (runpy.run_path doesn't).

Usage: python patched_run.py target_script.py [args...]
"""
import os
import sys
import runpy
import contextlib
import importlib.metadata as _im

_orig_version = _im.version


def _patched_version(name, *a, **kw):
    v = _orig_version(name, *a, **kw)
    if name == 'torch' and 'a0+' in v:
        v = v.split('a0+')[0]
    return v


_im.version = _patched_version

import torch  # noqa: E402
if 'a0+' in torch.__version__:
    torch.__version__ = torch.__version__.split('a0+')[0]

# torch 2.4 (this container's build) has `add_safe_globals` but not the
# `safe_globals` context manager (added in a later torch release). Some
# libraries (rfdetr) use it as `with torch.serialization.safe_globals([...]):`
# around torch.load. Shim it via add_safe_globals, which registers globally
# for the rest of the process instead of just the `with` block -- harmless
# here since this process only ever loads trusted local/HF checkpoints.
if not hasattr(torch.serialization, 'safe_globals'):
    @contextlib.contextmanager
    def _safe_globals_shim(globals_list):
        torch.serialization.add_safe_globals(globals_list)
        yield

    torch.serialization.safe_globals = _safe_globals_shim

target = sys.argv[1]
sys.path.insert(0, os.path.dirname(os.path.abspath(target)))
sys.argv = sys.argv[1:]
runpy.run_path(target, run_name='__main__')
