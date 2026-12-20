"""Compile test doubles with system Mono or an installed Unity Mono toolchain."""
import os
from pathlib import Path
import shutil
import subprocess


def toolchain():
    compiler = shutil.which('mcs') or shutil.which('csc')
    runner = shutil.which('mono')
    if compiler and runner:
        return [compiler], runner
    candidates = []
    if os.environ.get('UNITY_MONO_ROOT'):
        candidates.append(Path(os.environ['UNITY_MONO_ROOT']))
    candidates.extend(sorted((Path.home() / 'Unity/Hub/Editor').glob('*/Editor/Data/MonoBleedingEdge')))
    for root in candidates:
        runner = root / 'bin/mono'
        compiler = root / 'lib/mono/4.5/csc.exe'
        if runner.exists() and compiler.exists():
            return [str(runner), str(compiler)], str(runner)
    raise SystemExit('Install mono-mcs/mono-runtime, or set UNITY_MONO_ROOT to Unity MonoBleedingEdge.')


def compile_csharp(target, sources):
    compiler, _ = toolchain()
    subprocess.run(compiler + ['-nologo', '-warn:0', '-out:' + str(target)] + [str(p) for p in sources], check=True)


def run_csharp(target, *args, timeout=30):
    _, runner = toolchain()
    subprocess.run([runner, str(target), *args], check=True, timeout=timeout)
