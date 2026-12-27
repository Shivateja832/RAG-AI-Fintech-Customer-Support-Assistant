export default function AppLayout({ children, onNewChat, onShowEvaluation, showEvaluation }) {
  return (
    <div className="app-shell">
      <aside className="sidebar">
        <a className="brand" href="/" aria-label="FinBase Support home">
          <span className="brand-mark">F</span>
          <span>finbase<span className="brand-caption">CUSTOMER CARE</span></span>
        </a>
        <div className="sidebar-label">YOUR SUPPORT DESK</div>
        <button className="new-chat" type="button" onClick={onNewChat}><span>+</span> New conversation</button>
        <div className="sidebar-spacer" />
        <div className="privacy-note">
          <span className="privacy-icon">●</span>
          <div><strong>Knowledge-base answers</strong><small>Responses cite supplied FinBase documents.</small></div>
        </div>
        <a href="/docs" className="api-link">API documentation <span>↗</span></a>
      </aside>
      <main className="main">
        <header className="topbar">
          <div className="topbar-title"><span className="status-dot" />FinBase Support Assistant</div>
          <button type="button" className="quiet-button" onClick={onShowEvaluation}>
            {showEvaluation ? "Back to chat" : "RAG evaluation"}
          </button>
        </header>
        {children}
      </main>
    </div>
  );
}
