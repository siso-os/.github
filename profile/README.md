<p align="center">
  <a href="https://sisolabs.space">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/siso-os/great-library/media/hero-dark.webp">
      <source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/siso-os/great-library/media/hero-light.webp">
      <img src="https://raw.githubusercontent.com/siso-os/great-library/media/hero-dark.webp" width="100%" alt="SISO Labs — four independent open-source domains and five MIT flagship repositories">
    </picture>
  </a>
</p>

<h1 align="center">SISO Labs</h1>

<p align="center">
  <strong>Four independent open-source domains. Five MIT flagship repositories. Zero lock-in.</strong>
</p>

<p align="center">
  <a href="https://sisolabs.space">Website</a> ·
  <a href="https://bedrock.sisolabs.space">Bedrock</a> ·
  <a href="https://agency-os.sisolabs.space/">Agency OS</a> ·
  <a href="https://library.sisolabs.space">Great Library</a> ·
  <a href="https://ui.sisolabs.space">UI Hub</a> ·
  <a href="https://models.sisolabs.space">Models</a>
</p>

## 4 Non-Stack Domains & 5 MIT Flagships

Bedrock splits into two independent kernels (code and machine), giving four non-stack domains across five flagship repositories:

| Domain | Flagship Repository | Status | Scope & Verified Proof |
|---|---|---|---|
| **Bedrock (Code Kernel)** | [siso-os/siso-ecosystem](https://github.com/siso-os/siso-ecosystem) *(transitioning into clean [siso-os/bedrock](https://github.com/siso-os))* | `v3.38.2` · MIT | Deterministic static, mutation, formal, and UI verification gates. |
| **Bedrock Machine (Machine Kernel)** | [siso-os/bedrock-machine](https://github.com/siso-os/bedrock-machine) | **LIVE** · MIT | Disk pressure safety, 24h quarantine undo, and crash-safe signed release receiver for Linux & macOS (`803` Linux / `806` macOS CI tests green). |
| **Agent OS** | [siso-os/agent-os](https://github.com/siso-os/agent-os) | **LIVE** · MIT | Multi-agent fleet control plane, file leases, hooks, Task OS, session intelligence, token metering, and zero-polling merge lander (never ships to client production). |
| **Great Library** | [siso-os/great-library](https://github.com/siso-os/great-library) | **LIVE** · MIT | Build-time public knowledge shelf: strict permissive MIT UI Hub, People Graph, Book Library, Declassified Records, and God Questions (`20/20` discovery queries within `15k` tokens, `930` median tokens). |
| **Agency OS** | `siso-os/agency-os` *(live preview: [agency-os.sisolabs.space](https://agency-os.sisolabs.space/))* | **Consolidating** · MIT core | Self-hosted business operating system (workspace, orders, money, files, people, approvals) running independently on client hardware with zero Agent OS or Great Library runtime dependency. |

## Architecture Law

1. Turn off `agent-os` and `great-library`, and `agency-os` keeps running client operations in production with zero runtime calls back to either.
2. Turn off `agency-os`, and `bedrock` + `bedrock-machine` keep verifying code and safely updating Linux/macOS hosts for any codebase.
3. `agent-os` never ships to client production; `great-library` is queried at build time only.
4. Every domain stands alone under MIT — adopt one flagship or all five with zero cross-domain lock-in.

## Live SISO Labs Web & Tools

| Surface | Domain | What Is Live |
|---|---|---|
| [sisolabs.space](https://sisolabs.space) | SISO Labs | Engineering hub, public direction, and domain overview |
| [bedrock.sisolabs.space](https://bedrock.sisolabs.space) | Bedrock | Verification drills, software engineering corpus, and proof ledger |
| [agency-os.sisolabs.space](https://agency-os.sisolabs.space/) | Agency OS | Self-hosted Business OS preview (workspace, orders, money, files, people, approvals) |
| [ui.sisolabs.space](https://ui.sisolabs.space) | Great Library | Searchable UI component catalogue and switchable screen looks |
| [library.sisolabs.space](https://library.sisolabs.space) | Great Library | Public knowledge shelf over open tools, references, and indexes |
| [models.sisolabs.space](https://models.sisolabs.space) | Great Library | Open model comparison across capability, pricing, and specs |

<details>
<summary><strong>Legacy single-tool repositories</strong> (consolidated into the 5 flagships above)</summary>

Earlier standalone repositories remain publicly readable for continuity and git history, and have been consolidated into the five flagships above:

| Flagship | Consolidated Standalone Repositories |
|---|---|
| **[bedrock-machine](https://github.com/siso-os/bedrock-machine)** | [siso-disk-os](https://github.com/siso-os/siso-disk-os) |
| **[agent-os](https://github.com/siso-os/agent-os)** | [siso-agent-hooks](https://github.com/siso-os/siso-agent-hooks), [siso-session-intelligence](https://github.com/siso-os/siso-session-intelligence), [siso-voice](https://github.com/siso-os/siso-voice), [siso-agent-integrations](https://github.com/siso-os/siso-agent-integrations), [siso-task-os](https://github.com/siso-os/siso-task-os), [siso-fleet](https://github.com/siso-os/siso-fleet), [siso-token-lifetime](https://github.com/siso-os/siso-token-lifetime), [siso-agent-stack](https://github.com/siso-os/siso-agent-stack) |
| **[great-library](https://github.com/siso-os/great-library)** | [siso-ui-bank](https://github.com/siso-os/siso-ui-bank), [siso-people-graph](https://github.com/siso-os/siso-people-graph), [siso-book-library](https://github.com/siso-os/siso-book-library), [siso-declassified-records](https://github.com/siso-os/siso-declassified-records) |

</details>

---

<sub>Flagship repositories are MIT-licensed; check each repository's own <code>LICENSE</code> file for exact terms. SISO and SISO Labs names and marks remain trademarks of SISO Labs.</sub>
