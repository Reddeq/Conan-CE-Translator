# Translation proposals (experimental)

No additional Python dependencies. Run a dry plan first:

```powershell
.\.venv\Scripts\python.exe -m ce_translator translate work/isekai.sqlite work/game-glossary/glossary.csv work/translation-plan.jsonl --mod-id 3723450478 --limit 30 --dry-run
```

This writes local JSONL messages without calling a service or editing SQLite. Requests use the mod ID, asset path, namespace and key as context, exact-source memory suggestions and up to eight game glossary hints. Shared runtime identities are grouped, but distinct keys are not blindly given identical translations. Existing translations for a shared identity are proposed without an API request. No automatic import or installation.

For a real OpenAI-compatible chat-completions provider (local or remote), configure its actual base URL and model identifier. For authenticated endpoints supply CE_TRANSLATOR_API_KEY in the shell environment, never in the repo or command arguments. Example using placeholders, replace values:

```powershell
$base = Read-Host "Provider base URL (usually ends with /v1)"
$model = Read-Host "Model identifier"
$env:CE_TRANSLATOR_API_KEY = Read-Host "API key (leave empty for a local unauthenticated provider)"
.\.venv\Scripts\python.exe -m ce_translator translate work/isekai.sqlite work/game-glossary/glossary.csv work/proposals.csv --mod-id 3723450478 --limit 30 --base-url $base --model $model
Remove-Item Env:CE_TRANSLATOR_API_KEY -ErrorAction SilentlyContinue
```

The provider receives selected mod text, context and relevant glossary hints; use an authorized provider, review its data terms and costs. No provider is selected by default. Local endpoints can use HTTP on loopback; remote endpoints must use HTTPS. No redirects. Subscription access to a chat application does not necessarily include API access.

Output is a UTF-8 CSV with an additional origin column. Review it before tm-import. Strict ID, placeholder/tag, line-count and boundary-whitespace validation; not a guarantee of linguistic accuracy. The command stops on invalid response or provider error and leaves completed batches in the CSV; after reviewing/importing these, start a new output file for remaining pending entries. Default limit is 30 runtime identities, 0 means all; batch-size defaults to 20. No automatic retries. Source text stays exact. Keep outputs and official glossary local, never commit them. Do not open untrusted CSV with formulas enabled.

Provider compatibility and full-scale translation are not yet tested. Unit tests use fake provider responses. Translation of non-English or technical candidates and stronger validation remain future work.
