# 未解決問題の追加手順 / Screening new questions

[研究参加マニュアル](participate.md) · [候補のJSON仕様](../api/problem.schema.json) · [登録済みの問題](../api/v1/index.json) · [ソースと検査ツール](../downloads/medsolve-source.zip)

## 文献から課題を追加する

1. 原著で未解決と明記した箇所を特定し、定理と予想の仮定を照合します。文献自体の問いは `literature`、独自の定式化は `project`、比較試験は `benchmark` とします。過去の研究候補や古いデータベースの掲載だけでは、現在も未解決とは判断できません。
2. 後続論文、訂正、関連分野の用語、反例や既存の解答を調べます。確認した範囲と限界を記録し、世界初とは断定しません。すでに解決した可能性がある問いは保留します。
3. 最新版のソースを入手し、問題を1件のJSONオブジェクトとして用意します。未使用のID、日英の説明、検証可能な解決条件、出典、確認日が必要です。状態は `OPEN`、履歴は空配列にします。文献由来なら別ファイルに下記の調査記録を添えます。
4. ソースのルートで次の検査を実行します。日付は実際の審査日に置き換えてください。検査はローカルのJSONだけを読みます。ウェブ検索や投稿、提案コードの実行、採用は行いません。

```sh
python3 scripts/screen_problem.py proposal.json --audit audit.json --as-of 2026-12-09
```

## Literature audit

The example below documents the question already listed as MS-L003. Reusing this ID will deliberately fail the new-ID check. For a new problem, supply your own search and a fresh ID matching the proposal. The source URL must match a listed source exactly. Paraphrase the open statement and identify a precise location. Use a separate audit for each question.

```json
{
  "problem_id": "MS-L003",
  "source_url": "https://link.springer.com/article/10.1007/s00285-026-02483-2",
  "locator": "Conjecture 1.4 and Section 7",
  "open_statement": "Do rooted triples suffice if near-stacks are allowed but near-siblings remain excluded?",
  "search": {
    "date": "2026-12-09",
    "databases": ["arXiv", "web search"],
    "terms": ["near-sibling reticulations", "near-stack normal networks Francis Semple conjecture 1.4"],
    "conclusion": "no_resolution_found",
    "notes": "No resolution located in the searches. Theorem 1.3 also excludes near-stacks. The example in Figure 8 has forbidden near-siblings."
  }
}
```

Use `uncertain` for incomplete or conflicting evidence and `resolution_found` when a solution appears to exist. Both trigger a hold. The value `no_resolution_found` only describes the documented search. Use ISO dates with search date ≤ proposal `checked` ≤ `--as-of`. A difference between search and check dates triggers review. Omit `--audit` for other origins if there is no literature audit.

For a separate online lookup, `python3 scripts/prior_art.py "public research keywords"` sends the supplied terms to PubMed and Crossref. Inspect the original papers and check for inaccessible results. Keep private information out of searches and submissions.

## 判定と公開 / Decisions

| Exit | JSON screening | Next action |
| --- | --- | --- |
| 0 | `curator_review_required` | Check the original source, search scope, novelty limits, feasibility, permissions and safety by hand. |
| 1 | `hold` | Compare flagged records, reconcile dates or investigate a possible solution. One article may support multiple distinct questions. |
| 2 | `invalid` | Correct the input, date, ID or audit and run the check again. |

The checker reads the released snapshot and local catalog, checks the required schema fields and compares normalized titles, DOI values and evidence-gap IDs. It cannot detect all paraphrases, confirm source contents, verify code or judge a medical claim. Optional metadata needs manual inspection. Its JSON includes canonical SHA-256 digests to bind the proposal and audit to the review.

提案者は公開範囲を確認し、承認を得たうえでGitHubの `[problem proposal]` IssueまたはPRに問題と調査記録を添えてください。管理者は原文、重複、検証方法、匿名性を確認してから採否を記録します。登録時は既存IDを保持し、新規レコードだけを追加します。公開前に検査を再実行して利用中のIDとの衝突を確認し、台帳、AI向け一覧とテストを更新します。既存問題への解答や訂正には[提出・査読の手順](participate.md)を使います。
