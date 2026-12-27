# Releasing

1. Move what is under `Unreleased` in `CHANGELOG.md` to the new version, with its date.
2. Change `__version__` in `outlay/__init__.py`.
3. Commit with the message `Release X.Y.Z`, and add the tag `vX.Y.Z`.

Changes are made on `main` only. When the shop in Annecy asks for a fix, it is made on `main` first, then on the branch
`1.x`.
