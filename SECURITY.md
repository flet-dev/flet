# Security policy

## Reporting a vulnerability

Please don't report security vulnerabilities in public issues, discussions, pull requests or
on Discord.

Report them privately through GitHub instead:
[open a security advisory](https://github.com/flet-dev/flet/security/advisories/new) (Security
tab → **Report a vulnerability**). Only the Flet maintainers and you can see the report, and we
can discuss it, work on a fix and request a CVE in the same place.

If you can't use GitHub, email [hello@flet.dev](mailto:hello@flet.dev) with "Security" in the
subject, and we'll move the report to a private advisory.

A good report includes:

- the affected package (`flet`, `flet-cli`, `flet-web`, an extension, the Flutter client, ...)
  and version;
- the platform and Python version, if they matter;
- the steps or a proof of concept that shows the problem;
- what an attacker can do with it, and what they need first (network access, a crafted file,
  a user's click, ...);
- a suggested fix, if you have one.

## What happens next

- We acknowledge your report, and tell you whether we accept it once we've reproduced it.
- We fix accepted issues privately and release the fix in a patch release, then publish the
  advisory, with a CVE where it applies.
- We credit you in the advisory unless you'd rather stay anonymous.
- Please give us a reasonable time to release a fix before you disclose the issue publicly.
  We'll agree on a date with you if it takes longer than expected.

## Supported versions

Security fixes go into the latest minor release of Flet 1.x as a new patch release, such as
1.1.5 after 1.1.4. They also go into the next minor version if it's in development.

Older minor versions, Flet 0.x, and pre-releases (`.dev`) don't get fixes: upgrade to the
latest release.

## Scope

This policy covers the code in this repository:

- the Python packages under `sdk/python/packages`: `flet`, `flet-cli`, `flet-desktop`,
  `flet-web` and the extensions;
- the Flutter package (`packages/flet`) and the desktop and web clients (`client`);
- the `flet create` and `flet build` templates, and the apps they produce.

Out of scope:

- Bugs in apps built with Flet that come from the app's own code. Report them to the app's
  authors, unless a Flet API makes the app unsafe when used as documented.
- Vulnerabilities in Flutter, Dart, CPython, Pyodide or third-party packages. Report them to
  those projects. Do tell us if Flet ships a vulnerable version or uses it in an unsafe way.
- Attacks that need control of the developer's machine or project first: the project's files
  and `pyproject.toml`, the Python environment, or environment variables such as
  `FLET_VIEW_PATH`. `flet run` and `flet build` run the project's code and install its
  dependencies, so only run them on projects you trust.
