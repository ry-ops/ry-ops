# Security policy

This repository builds my GitHub profile page: `scripts/build.py` and a daily workflow regenerate the README and its pictures. Only the current `main` branch is supported.

Most of my projects have their own security policy. To report something in one of them, use that repository's **Security** tab.

## Reporting a vulnerability

For this repository, please report privately through GitHub: open the **Security** tab and choose **Report a vulnerability** ([direct link](https://github.com/ry-ops/ry-ops/security/advisories/new)). Don't open a public issue for anything that could be abused.

You can expect an acknowledgement from me within a few days. Once it's fixed you'll be credited in the advisory, unless you'd rather not be.

## In scope

- The build script and workflow: anything that lets data it fetches, a pull request or an issue run code, get the workflow's token, or put something harmful on the profile page.
