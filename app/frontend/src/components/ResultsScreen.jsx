const ACTIONS = [
  { id: "accepted", className: "action-accept", title: "Accept Recommendation", description: "Follow the suggested action (e.g. routine monitoring or specialist referral). Select this when you are satisfied with the assessment and the explanation supports the finding." },
  { id: "refer_anyway", className: "action-refer", title: "Refer Anyway", description: "Refer the patient to a specialist regardless of the system's assessment. Select this when you have clinical concerns based on the patient's history, symptoms, or your own observation." },
  { id: "needs_review", className: "action-review", title: "Needs Specialist Review", description: "Flag this screening for review by an ophthalmologist before taking action. Select this when you are unsure about the result or the explanation does not seem clear." },
]

const CONFIRMATION_MESSAGES = {
  accepted: ["Recommendation accepted.", "The suggested clinical action will be followed for this patient."],
  refer_anyway: ["Patient referred.", "A specialist referral has been initiated regardless of the system's assessment."],
  needs_review: ["Flagged for specialist review.", "This screening will be reviewed by an ophthalmologist before action is taken."],
}

export default function ResultsScreen({ result, severity, activeImage, setActiveImage, showTechnical, setShowTechnical, clinicalAction, onClinicalAction, onDownloadReport, reportDownloading, onScreenAnother, onViewHistory }) {
  const imageSources = {
    heatmap: result.images.heatmap_overlay,
    lime: result.images.lime_overlay,
    lime_pos: result.images.lime_positive,
    preprocessed: result.images.preprocessed,
  }
  const activeCaption = {
    heatmap: result.explanations?.gradcam?.description,
    lime: "All retinal areas that influenced the system's assessment are outlined. Green-bordered regions supported the predicted stage, while other highlighted areas may have suggested a different stage.",
    lime_pos: "Only the retinal areas that directly support the predicted stage are shown. All other areas have been hidden to isolate the key features that drove this specific assessment.",
    preprocessed: "The retinal image after contrast enhancement, which helps the system detect subtle lesions more accurately.",
  }
  const confirmation = CONFIRMATION_MESSAGES[clinicalAction]

  return (
    <section className="results-section">
      <div className="verdict" style={{ borderLeftColor: severity.color, backgroundColor: severity.bg }}>
        <div className="verdict-stage"><span className="verdict-badge" style={{ backgroundColor: severity.color }}>Stage {result.prediction.stage}</span><h2 className="verdict-label">{result.prediction.label}</h2></div>
        <p className="verdict-action" style={{ color: severity.color }}>{severity.label}</p>
        <p className="verdict-desc">{result.prediction.description}</p>
        {result.prediction.confidence < 60 && <p className="verdict-warning">⚠ Low confidence — clinician review recommended before acting on this result.</p>}
        <p className="verdict-dme-note">This screening assesses diabetic retinopathy severity only. It does not detect diabetic macular edema (DME), which requires separate clinical evaluation.</p>
      </div>

      <h3 className="section-title" style={{ marginTop: "1.5rem", marginBottom: "0.25rem" }}>Why did the system reach this result?</h3>
      <p className="section-desc">Explore the retinal regions that influenced the assessment.</p>
      <div className="results-grid">
        <div className="image-panel">
          <div className="image-tabs">
            <button className={`tab ${activeImage === "heatmap" ? "tab-active" : ""}`} onClick={() => setActiveImage("heatmap")}>AI Focus (Grad-CAM)</button>
            <button className={`tab ${activeImage === "lime" ? "tab-active" : ""}`} onClick={() => setActiveImage("lime")}>Contributing Regions (LIME)</button>
            <button className={`tab ${activeImage === "lime_pos" ? "tab-active" : ""}`} onClick={() => setActiveImage("lime_pos")}>Key Regions (LIME)</button>
            <button className={`tab ${activeImage === "preprocessed" ? "tab-active" : ""}`} onClick={() => setActiveImage("preprocessed")}>Original</button>
          </div>
          <div className="image-frame"><img src={imageSources[activeImage]} alt="Explanation view" /></div>
          <div className="image-caption"><p>{activeCaption[activeImage]}</p></div>
        </div>
        <div className="confidence-panel">
          <h3 className="panel-title">Prediction breakdown</h3>
          <div className="bars">{result.confidence_scores.map((item) => { const isActive = item.stage === result.prediction.stage; return (<div key={item.stage} className={`bar-row ${isActive ? "bar-active" : ""}`}><div className="bar-label"><span className="bar-stage">Stage {item.stage}</span><span className="bar-name">{item.label}</span></div><div className="bar-track"><div className="bar-fill" style={{ width: `${Math.max(item.score, 1)}%`, backgroundColor: isActive ? severity.color : "#D1D5DB" }} /></div><span className="bar-value">{item.score}%</span></div>) })}</div>
          <div className="metadata"><button className="tech-toggle" onClick={() => setShowTechnical(!showTechnical)}>{showTechnical ? "Hide" : "Show"} Technical Details<span className={`toggle-arrow ${showTechnical ? "open" : ""}`}>▸</span></button>{showTechnical && <dl className="meta-list"><div className="meta-row"><dt>Architecture</dt><dd>{result.metadata.model}</dd></div><div className="meta-row"><dt>Bias Vector</dt><dd className="mono">{JSON.stringify(result.metadata.bias_vector)}</dd></div><div className="meta-row"><dt>XAI Methods</dt><dd>Grad-CAM, LIME</dd></div><div className="meta-row"><dt>Processing Time</dt><dd>{result.metadata.processing_time}s</dd></div><div className="meta-row"><dt>Device</dt><dd>{result.metadata.device}</dd></div><div className="meta-row"><dt>File</dt><dd>{result.filename}</dd></div></dl>}</div>
        </div>
      </div>

      <div className="results-actions">
        <div className="clinical-action-section"><h3 className="action-title">Clinical Decision</h3><p className="action-context">Based on the system's assessment and visual explanation, what action will you take for this patient?</p>{!clinicalAction ? <div className="action-cards">{ACTIONS.map((action) => <button key={action.id} className={`action-card ${action.className}`} onClick={() => onClinicalAction(action.id)}><span className="action-card-icon">{action.id === "accepted" ? "✓" : action.id === "refer_anyway" ? "↗" : "?"}</span><strong>{action.title}</strong><p>{action.description}</p></button>)}</div> : <div className={`action-confirmed action-confirmed-${clinicalAction}`}><p><span className="confirmed-icon">✓</span> <strong>{confirmation[0]}</strong> {confirmation[1]}</p></div>}</div>
        <div className="results-buttons"><button className="btn-primary btn-report" onClick={onDownloadReport} disabled={reportDownloading}>{reportDownloading ? "Preparing report..." : "Download Screening Report"}</button><button className="btn-secondary" onClick={onScreenAnother} disabled={reportDownloading}>Screen Another Image</button><button className="btn-secondary" onClick={onViewHistory} disabled={reportDownloading}>View Patient History</button></div>
      </div>
    </section>
  )
}
