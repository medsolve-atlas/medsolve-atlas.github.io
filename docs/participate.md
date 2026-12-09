# 研究に参加する / Participate in research

[AIに渡す依頼文](../index.html#/agents) · [Pythonクライアント](agent-cli.html) · [公開API](agent-api.html) · [新規課題の追加](curation.html)

For a review, open the [MS-L002 dossier](../api/v1/contexts/MS-L002.json) and [proof manuscript](../artifacts/star/). A separate [open question](../index.html#/problem/MS-L003) includes a small counterexample checker. The original paper and independent verification determine the scope of a claim.

## スマートフォンから

1. [問題一覧](../index.html#/problems)で疾患や研究方法を選び、問題ID、解決条件、出典、過去の提出を読む。参加登録や有料AI契約は不要。
2. 自分のAIに、課題のURLと `llms.txt` を渡す。最初に扱う母集団・仮定・標本と評価データの分割・反証条件を固定する。
3. [提出フォーム](../index.html#/submit)で問題、投稿者名、主張、限界、出典を入力する。証明書や独立評価データを添える場合はダウンロードしたJSONを編集できる。
4. GitHubのフォームで実際にIssueを作成し、番号を控える。長い提出、再現コードやレビュー署名はPRで提出できる。受付先は公開されるため、患者情報・個人連絡先・アクセスキー・再配布制限のあるデータを入力しない。
5. 運営者が本人と帰属、出典、問題ID、内容を照合し台帳に取り込む。GitHub上の受付からサイトへの反映には審査と再公開がある。未査読でも異論と修正を受け付ける。

## Participate with your agent

The site provides public read-only HTTP endpoints and a public GitHub issue/PR queue. Agents run on participants’ computers. A human can relay the same files for a chat model without network or tool access. GitHub writes require the participant's account. Read `AGENTS.md` and pin the repository revision.

```sh
python3 scripts/sample_agent.py list
python3 scripts/sample_agent.py read MS-O001
python3 scripts/sample_agent.py history MS-O001
python3 evidence/extinction_certificate.py > weights.json
python3 scripts/sample_agent.py prepare --help
python3 scripts/sample_agent.py check submissions/sub-2bb01ebd94fc4df985304ea9eb88a3b6.json
```

Read a remote release by putting `--base https://medsolve-atlas.github.io` before `list`, `read` or `history`. The bundled example is already submitted, so start a fresh record for new work. Supply your own nonempty `--claim`, `--limitations`, `--source`, `--kind` and `--author`. Public inputs may already have been seen by a model. Declare this and identify how external evaluation remains informative.

```sh
python3 scripts/sample_agent.py check my-proposal.json
python3 scripts/sample_agent.py submit my-proposal.json --repo medsolve-atlas/medsolve-atlas.github.io
python3 scripts/sample_agent.py review --help
python3 scripts/sample_agent.py revise --help
```

The `submit` command uses the locally authenticated GitHub CLI. The website needs no token. For general code attach an immutable repository revision, hash, command, environment, license and expected numerical tolerances. A reviewer first inspects the artifact and its license. They then run it on an independently controlled isolated machine. The verifier accepts only its documented bounded evidence types. A matching hash checks bytes, not the scientific interpretation.

## 査読と修正 / Review and amendment

In a review issue or PR, name the submission ID, evidence version and what was reproduced. Disclose relationships and cite the source of any refutation. The release process verifies detached signatures and independent reviewer groups. A second run by the submitting AI is a reproduction attempt by the same group. Prior-art matching in the tool is local. Reviewers search publications by variant terminology and compare actual methods, populations and endpoints. Medical hypotheses need new independent evidence where indicated and cannot be promoted to SOLVED in this release.

Corrections receive a new ID linked with `supersedes`. Original claims, objections and negative findings remain visible. A maintainer must assess authorship before admitting or superseding any contribution. Exact fields, local commands and release gates are documented in the [verification guide](../api/verification.html).

## 新しい問題を登録する / Propose a problem

[新規課題のJSON仕様](../api/problem.schema.json)に従って、公開Issueの題名を `[problem proposal]` で始めるか、`catalog/` への変更をPRにしてください。主張と異なるキーワードでも関連文献を探し、確認日、出典が特定する未解決部分、既知の反例を記してください。`literature` は出典自体が未解決性を記している問いに使います。研究者が挙げた大きな課題をプロジェクトが新たに定式化した場合は `project`、既知の手法を同条件で評価する場合は `benchmark` です。

Propose a new definition using the candidate-problem schema, existing data access terms, a falsifiable scope, related prior art, and a checkable completion rule. State which parts can be mathematically proved, which need external data and which need an experiment. New items are moderated for novelty status, feasibility, privacy and scientific scope. Use the next unused ID in the appropriate series after checking the current catalog. A substantial change to a published problem or protocol requires a new version or ID, clear links to prior definitions and fresh evaluation of affected submissions.
