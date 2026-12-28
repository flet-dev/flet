---
title: "Introduction"
---

# Flet Studio

[Flet Studio](https://studio.flet.dev/?utm_source=flet.dev&utm_medium=docs&utm_campaign=studio) is an agentic workspace for
building cross-platform apps in Python. Write code yourself or work with an AI
agent, run your app alongside the editor, and share it with a link. No local
installation is required.

## Highlights

- **AI-assisted development.** Describe an app, ask for a feature, or get help
  fixing a bug. The agent can read and edit project files, run and check your app,
  and its activity list shows code changes as inline diffs. See [AI agent](agent/index.md).
- **A browser IDE.** Edit Python, manage files in multi-file projects, and restore
  previous versions. Sign in to save your projects and access them across devices.
- **Live preview.** Run your app next to the editor and try out changes as you
  build, without setting up Flet on your machine.
- **A backend for your app.** Turn Cloud on and your app has a shared database that
  updates live, sign-in, file storage and AI, with no server to run and no API keys.
  See [Cloud](cloud/index.md).
- **Examples you can make your own.** Browse the
  [gallery](https://studio.flet.dev/gallery?utm_source=flet.dev&utm_medium=docs&utm_campaign=studio) of 500+ examples, templates, and apps.
  Open an example, fork it, and adapt it to your idea.
- **Sharing.** Share public apps with a link so others can run them and explore
  the code.
- **Private projects.** Keep your apps and source code private while you work
  (Creator plan).
- **GitHub.** Keep an app in a GitHub repository: push from your computer, and
  every change made in Studio is committed back. See [GitHub sync](github.md).
- **Cloud packaging and publishing.** Build your app for Windows, macOS, Linux,
  Android, iOS and the web in the cloud, without a local build environment, and
  publish it to Google Play, the App Store and TestFlight, the Mac App Store, the
  Microsoft Store, or its own [download page](publishing/download-page.md). See
  [Publishing](publishing/index.md).

See [what's new](whats-new.md) for the latest improvements.

## How it works

1. **Start with an idea or an example.** Open Studio to try Flet, or browse the
   gallery and open an app. Sign in to save your own work and use AI assistance.
2. **Write code or ask the agent.** Edit project files directly, or describe what
   you want the AI agent to build or change. Review its edits and iterate with
   follow-up instructions.
3. **Run and check your app.** The preview runs your Python code in the browser
   using [Pyodide](https://pyodide.org/), a version of CPython compiled to
   WebAssembly. Test the result alongside your code and make further changes.
4. **Save, revisit, and share.** Keep working on your saved project, restore an
   earlier version when needed, or share a public app's link with others.

### Where your code runs

Your app's Python code executes in the browser, not on Flet Studio's servers.
It uses the same browser-based Flet runtime as a
[published static Flet website](../publish/web/static-website/index.md).

Studio's hosted services handle accounts, project files, version history, billing,
AI assistance, cloud builds and publishing, and GitHub sync. Apps that use
[Cloud](cloud/index.md) keep their shared data on a server. When you use the AI agent, your prompts, conversation history,
and relevant project context are sent to AI model providers to generate a
response. Running an app preview and using the AI agent are separate operations;
browser-based execution does not mean all project data stays on your device.
See the [Privacy Policy](privacy-policy.md) for details.

## Frequently asked questions

### Do I need an account or a paid plan?

You can try Studio and run shared public apps without an account. Sign in to save
projects, use the AI agent and build your apps. Explorer is free: 500 credits a
month for the agent, builds and Cloud, the Pro agent, Cloud for 2 apps, and builds for
Android, iOS (your own devices), web, Windows, macOS and Linux. Creator gives you 15,000
credits a month, Cloud for every app, private apps, publishing to Google Play, the App Store and Microsoft Store, code
signing and notarization, GitHub sync and the Expert agent. You can try Creator free
for 7 days, and anyone can buy credit packs. See [Plans](publishing/index.md#plans)
and [pricing](/pricing).

### Do I have to use AI?

No. You can write and edit Python yourself, run your app, and use Studio's project
and sharing tools without asking the AI agent. Credits are used when you run the
agent or a build, and when an app uses [Cloud](cloud/costs.md), not when you manually
edit code or run the preview of an app without Cloud.

### Can my app have a backend?

Yes. [Cloud](cloud/index.md) gives it a database, sign-in, file storage and AI. An app that
keeps its data on the device needs none: see [Local data](cloud/local-data.md).

<a id="limitations"></a>

### What are the limitations?

Studio's app preview inherits the constraints of running Python in the browser:

- **Package compatibility.** Pure-Python wheels and packages built for Pyodide
  are supported. Packages with C or Rust extensions need a compatible Pyodide
  build; source-only packages without a wheel cannot be installed in the browser.
  See the [Pyodide package list](https://pyodide.org/en/stable/usage/packages-in-pyodide.html).
- **Single-threaded execution.** Long-running CPU work and blocking calls can
  freeze the UI. Prefer async I/O, or run heavy work on a server and call it
  through an API.
- **Browser sandbox.** Apps do not have unrestricted access to your local
  filesystem, a shell, or hardware. Access depends on the APIs and permissions
  available in the browser.
- **Performance and startup.** CPU-heavy work can be slower than local Python.
  The first load downloads the Python runtime and app dependencies; browser
  caching can speed up later loads.

See the [static website publishing guide](../publish/web/static-website/index.md)
for more on the browser runtime and package compatibility.

### Does it replace local Flet development?

Studio and local development complement each other. Studio provides an accessible
workspace for learning, prototyping, and building apps with multiple files,
AI assistance, and shareable previews.

Use local development when you need a native desktop or mobile runtime, packages
that do not work with Pyodide, local tools and hardware, or your preferred IDE and
debugger. Studio builds and publishes your app in the cloud (see
[Publishing](publishing/index.md)); `flet run` and `flet build` work locally too. See
[installation](../getting-started/installation.md) to get started.

The Flet framework is free and open source. You do not need a paid Studio plan to
develop or package Flet apps locally.
