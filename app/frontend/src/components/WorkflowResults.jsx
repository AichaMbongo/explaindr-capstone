import { useState } from "react"
import ResearchScreeningAssistant from "./ResearchScreeningAssistant"
import { dateLabel, eyeName } from "./workflowApi"

const GRADES = ["No apparent diabetic retinopathy", "Mild diabetic retinopathy", "Moderate diabetic retinopathy", "Severe diabetic retinopathy", "Proliferative diabetic retinopathy"]

export default function WorkflowResults({ patient, packet, session, original, onSave, onHistory, onReport, busy }) {
  const [tab, setTab] = useState("original")
  const [method, setMethod] = useState("heatmap_overlay")
  const [editing, setEditing] = useState(false)
  const [saved, setSaved] = useState(false)
  const [form, setForm] = useState({ clinical_assessment: "", notes: "", next_steps: "" })
  const [saveError, setSaveError] = useState("")
  const result = packet.result
  const grade = result?.prediction?.stage
  const completed = packet.status === "completed"
  const displayImage = tab === "original" ? original : result?.images?.[method]
  const actions = session?.clinical_actions?.filter(action => action.assessment_id === packet.assessment_id) || []

  async function save(event) {
    event.preventDefault()
    setSaveError("")
    try {
      await onSave(form)
      setSaved(true)
      setEditing(false)
    } catch (error) { setSaveError(error.message) }
  }

  return <>
    <div className="wf-heading"><div><h1>Review screening results</h1><p>{patient.name} · {patient.patient_id} · {dateLabel(session?.screening_date)} · {eyeName(packet.eye)}</p></div></div>
    <div className="wf-results-layout">
      <section className="wf-card wf-result-card" aria-label="Screening result">
        <div className="wf-tabs" role="group" aria-label="Image view">
          {[["original", "Retinal image"], ["highlights", "Highlighted areas"], ["about", "About highlights"]].map(([id, label]) => <button key={id} aria-pressed={tab === id} onClick={() => setTab(id)}>{label}</button>)}
        </div>
        {tab === "about" ? <div className="wf-about"><h2>About highlights</h2><p>Grad-CAM and LIME show areas that influenced the model output. They do not independently identify lesions, explain every reason, or prove that a grade is correct.</p><p>Grad-CAM provides a contribution map. LIME estimates how changes to image regions affect the prediction.</p></div> : <div className="wf-result-summary">
          <div className="wf-retinal-view">
            {displayImage ? <img src={displayImage} alt={tab === "original" ? "Submitted retinal image" : `${method === "heatmap_overlay" ? "Grad-CAM" : "LIME"} contribution map`} /> : <p>{tab === "original" ? "The original image is unavailable." : "This explanation is unavailable."}</p>}
            {tab === "highlights" && <label className="wf-method">Highlight method<select value={method} onChange={event => setMethod(event.target.value)}><option value="heatmap_overlay">Grad-CAM</option><option value="lime_overlay">LIME</option></select></label>}
          </div>
          <div className="wf-grade"><p className="wf-eyebrow">SUGGESTED RETINOPATHY GRADE</p><h2>{completed ? GRADES[grade] || "Grade unavailable" : "Unable to assess"}</h2>{completed && <span className="wf-pill">Grade {grade}</span>}<p>{completed ? "Review the retinal image and record your clinical assessment." : "No grade was recorded. Check the image or try a new screening."}</p>
            <details><summary>Result details</summary><dl><dt>Assessment / revision</dt><dd>{packet.assessment_id} / {packet.revision}</dd><dt>Session / eye</dt><dd>{packet.session_id} / {eyeName(packet.eye)}</dd><dt>Model version</dt><dd>{packet.model_version}</dd><dt>Checkpoint</dt><dd>{packet.checkpoint_hash}</dd></dl></details>
          </div>
        </div>}
        <div className="wf-highlight-note"><h3>Highlighted areas support your review</h3><p>Highlights show areas that contributed to the suggested grade. They are not confirmed lesions.</p><p>This prototype does not assess diabetic macular oedema.</p></div>
        <section className="wf-clinical" aria-labelledby="clinical-title"><h3 id="clinical-title">Your clinical assessment</h3>
          <div className="wf-action-row"><span className={`wf-pill ${actions.length ? "wf-pill-green" : ""}`}>{actions.length ? "Recorded" : "Not yet recorded"}</span><button className="wf-primary" disabled={busy || session?.status === "closed"} onClick={() => { setEditing(!editing); setSaved(false) }}>Record assessment and next steps</button></div>
          {editing && <form onSubmit={save} className="wf-assessment-form"><label>Your assessment<textarea required maxLength={2000} value={form.clinical_assessment} onChange={event => setForm({ ...form, clinical_assessment: event.target.value })} /></label><label>Clinical notes<textarea maxLength={5000} value={form.notes} onChange={event => setForm({ ...form, notes: event.target.value })} /></label><label>Follow-up or referral details<textarea maxLength={5000} value={form.next_steps} onChange={event => setForm({ ...form, next_steps: event.target.value })} /></label><button className="wf-primary" disabled={busy || !form.clinical_assessment.trim()}>{busy ? "Saving…" : "Save assessment and next steps"}</button></form>}
          {saveError && <p role="alert" className="wf-error">{saveError}</p>}
          {saved && <p role="status" className="wf-success">Assessment saved. This records your entry; it does not send a referral.</p>}
          {actions.map(action => <div key={action.action_id} className="wf-saved-action"><strong>{action.clinical_assessment}</strong><p>{action.notes}</p><p>{action.next_steps}</p><small>Clinician {action.clinician_id} · {dateLabel(action.recorded_at)}</small></div>)}
        </section>
      </section>
      <ResearchScreeningAssistant key={`${packet.assessment_id}-${packet.revision}`} packet={packet}
        contextLabel={`${patient.patient_id} · ${eyeName(packet.eye)}`} />
    </div>
    <div className="wf-bottom-actions"><button onClick={onReport}>View screening report</button><button onClick={onHistory}>Back to screening history</button></div>
  </>
}
