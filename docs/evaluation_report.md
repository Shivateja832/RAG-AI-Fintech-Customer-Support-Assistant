# RAG evaluation report

Run the current evaluation with:

```powershell
python -m evaluation.run_evaluation
```

The 12 curated questions cover all six provided documents and one out-of-scope request. They include fixed-deposit minimums, UPI limits, credit-card rewards and fees, savings requirements, loan eligibility, KYC, disputes, and transfer limits.

## Metrics

- **Retrieval Recall@3:** expected source occurs among the first three retrieved chunks for in-scope questions.
- **Mean reciprocal rank (MRR):** reciprocal position of the expected source, averaged across the evaluation cases, including out-of-scope abstention.
- **Citation source accuracy:** expected source occurs in the top three and the top retrieved result carries a citation.
- **Expected-term accuracy:** every configured expected term appears in the generated answer.
- **Groundedness proxy:** answer terms are supported by the retrieved text; abstention is correct for the out-of-scope case.
- **Out-of-scope abstention accuracy:** unsupported question is answered with the explicit knowledge-base abstention.

## Latest local run

The current 12-question regression set scores 1.000 for Recall@3, MRR, citation source accuracy, expected-term accuracy, groundedness proxy, and out-of-scope abstention accuracy. The set includes one unsupported question and checks expected answer terms for the in-scope questions.

Metrics are recalculated by `evaluation.run_evaluation`; they are not hard-coded in this report. Keyword overlap and lexical groundedness are proxies, not semantic entailment tests. Human-review cited passages before relying on financial answers.
