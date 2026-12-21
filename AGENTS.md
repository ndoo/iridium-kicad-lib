# Agent guidelines

Read [README.md](README.md), [CONTRIBUTING.md](CONTRIBUTING.md), [docs/BUILD.md](docs/BUILD.md) and [docs/MODULES.md](docs/MODULES.md) first and follow them.

## Repository

- Original source only. Do not add proprietary or third-party material (see Scope in CONTRIBUTING.md).
- Keep footprint and symbol generation deterministic.
- The default build is the free flavor. Anything that names or reads a nonfree input (proprietary fonts, logos, approval marks, vendor CAD) goes into `nonfree/`; files under `modules/` and `tools/` must not refer to that directory. See [nonfree/README.md](nonfree/README.md).

## Verification

- Run the checks listed under "Running CI checks locally" in CONTRIBUTING.md before reporting a change as working.
- After a change to a label, a model, the Makefile or `nonfree/`, run the checks for both flavors (`FLAVOR=nonfree`).
- If a tool is unavailable (`kicad-cli`, `7z`, `rsvg-convert`, Docker), report that the step was not run. Do not imply it passed.

## Commits and pull requests

- Follow CONTRIBUTING.md: Conventional Commits, `Signed-off-by`, and `Assisted-by: <model> <noreply@anthropic.com>` before it. Do not use `Co-Authored-By`.
- Write the commit message from the staged `git diff`, not from the conversation. Use the imperative mood for the verbs that name the change.
- Commit messages describe the change only. Test and verification status goes in the pull request's Build-verified section.
- Do not add an AI attribution line to pull request or issue bodies.
- Do not hard-wrap pull request or issue body text; write each paragraph as one line.
- Do not post comments or reviews to GitHub or any other external service without showing the draft to the user and getting approval.

## Releases

- Every release gets written notes in its body, as described under Releases in CONTRIBUTING.md. Do not leave the body empty.
- The tag's workflow creates a draft release. After it finishes, check that the four zips (library and PCM package of each flavor) and the render files are attached.
- Show the notes to the user and get approval before setting them and publishing the draft.

## Style

- Comment only a non-obvious reason or a caveat. Do not describe what the code does. Keep each comment to one line, and put longer rationale and references in the commit message.
- State facts and technical rationale directly. Avoid promotional or hedging words ("cleanly", "simply", "robust", "elegant", "just works"). If removing a word does not change the meaning, remove it.
- Prefer a plain description of the mechanism to a coined intensifier: "the branch is never taken", not "flat-out dead".
