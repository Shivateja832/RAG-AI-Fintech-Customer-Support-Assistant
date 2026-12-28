# RAG evaluation report

Run the current evaluation with:

```powershell
python -m evaluation.run_evaluation
```

The 27 curated questions cover multiple policy areas across all six provided documents and three out-of-scope requests. They include fixed-deposit minimums and penalties, UPI limits and disputes, credit-card rewards and fees, savings-account transfer/ATM fees, loan eligibility and prepayment, and KYC validity, documents, video availability, and fraud reporting. Expected answers are checked against extracted source text; this is source checking, not independent financial-advisor review.

## Metrics

- **Retrieval Recall@3:** expected source occurs among the first three retrieved chunks for in-scope questions.
- **Mean reciprocal rank (MRR):** reciprocal rank of the expected source, averaged over in-scope cases only. Out-of-scope abstention is reported separately.
- **Citation source accuracy:** the generated answer's returned citation list includes the expected source document.
- **Expected-term accuracy:** every configured expected term appears in the generated answer.
- **Groundedness proxy:** answer terms are supported by the retrieved text; abstention is correct for the out-of-scope case.
- **Out-of-scope abstention accuracy:** unsupported question is answered with the explicit knowledge-base abstention.

## Latest local run

The latest local run on the 27-question curated regression set scored:

| Metric | Result | Cases |
|---|---:|---:|
| Retrieval Recall@3 | 1.000 | 24/24 in-scope expected sources found |
| Mean reciprocal rank | 1.000 | 24 in-scope questions |
| Citation source accuracy | 1.000 | 24/24 in-scope expected sources cited |
| Expected-term accuracy | 1.000 | 24/24 in-scope answers contain all configured terms |
| Groundedness proxy | 1.000 | 27/27 lexical support checks |
| Out-of-scope abstention accuracy | 1.000 | 3/3 unsupported questions |

This is a small, curated local regression run, not a guarantee of production quality. In particular, the groundedness measure is lexical term inclusion rather than semantic entailment, and expected terms do not establish that an answer is complete or financially suitable.

Metrics are recalculated by `evaluation.run_evaluation`; the table records the latest run, not hard-coded runtime values. Keyword overlap and lexical groundedness are proxies, not semantic entailment tests. Human-review cited passages before relying on financial answers.
