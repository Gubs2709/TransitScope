# Repository and publication

Destination: https://github.com/JayaDatla/bigdataese

The initial connection rejected writes with 403. After the user updated access, a repository initialization write succeeded. Source is published using the authenticated GitHub connection; no password or token is stored in the project.

For later changes on your laptop:

```bash
git clone https://github.com/JayaDatla/bigdataese.git
cd bigdataese
# Make/review changes, rerun tests, then:
git add .
git commit -m "Describe your actual change"
git push
```

Authenticate using your Git credential manager or GitHub CLI. Do not put tokens in remote URLs, files or chat. Do not force-push over other work. Dependencies, caches and regenerated cleaned/curated layers are ignored; raw/source exports reproduce outputs.

The verification workflow installs pinned dependencies, runs the synthetic and historical Spark parity tests, starts a real HTTP server, captures actual browser screens and rebuilds the report and ZIP. On a successful main-branch push it records generated report/evidence/screenshots/ZIP in an automated evidence commit. A failed verification does not create a success-evidence commit. The `submission-evidence` Actions artifact retains the outputs and logs regardless of failure for inspection.
