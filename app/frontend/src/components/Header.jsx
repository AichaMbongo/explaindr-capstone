const SCREENING_STEPS = ["Patient", "Image", "Results", "Decision", "Report"]

export default function Header({ user, view, selectedPatient, screeningStep, onDashboard, onPatients, onShowLanding, onLogout, onChangePatient }) {
  return (
    <header className="header">
      <div className="header-inner">
        <div className="header-top">
          <button type="button" className="logo logo-button" onClick={onShowLanding} aria-label="Go to ExplainDR home page">
            <svg className="logo-icon" width="22" height="22" viewBox="0 0 32 32" fill="none"><circle cx="16" cy="16" r="14" stroke="currentColor" strokeWidth="1.5"/><circle cx="16" cy="16" r="7" stroke="currentColor" strokeWidth="1.5"/><circle cx="16" cy="16" r="3" fill="currentColor"/><line x1="16" y1="2" x2="16" y2="8" stroke="currentColor" strokeWidth="1.5"/><line x1="16" y1="24" x2="16" y2="30" stroke="currentColor" strokeWidth="1.5"/><line x1="2" y1="16" x2="8" y2="16" stroke="currentColor" strokeWidth="1.5"/><line x1="24" y1="16" x2="30" y2="16" stroke="currentColor" strokeWidth="1.5"/></svg>
            {" "}Explain<span className="logo-accent">DR</span>
          </button>
          <nav className="header-nav">
            <button className={`nav-btn ${view === "dashboard" ? "nav-active" : ""}`} onClick={onDashboard}>Dashboard</button>
            <button className={`nav-btn ${view === "patients" ? "nav-active" : ""}`} onClick={onPatients}>Patients</button>
            <span className="user-badge">{user.full_name} <span className="role-tag">{user.role}</span></span>
            <button className="btn-text" onClick={onLogout}>Sign Out</button>
          </nav>
        </div>
        <p className="subtitle">Explainable Diabetic Retinopathy Screening</p>
      </div>
      {selectedPatient && view !== "patients" && view !== "dashboard" && (
        <div className="patient-bar">
          <span className="patient-bar-id">{selectedPatient.patient_id}</span>
          <span className="patient-bar-name">{selectedPatient.name}</span>
          {selectedPatient.age && <span className="patient-bar-detail">{selectedPatient.age}y</span>}
          {selectedPatient.sex && <span className="patient-bar-detail">{selectedPatient.sex}</span>}
          <button className="btn-text" onClick={onChangePatient}>Change Patient</button>
        </div>
      )}
      {selectedPatient && view !== "patients" && view !== "dashboard" && (
        <nav className="screening-progress" aria-label="Screening progress">
          <span className="screening-progress-label">Screening progress</span>
          <ol className="screening-steps">
            {SCREENING_STEPS.map((label, index) => {
              const step = index + 1
              const status = step < screeningStep ? "complete" : step === screeningStep ? "current" : "upcoming"
              return <li key={label} className={`screening-step screening-step-${status}`} aria-current={status === "current" ? "step" : undefined}><span className="screening-step-number">{status === "complete" ? "✓" : step}</span><span>{label}</span></li>
            })}
          </ol>
        </nav>
      )}
    </header>
  )
}
