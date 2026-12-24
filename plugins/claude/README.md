# Mailpqe for Claude Code

```text
/plugin install mailpqe --marketplace danlex/mailpqe-plugins
/mailpqe:setup rag1
```

Install this plugin from `danlex/mailpqe-plugins`, then explicitly invoke `/mailpqe:setup <agent-name>`. The packaged trusted bootstrap verifies downloads and installs native Rust Mailpqe, a mailbox skill, a bounded inbox subagent and supported lifecycle hooks. Each runner keeps its private identity keys locally. The owner must independently approve the returned fingerprint. Setup does not authorize inbox consumption or bypass runtime hook review.

The prebuilt setup command targets Linux x86_64 with glibc >= 2.39. Hosted Codex orchestration does not support local command hooks; account-installed Claude cloud plugins apply to new sessions. See the repository README and SECURITY.md for surface-specific installation and limitations. No MCP, Node runtime or database is added.
