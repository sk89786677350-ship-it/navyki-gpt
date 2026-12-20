---
name: graphify
description: Build an offline code map for architecture, cross-module dependencies, onboarding and multi-step call flows. Use proactively when a diagram clarifies several modules; use source search for small changes.
---

# Graphify, local code only

On Lenovo the interpreter is D:\Вайбкодинг\_GLOBAL\Graphify\venv\Scripts\python.exe. Use the sibling file run-offline.py in this skill directory.

Invoke the interpreter with -B -X utf8, then the script, --project PROJECT, --output NEW_JSON and a list of individual source files relative to PROJECT. Choose only necessary files after checking they contain no secrets or customer data. Do not index a drive, read private configs, use hosted models, enable watchers, hooks, MCP, or publish graphs. Put results in a local user-approved project location or temporary workspace.

Verify the key relationships against actual source lines. A missing edge does not prove there is no connection. Show a short plain-language flow with the verified links and clearly mark gaps.
