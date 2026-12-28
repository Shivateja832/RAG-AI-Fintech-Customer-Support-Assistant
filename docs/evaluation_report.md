# RAG evaluation report

Run the current evaluation with:

```powershell
python -m evaluation.run_evaluation
```

The 12 curated questions cover all six provided documents and one out-of-scope request. They include fixed-deposit minimums, UPI limits, credit-card rewards and fees, savings requirements, loan eligibility, KYC, disputes, and transfer limits.

## Metrics

- **Retrieval Recall@3:** expected source occurs among the first three retrieved chunks for in-scope questions.
- **Mean reciprocal rank (MRR):** reciprocal position of the expected source, averaged across the evaluation cases, including out-of-scope abstention.
- **Citation source accuracy:** the generated answer's returned citation list includes the expected source document.
- **Expected-term accuracy:** every configured expected term appears in the generated answer.
- **Groundedness proxy:** answer terms are supported by the retrieved text; abstention is correct for the out-of-scope case.
- **Out-of-scope abstention accuracy:** unsupported question is answered with the explicit knowledge-base abstention.

## Latest local run

The latest local run on the 12-question curated regression set scored:

| Metric | Result | Cases |
|---|---:|---:|
| Retrieval Recall@3 | 1.000 | 11/11 in-scope expected sources found |
| Mean reciprocal rank | 1.000 | 12/12, including the one correct out-of-scope abstention |
| Citation source accuracy | 1.000 | 11/11 in-scope expected source documents cited by the answer |
| Expected-term accuracy | 1.000 | 11/11 in-scope answers contain all configured terms |
| Groundedness proxy | 1.000 | 12/12 lexical support checks |
| Out-of-scope abstention accuracy | 1.000 | 1/1 |

This is a small, curated local regression run, not a guarantee of production quality. In particular, the groundedness measure is lexical term inclusion rather than semantic entailment, and expected terms do not establish that an answer is complete or financially suitable.

Metrics are recalculated by `evaluation.run_evaluation`; they are not hard-coded in this report. Keyword overlap and lexical groundedness are proxies, not semantic entailment tests. Human-review cited passages before relying on financial answers.
