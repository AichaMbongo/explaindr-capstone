import { useCallback, useEffect, useRef, useState } from "react"
import WorkflowResults from "./WorkflowResults"
import ClinicianDashboard from "./ClinicianDashboard"
import { API_URL, dateLabel, eyeName, jsonRequest, workflowApi } from "./workflowApi"
import "./ClinicianWorkspace.css"

export default function ClinicianWorkspace({ user, onLogout }) {
  const [view, setView] = useState("dashboard")
  const [patients, setPatients] = useState([])
  const [query, setQuery] = useState("")
  const [patient, setPatient] = useState(null)
  const [registration, setRegistration] = useState(null)
  const [sessions, setSessions] = useState([])
  const [session, setSession] = useState(null)
  const [packet, setPacket] = useState(null)
  const [file, setFile] = useState(null)
  const [original, setOriginal] = useState("")
  const [eye, setEye] = useState("")
  const [busy, setBusy] = useState(false)
  const [status, setStatus] = useState("")
  const [error, setError] = useState("")
  const [loadingPatients, setLoadingPatients] = useState(true)
  const task = useRef(false)
  const imageInput = useRef(null)
  const searchRequest = useRef(null)
  const searchVersion = useRef(0)
  const originalRef = useRef("")

  function replaceOriginal(url) {
    if (originalRef.current) URL.revokeObjectURL(originalRef.current)
    originalRef.current = url
    setOriginal(url)
  }
  useEffect(() => () => { if (originalRef.current) URL.revokeObjectURL(originalRef.current); searchRequest.current?.abort() }, [])
  useEffect(() => { window.scrollTo({ top: 0, left: 0, behavior: "instant" }) }, [view])
  const loadPatients = useCallback(async (search = "") => {
    searchRequest.current?.abort()
    const controller = new AbortController()
    searchRequest.current = controller
    const version = ++searchVersion.current
    setLoadingPatients(true)
    try {
      const rows = await workflowApi(`/patients?q=${encodeURIComponent(search)}`, { signal: controller.signal })
      if (version === searchVersion.current) { setPatients(rows); setError("") }
    } catch (err) { if (err.name !== "AbortError" && version === searchVersion.current) setError(err.message) }
    finally { if (version === searchVersion.current) setLoadingPatients(false) }
  }, [])
  useEffect(() => {
    const controller = new AbortController()
    searchRequest.current = controller
    const version = ++searchVersion.current
    workflowApi("/patients", { signal: controller.signal })
      .then(rows => { if (version === searchVersion.current) setPatients(rows) })
      .catch(err => { if (err.name !== "AbortError" && version === searchVersion.current) setError(err.message) })
      .finally(() => { if (version === searchVersion.current) setLoadingPatients(false) })
    return () => controller.abort()
  }, [])

  async function run(action) {
    if (task.current) throw new Error("Please wait for the current operation to finish.")
    task.current = true
    setBusy(true)
    setError("")
    try { return await action() } catch (err) { setError(err.message); throw err }
    finally { task.current = false; setBusy(false); setStatus("") }
  }
  const perform = action => { void run(action).catch(() => {}) }
  function choosePatient(row) {
    setPatient(row); setView("screening"); setSession(null); setPacket(null); setFile(null); setEye(""); setError(""); replaceOriginal("")
  }
  function showPatients() {
    if (busy) return
    setView("patients"); setRegistration(null); setError(""); void loadPatients(query)
  }
  async function history(row = patient) {
    const rows = await workflowApi(`/patients/${row.id}/screening-sessions`)
    setPatient(row); setSessions(rows); setView("history")
  }
  async function openDashboardScreening(row) {
    const selected = await workflowApi(`/patients/${row.patient_id}`)
    setPatient(selected)
    if (row.assessment_id && row.eye) {
      await openResult(row.session_id, row, row.eye)
    } else {
      await history(selected)
    }
  }
  async function register(event) {
    event.preventDefault()
    perform(async () => {
      const row = await workflowApi("/patients", jsonRequest({ ...registration, age: registration.age === "" ? null : Number(registration.age), sex: registration.sex || null }))
      setRegistration(null); choosePatient(row)
    })
  }
  function selectFile(event) {
    const next = event.target.files?.[0]
    if (!next) return
    const limit = user.hosted_mode ? 3 : 10
    if (!["image/jpeg", "image/png"].includes(next.type) || next.size > limit * 1024 * 1024) { setError(`Choose a JPEG or PNG no larger than ${limit} MiB.`); return }
    setFile(next); setPacket(null); setError(""); replaceOriginal(URL.createObjectURL(next))
  }
  async function openResult(sid, assessment, selectedEye) {
    const [detail, result] = await Promise.all([
      workflowApi(`/screening-sessions/${sid}`),
      workflowApi(`/screening-sessions/${sid}/assessments/${assessment.assessment_id}?eye=${selectedEye}&expected_revision=${assessment.revision_number || assessment.revision}`),
    ])
    const response = await fetch(`${API_URL}/api/screening-sessions/${sid}/images/${result.image_id}`, { credentials: "include" })
    if (!response.ok) throw new Error("The original image could not be loaded. Refresh the screening history.")
    replaceOriginal(URL.createObjectURL(await response.blob()))
    setSession(detail); setPacket(result); setEye(selectedEye); setView("results")
  }
  function analyse() {
    if (!file || !eye || !patient) return
    perform(async () => {
      setStatus("Starting screening session…")
      const current = session?.status === "open" && session.patient_id === patient.id ? session : await workflowApi(`/patients/${patient.id}/screening-sessions`, { method: "POST" })
      setSession(current)
      const body = new FormData(); body.append("file", file); body.append("eye", eye)
      setStatus("Checking and storing the image…")
      const image = await workflowApi(`/screening-sessions/${current.session_id}/images`, { method: "POST", body })
      setStatus("Analysing image and preparing highlights…")
      const assessment = await workflowApi(`/screening-sessions/${current.session_id}/images/${image.image_id}/assessments`, jsonRequest({ expected_revision: 0 }))
      await openResult(current.session_id, assessment, eye)
    })
  }
  async function saveAction(form) {
    return run(async () => {
      await workflowApi(`/screening-sessions/${packet.session_id}/assessments/${packet.assessment_id}/clinical-actions`, jsonRequest({ ...form, eye: packet.eye, expected_revision: packet.revision }))
      setSession(await workflowApi(`/screening-sessions/${packet.session_id}`))
    })
  }
  async function viewReport() {
    // Refresh trusted server state before showing the report, including current-revision checks.
    await openResult(packet.session_id, { assessment_id: packet.assessment_id, revision: packet.revision }, packet.eye)
    setView("report")
  }

  function saveReport() {
    if (window.explaindrDesktop?.saveReport) {
      void window.explaindrDesktop.saveReport().catch(() => setError("The report could not be saved. Please try again."))
    } else if (user.hosted_mode) {
      perform(async () => {
        const response = await fetch(`${API_URL}/api/screening-sessions/${packet.session_id}/assessments/${packet.assessment_id}/report?eye=${packet.eye}&expected_revision=${packet.revision}`, { credentials: "include", cache: "no-store" })
        if (!response.ok) throw new Error("The report could not be downloaded. Refresh the result and try again.")
        const url = URL.createObjectURL(await response.blob())
        const link = document.createElement("a")
        link.href = url; link.download = `ExplainDR-Session-${packet.session_id}-Assessment-${packet.assessment_id}.pdf`
        document.body.appendChild(link); link.click(); link.remove()
        setTimeout(() => URL.revokeObjectURL(url), 30000)
      })
    } else window.print()
  }

  return <div className="wf-app">
    <aside className="wf-sidebar"><div className="wf-brand">Explain<span>DR</span><small>{user.hosted_mode ? "ONLINE RESEARCH WORKSPACE" : "OFFLINE RETINAL SUPPORT"}</small></div><nav aria-label="Main navigation">
      <button disabled={busy} aria-current={view === "dashboard" ? "page" : undefined} onClick={() => { setError(""); setView("dashboard") }}>Dashboard</button><button disabled={busy} aria-current={["patients", "history"].includes(view) ? "page" : undefined} onClick={showPatients}>Patients</button><button disabled={busy} aria-current={["screening", "results"].includes(view) ? "page" : undefined} onClick={() => patient ? choosePatient(patient) : showPatients()}>Start screening</button><button disabled={busy} aria-current={view === "report" ? "page" : undefined} onClick={() => packet ? perform(viewReport) : setView("reports")}>Reports</button>
    </nav><div className="wf-local"><small>{user.hosted_mode ? "PRIVATE RESEARCH WORKSPACE" : "LOCAL WORKSPACE"}</small><p>Research prototype</p><p>Clinical decisions stay with the clinician.</p></div><button className="wf-signout" disabled={busy} onClick={onLogout}>Sign out</button></aside>
    <div className="wf-body"><header className="wf-topbar"><span>Screening service / Clinician workspace</span><div>{user.demo_mode && <span className="wf-pill">Synthetic demo · No model inference</span>}<strong>{user.full_name}<small>Active clinician</small></strong></div></header>
      <main className="wf-content" aria-busy={busy}>
        {error && <p className="wf-error" role="alert">{error}</p>}
        {busy && <p role="status" className="wf-status">{status || "Loading…"}</p>}
        {view === "dashboard" && <ClinicianDashboard hosted={user.hosted_mode} demo={user.demo_mode} busy={busy} onStart={showPatients} onReview={row => perform(() => openDashboardScreening(row))} />}
        {view === "patients" && <>
          <div className="wf-heading"><div><h1>Patients</h1><p>Find a patient, review previous screening or register a new record.</p></div><button className="wf-primary" disabled={busy} onClick={() => perform(async () => { const next = await workflowApi("/patients/next-id"); setRegistration({ patient_id: next.patient_id, name: "", age: "", sex: "" }) })}>Register patient</button></div>
          {registration && <form className="wf-card wf-register" onSubmit={register}><h2>Register patient</h2>{[["patient_id", "Patient number", "text"], ["name", "Full name", "text"], ["age", "Age", "number"]].map(([key, label, type]) => <label key={key}>{label}<input required={key !== "age"} readOnly={key === "patient_id"} min={type === "number" ? 0 : undefined} type={type} value={registration[key]} onChange={event => setRegistration({ ...registration, [key]: event.target.value })} /></label>)}<label>Sex<select value={registration.sex} onChange={event => setRegistration({ ...registration, sex: event.target.value })}><option value="">Not recorded</option>{["Female", "Male", "Other"].map(value => <option key={value}>{value}</option>)}</select></label><div><button className="wf-primary" disabled={busy}>Register and continue</button><button type="button" disabled={busy} onClick={() => setRegistration(null)}>Cancel</button></div></form>}
          <form className="wf-search" onSubmit={event => { event.preventDefault(); void loadPatients(query) }}><label>SEARCH PATIENTS<input value={query} onChange={event => setQuery(event.target.value)} placeholder="Search by patient number or name" /></label><button disabled={loadingPatients}>Search</button></form>
          <div className="wf-table-wrap"><table><thead><tr><th>Patient number</th><th>Name</th><th>Age / sex</th><th>Screening</th><th>History</th></tr></thead><tbody>{patients.map(row => <tr key={row.id}><td>{row.patient_id}</td><td>{row.name}</td><td>{row.age ?? "—"} · {row.sex || "Not recorded"}</td><td><button disabled={busy} onClick={() => choosePatient(row)}>Start screening</button></td><td><button disabled={busy} onClick={() => perform(() => history(row))}>View history →</button></td></tr>)}</tbody></table>{loadingPatients && <p role="status">Loading patients…</p>}{!loadingPatients && patients.length === 0 && <p>No matching patients. Search again or register a patient.</p>}</div>
          <section className="wf-card wf-shared"><h2>Shared screening service</h2><p>Active clinicians in this service can review histories across visits. Previous assessments and clinician entries are retained.</p></section>
        </>}
        {view === "screening" && patient && <>
          <div className="wf-heading"><div><h1>Start screening</h1><p>{patient.name} · {patient.patient_id} · {session ? `Session ${session.session_id}` : "New session · ID assigned when saved"}</p></div></div>
          <ol className="wf-steps"><li>Select patient</li><li aria-current="step">Add image</li><li>Analyse image</li><li>Review results</li></ol>
          <div className="wf-upload-layout"><section className="wf-card"><h2>Retinal image</h2><div className="wf-upload-area">{original ? <img src={original} alt="Selected image preview" /> : <><h3>Add a retinal photograph here</h3><p>JPEG or PNG image from this computer</p></>}<button disabled={busy} onClick={() => imageInput.current?.click()}>{file ? "Change image" : "Choose image"}</button><input ref={imageInput} type="file" aria-label="Choose retinal image" accept="image/png,image/jpeg" onChange={selectFile} hidden /></div><p>The image is checked before analysis.</p><small>If the image cannot be analysed, you will see an explanation and the next step.</small></section>
          <section className="wf-card wf-screening-details"><h2>Screening details</h2><label>Patient<input readOnly value={`${patient.patient_id} · ${patient.name}`} /></label><label>Eye<select value={eye} disabled={busy} onChange={event => setEye(event.target.value)}><option value="">Select an eye</option><option value="OS">Left eye (OS)</option><option value="OD">Right eye (OD)</option></select></label>{file && eye && <span className="wf-pill wf-pill-green">Image selected · Ready to analyse</span>}<button className="wf-primary" disabled={busy || !file || !eye} onClick={analyse}>{busy ? "Analysing…" : "Analyse image"}</button></section></div><button disabled={busy} onClick={() => perform(() => history())}>Back to screening history</button>
        </>}
        {view === "results" && packet && <WorkflowResults key={`${packet.assessment_id}-${packet.revision}`} patient={patient} packet={packet} session={session} original={original} onSave={saveAction} busy={busy} onHistory={() => perform(() => history())} onReport={() => perform(viewReport)} />}
        {view === "history" && <><div className="wf-heading"><div><h1>Screening history</h1><p>{patient.name} · {patient.patient_id}</p></div><button className="wf-primary" disabled={busy} onClick={() => choosePatient(patient)}>Start screening</button></div>{sessions.length === 0 && <section className="wf-card"><p>No screening sessions recorded.</p></section>}{sessions.map(row => <SessionHistory key={row.session_id} row={row} disabled={busy} onOpen={assessment => perform(() => openResult(row.session_id, assessment, assessment.eye))} />)}</>}
        {view === "reports" && <><h1>Reports</h1><section className="wf-card"><p>Open a screening result from patient history to view its report.</p><button onClick={showPatients}>Find patient</button></section></>}
        {view === "report" && packet && <section className="wf-report wf-card"><h1>Screening report</h1>{user.demo_mode && <p className="wf-pill">Synthetic demonstration · Not model output</p>}<h2>{patient.name} · {patient.patient_id}</h2><p>{dateLabel(session.screening_date)} · {eyeName(packet.eye)} · Session {packet.session_id}</p><p>Suggested grade: {packet.result?.prediction?.label || (packet.result?.prediction ? `Grade ${packet.result.prediction.stage}` : "Unable to assess")}</p><h2>Clinician assessment and next steps</h2>{session.clinical_actions.filter(action => action.assessment_id === packet.assessment_id).map(action => <div key={action.action_id}><strong>{action.clinical_assessment}</strong><p>{action.notes}</p><p>{action.next_steps}</p><p>Recorded by clinician {action.clinician_id} · {dateLabel(action.recorded_at)}</p></div>)}{!session.clinical_actions.some(action => action.assessment_id === packet.assessment_id) && <p>Not yet recorded.</p>}<h2>Result details</h2><p>Assessment {packet.assessment_id} · Revision {packet.revision}</p><p className="wf-wrap">Model: {packet.model_version}<br />Checkpoint: {packet.checkpoint_hash}</p><p>Research prototype. Suggested grades and highlights require clinician review. No macular oedema assessment.</p><div className="wf-bottom-actions"><button onClick={saveReport}>Print / save PDF</button><button onClick={() => setView("results")}>Back to results</button></div></section>}
        <footer className="wf-footer">Research prototype · {user.demo_mode ? "Synthetic demonstration data" : "Not for clinical use"}</footer>
      </main>
    </div>
  </div>
}

