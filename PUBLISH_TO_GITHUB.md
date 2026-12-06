# Publish to GitHub

Suggested repository name: `ollama-local-benchmark`

Suggested description: `A dependency-free CLI to benchmark local Ollama models and export JSON/Markdown reports.`

## Before creating the repository

1. Run the test suite: `python -m unittest discover -s tests -v`.
2. Install and smoke-test the package: `python -m pip install .`, then `ollama-bench --help`.
3. Review `git status` and confirm no personal reports, model files, credentials, or other private data are included. Generated reports under `reports/` are ignored.
4. Check the GitHub Actions workflow after the first push. It covers Windows, Linux, macOS, and Python 3.10–3.14.

## Create and push the public repository

Create a new **public** repository named `ollama-local-benchmark` on GitHub. Leave “Add a README”, “Add .gitignore”, and “Choose a license” unchecked because this project already contains those files.

Then open PowerShell in the project folder and replace `YOUR_GITHUB_USERNAME` below:

```powershell
git init
git add .
git status
git commit -m "Initial release: Ollama local benchmark CLI"
git branch -M main
git remote add origin https://github.com/YOUR_GITHUB_USERNAME/ollama-local-benchmark.git
git push -u origin main
```

Review the staged file list from `git status` before committing. Do not commit benchmark reports, private model files, access tokens, or personal information.

## After the first push

- Wait for the `Tests` workflow to pass on all matrix entries.
- Add the repository topics `ollama`, `llm`, `benchmark`, `python`, and `local-ai`.
- Create a GitHub Release only after reviewing the source and CI results. The current project version is `0.1.0`; update `pyproject.toml` and `ollama_bench/__init__.py` together for a new release.
