# Publish the harness

The harness is changed in `inputs/harness/` only. Its own repository, `repository` of `[publish]` in `inputs/config.toml`,
receives it once it is tested, and other projects install it from there.

1. Say which campaign tested this version of the harness. If none did, say so, and let the user decide.
2. Commit `inputs/harness/` if the user agrees, then run `./hwb publish`. It pushes nothing.
3. If it names files that were changed in the published repository, show the difference with `inputs/harness/`, and ask
   which version to keep. Never overwrite them by hand.
4. Show the changes. Push the branch and open the pull request only after a yes: other projects can update themselves
   as soon as it is merged. The user merges it.