function SessionHistory({ row, disabled, onOpen }) {
  const [detail, setDetail] = useState(null)
  const [error, setError] = useState("")
  const [loading, setLoading] = useState(false)
  async function expand() {
    setLoading(true)
    try { setDetail(await workflowApi(`/screening-sessions/${row.session_id}`)); setError("") }
    catch (err) { setError(err.message) }
    finally { setLoading(false) }
  }
  const latest = detail?.assessments.filter(assessment => !detail.assessments.some(other => other.image_id === assessment.image_id && other.revision_number > assessment.revision_number)) || []
  return <section className="wf-card wf-session-row"><h2>{dateLabel(row.screening_date)} · Session {row.session_id}</h2><p>{row.status} · Started by clinician {row.clinician_id}</p><button disabled={disabled || loading} onClick={expand}>{loading ? "Loading…" : "View session"}</button>{error && <p role="alert">{error}</p>}{detail && <div>{latest.length === 0 && <p>No assessment recorded in this session.</p>}{latest.map(assessment => { const eye = detail.images.find(image => image.image_id === assessment.image_id)?.eye_laterality; return <div key={assessment.assessment_id} className="wf-history-result"><span>{eyeName(eye)} · {assessment.status} · Revision {assessment.revision_number}</span><button disabled={disabled} onClick={() => onOpen({ ...assessment, eye })}>Review result</button></div> })}</div>}</section>
}
