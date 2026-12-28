import { useEffect, useState } from "react";

import { fetchEvaluation } from "../services/api.js";

const METRICS = [
  ["retrieval_recall_at_3", "Retrieval recall @3"],
  ["mean_reciprocal_rank", "Mean reciprocal rank"],
  ["out_of_scope_abstention_accuracy", "Out-of-scope abstention"],
  ["citation_source_accuracy", "Citation source accuracy"],
  ["answer_expected_term_accuracy", "Expected-term accuracy"],
  ["groundedness_rate", "Groundedness proxy"],
];

export default function EvaluationDashboard() {
  const [report, setReport] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  async function load() {
    setLoading(true);
    setError("");
    try {
      setReport(await fetchEvaluation());
    } catch (loadError) {
      setError(loadError.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    load();
  }, []);

  return (
    <section className="evaluation-panel">
      <div className="evaluation-heading">
        <div><p className="eyebrow">RETRIEVAL QUALITY</p><h1>RAG evaluation</h1></div>
        <button type="button" className="quiet-button" onClick={load} disabled={loading}>Run evaluation</button>
      </div>
      <p className="evaluation-intro">
        Curated questions measured against the six supplied documents. Heuristic answer metrics are
        indicators, not a substitute for human review.
      </p>
      {loading && <p className="evaluation-note">Running the curated question set…</p>}
      {error && <p className="evaluation-note error">{error}</p>}
      {report && (
        <>
          <div className="metric-cards">
            {METRICS.map(([key, label]) => (
              <div className="metric-card" key={key}>
                <div className="metric-value">{Math.round(report[key] * 100)}%</div>
                <div className="metric-label">{label}</div>
              </div>
            ))}
          </div>
          <div className="evaluation-note">
            {report.evaluation_count} questions · {report.metrics_note}
          </div>
          <div className="table-wrap">
            <table>
              <thead><tr><th>Question</th><th>Expected source</th><th>Top-3 source / abstention</th><th>Expected source cited</th><th>Terms</th></tr></thead>
              <tbody>
                {report.cases.map((item) => {
                  const matched = item.source_recalled_at_3 ?? item.correct_abstention;
                  const status = item.expected_source
                    ? (matched ? "Source found" : "Not found")
                    : (matched ? "Abstained" : "Should abstain");
                  return (
                    <tr key={item.question}>
                      <td>{item.question}</td>
                      <td>{item.expected_source || "Out of scope"}</td>
                      <td className={matched ? "check-yes" : "check-no"}>{status}</td>
                      <td
                        className={
                          item.expected_source_cited == null
                            ? ""
                            : item.expected_source_cited
                              ? "check-yes"
                              : "check-no"
                        }
                      >
                        {item.expected_source_cited == null ? "N/A" : item.expected_source_cited ? "Cited" : "Missing"}
                      </td>
                      <td>{item.answer_expected_terms_total ? `${item.answer_expected_terms_found}/${item.answer_expected_terms_total}` : "N/A"}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </>
      )}
    </section>
  );
}
