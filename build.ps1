[CmdletBinding()]
param([switch]$Test)
$ErrorActionPreference = 'Stop'
Push-Location $PSScriptRoot
try {
    $python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
    if (-not (Test-Path -LiteralPath $python)) {
        python -m venv .venv
        if ($LASTEXITCODE -ne 0) { throw 'Could not create Python environment.' }
    }
    & $python -m pip install --disable-pip-version-check --quiet -r requirements-build.txt
    if ($LASTEXITCODE -ne 0) { throw 'Could not install build dependencies.' }
    javac --release 17 -encoding UTF-8 -d jvm jvm\LabTrace.java
    if ($LASTEXITCODE -ne 0) { throw 'The Java debugger helper could not be compiled.' }
    & $python tools\build_bank.py
    if ($LASTEXITCODE -ne 0) { throw 'Problem bank verification failed.' }
    & $python tools\record_internals.py
    if ($LASTEXITCODE -ne 0) { throw 'Internals example verification failed.' }
    & $python tools\record_algorithms.py
    if ($LASTEXITCODE -ne 0) { throw 'Algorithm example verification failed.' }
    & $python prepare.py
    if ($LASTEXITCODE -ne 0) { throw 'Lesson verification failed.' }
    & $python -c "from lab.window import create_app, graphic; app=create_app();assert graphic('brand',64).save('Lab.ico','ICO')"
    if ($LASTEXITCODE -ne 0) { throw 'App icon could not be generated.' }
    & $python -m PyInstaller --noconfirm --log-level WARN --windowed --onedir --name 'Java2Python Lab' --icon 'Lab.ico' --add-data 'lab/previews.json:lab' --add-data 'lab/algorithm_previews.json:lab' --add-data 'lab/bank.json:lab' --add-data 'lab/inside_previews.json:lab' --add-data 'jvm/LabTrace.class:jvm' --hidden-import concurrent.futures.thread --hidden-import asyncio --hidden-import unittest.mock --hidden-import statistics --hidden-import math --hidden-import decimal --hidden-import random --hidden-import collections --hidden-import functools --hidden-import itertools --hidden-import bisect --hidden-import heapq --hidden-import fractions --hidden-import string --hidden-import dataclasses --hidden-import re --hidden-import weakref --hidden-import threading main.py
    if ($LASTEXITCODE -ne 0) { throw 'Executable build failed.' }
    if ($Test) {
        $previous = $env:LAB_BINARY
        try {
            $env:LAB_BINARY = Join-Path $PSScriptRoot 'dist\Java2Python Lab\Java2Python Lab.exe'
            & $python -m unittest discover -s tests -v
            if ($LASTEXITCODE -ne 0) { throw 'Integration tests failed.' }
        } finally {
            $env:LAB_BINARY = $previous
        }
    }
} finally {
    Pop-Location
}
