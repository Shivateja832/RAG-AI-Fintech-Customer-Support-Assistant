export default function SourceList({ sources }) {
  if (!sources?.length) return null;
  return (
    <section className="sources" aria-label="Answer sources">
      <div className="sources-title">SOURCES · {sources.length}</div>
      {sources.map((source) => (
        <div className="source-item" key={`${source.source}-${source.page}-${source.section}`}>
          <span>{source.citation}</span>
          <span className="source-score">{Math.round(source.score * 100)}% match</span>
        </div>
      ))}
    </section>
  );
}
