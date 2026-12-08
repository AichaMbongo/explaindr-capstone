import { useEffect, useState } from "react"
import { dateLabel, eyeName, workflowApi } from "./workflowApi"

const GRADES = ["No apparent DR", "Mild DR", "Moderate DR", "Severe DR", "Proliferative DR"]

export default function ClinicianDashboard({ onStart, onReview, busy, demo, hosted = false }) {
  const [data, setData] = useState(null)
  const [error, setError] = useState("")
  const [refresh, setRefresh] = useState(0)
  const [tab, setTab] = useState("overview")
  useEffect(() => {
    const controller = new AbortController()
    workflowApi("/clinician/dashboard", { signal: controller.signal })
      .then(value => { setData(value); setError("") })
      .catch(err => { if (err.name !== "AbortError") setError(err.message) })
    return () => controller.abort()
  }, [refresh])

  const cards = data ? [
    ["Screenings today", data.counts.screenings_today, `Across ${data.counts.patients_today} patient${data.counts.patients_today === 1 ? "" : "s"}`],
    ["Awaiting assessment", data.counts.awaiting_assessment, "Review and record your assessment"],
    ["Assessments recorded", data.counts.assessments_recorded, "Entered by clinicians"],
    ["Assessments failed", data.counts.assessments_failed, "Latest analysis recorded a failure"],
  ] : []
  return <>
    <div className="wf-heading"><div><h1>A clear view of today’s screening</h1><p>{hosted ? "Your online research workspace. Counts below come from your saved records." : demo ? "Your local screening workspace. Counts below come from saved synthetic records." : "Your local screening workspace. Counts below come from saved records."}</p></div><button className="wf-primary" disabled={busy} onClick={onStart}>Start screening</button></div>
    <div className="wf-dashboard-tabs" role="group" aria-label="Dashboard view"><button aria-pressed={tab === "overview"} onClick={() => setTab("overview")}>Overview</button><button aria-pressed={tab === "activity"} onClick={() => setTab("activity")}>Activity</button><button disabled={busy} onClick={() => setRefresh(value => value + 1)}>Refresh</button></div>
    {error && <p role="alert" className="wf-error">{error}</p>}
    {!data && !error && <p role="status">Loading today’s screening activity…</p>}
    {data && <>
      {tab === "overview" ? <>
        <div className="wf-dashboard-cards">{cards.map(([label, count, note]) => <section className="wf-card wf-count-card" key={label}><h2>{label}</h2><strong>{count}</strong><small>{note}</small></section>)}</div>
        <section aria-labelledby="recent-sessions"><h2 id="recent-sessions">Recent screening sessions</h2><div className="wf-table-wrap"><table><thead><tr><th>Patient</th><th>Session / eye</th><th>Suggested grade</th><th>Assessment status</th><th><span className="wf-visually-hidden">Open screening</span></th></tr></thead><tbody>{data.recent.map(row => <tr key={`${row.session_id}-${row.image_id || "new"}`}><td><strong>{row.patient_number} · {row.patient_name}</strong></td><td>{row.session_id} · {row.eye ? eyeName(row.eye) : "No image"}<small className="wf-cell-date">{dateLabel(row.screening_date)}</small></td><td>{row.assessment_status === "completed" ? GRADES[row.predicted_grade] : row.assessment_status === "failed" ? "Unable to assess" : "Not yet available"}</td><td>{row.review_status}</td><td><button disabled={busy} aria-label={`Open session ${row.session_id}, ${row.patient_number}, ${row.eye ? eyeName(row.eye) : "no image"}`} onClick={() => onReview(row)}>{row.assessment_status === "completed" && !row.recorded ? "Review →" : "Open →"}</button></td></tr>)}</tbody></table>{data.recent.length === 0 && <p>No screening sessions yet. Start screening to add the first record.</p>}</div></section>
        <section className="wf-card wf-continue"><div><h2>Continue where you left off</h2>{data.continue_screening ? <p>{data.continue_screening.patient_name} · {dateLabel(data.continue_screening.screening_date)} · {eyeName(data.continue_screening.eye)}</p> : <p>No unfinished result awaiting your assessment.</p>}</div>{data.continue_screening && <button className="wf-primary" disabled={busy} onClick={() => onReview(data.continue_screening)}>Review results</button>}</section>
      </> : <div className="wf-activity-grid"><section className="wf-card"><h2>Screening sessions over seven days</h2><p>Sessions started on each Nairobi date.</p><div className="wf-activity-bars">{data.activity.map(day => <div key={day.date}><span>{dateLabel(`${day.date}T12:00:00Z`)}</span><div className="wf-chart-track"><span style={{ width: `${day.sessions / Math.max(1, ...data.activity.map(item => item.sessions)) * 100}%` }} /></div><strong>{day.sessions}</strong></div>)}</div></section><section className="wf-card"><h2>Saved suggested grades</h2><p>Latest completed assessment per image, across all dates. These are model suggestions, not confirmed diagnoses or accuracy measures.</p><div className="wf-activity-bars">{data.grade_distribution.map(row => <div key={row.grade}><span>{GRADES[row.grade]}</span><div className="wf-chart-track"><span style={{ width: `${row.count / Math.max(1, ...data.grade_distribution.map(item => item.count)) * 100}%` }} /></div><strong>{row.count}</strong></div>)}</div></section></div>}
      <details className="wf-dashboard-definitions"><summary>About these counts</summary>{Object.entries(data.definitions).map(([key, text]) => <p key={key}>{text}</p>)}<p>Recent sessions are shared across this screening service. Continue where you left off shows your latest open, completed result with no clinician entry.</p></details>
    </>}
  </>
}
