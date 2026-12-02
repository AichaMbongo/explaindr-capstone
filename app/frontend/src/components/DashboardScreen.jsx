import { PieChart, Pie, Cell, BarChart, Bar, LineChart, Line, ComposedChart, XAxis, YAxis, Tooltip, ResponsiveContainer } from "recharts"
import { useState } from "react"

export default function DashboardScreen({ dashboardData, adminData, adminUsers, systemInfo, user, dashTab, setDashTab, reportDateFrom, setReportDateFrom, reportDateTo, setReportDateTo, downloadAdminReport, showAddUser, setShowAddUser, newUser, setNewUser, addNewUser, editingUser, setEditingUser, saveUserEdit, updateUserStatus, goToPatients, severityConfig, stageColors }) {
  const SEVERITY_CONFIG = severityConfig
  const STAGE_COLORS = stageColors
  const [technicalTab, setTechnicalTab] = useState("resources")
  const [patientView, setPatientView] = useState("follow-up")
  const [patientSearch, setPatientSearch] = useState("")
  const [patientPage, setPatientPage] = useState(0)
  return (
    <>
      {dashboardData && (() => {
          const stageData = dashboardData.stage_distribution || []
          const referralData = dashboardData.referral_outcomes || []
          const dailyData = dashboardData.daily_screenings || []
          const recentData = dashboardData.recent_screenings || []
          const attentionData = dashboardData.patients_needing_attention || []
          const isAdmin = user.role === "admin"
          const actionData = adminData?.clinical_actions?.distribution || []
          const ACTION_LABELS = { accepted: "Accepted", refer_anyway: "Referred Anyway", needs_review: "Needs Review" }
          const ACTION_COLORS = { accepted: "#2D8A4E", refer_anyway: "#E07C24", needs_review: "#0F5A8A" }
          const allPatientRows = adminData?.patient_utilisation || []
          const needsFollowUp = (patient) => patient.latest_stage >= 2 || ["refer_anyway", "needs_review"].includes(patient.latest_action)
          const riskScore = (patient) => patient.latest_stage ?? -1
          const visiblePatients = allPatientRows.filter((patient) => patient.patient_id.toLowerCase().includes(patientSearch.toLowerCase())).filter((patient) => patientView !== "follow-up" || needsFollowUp(patient)).sort((a, b) => patientView === "risk" ? riskScore(b) - riskScore(a) || b.screening_count - a.screening_count : b.screening_count - a.screening_count)
          const chartPatients = visiblePatients.slice(0, 10)
          const patientPageSize = 10
          const patientPageCount = Math.max(1, Math.ceil(visiblePatients.length / patientPageSize))
          const pagePatients = visiblePatients.slice(patientPage * patientPageSize, (patientPage + 1) * patientPageSize)

          return (
          <section className="dashboard-section">
            <div className="dashboard-header"><div><h2 className="section-title">Welcome, {user.full_name}</h2><p className="section-desc">Monitor screening activity and clinical workflow.</p></div></div>

            <div className="dash-tabs">
              <button className={`dash-tab ${dashTab === "overview" ? "dash-tab-active" : ""}`} onClick={() => setDashTab("overview")}>Overview</button>
              <button className={`dash-tab ${dashTab === "activity" ? "dash-tab-active" : ""}`} onClick={() => setDashTab("activity")}>Activity</button>
              {isAdmin && <button className={`dash-tab ${dashTab === "technical" ? "dash-tab-active" : ""}`} onClick={() => setDashTab("technical")}>Technical</button>}
              {isAdmin && <button className={`dash-tab ${dashTab === "users" ? "dash-tab-active" : ""}`} onClick={() => setDashTab("users")}>Users</button>}
            </div>

            {dashTab === "overview" && (<>
              <div className="stats-grid-5">
                <div className="stat-card"><span className="stat-value">{dashboardData.total_patients}</span><span className="stat-label">Registered Patients</span></div>
                <div className="stat-card"><span className="stat-value">{dashboardData.total_screenings}</span><span className="stat-label">Screenings Completed</span></div>
                <div className="stat-card stat-urgent"><span className="stat-value">{dashboardData.urgent_referrals}</span><span className="stat-label">Urgent / Specialist Referrals</span></div>
                <div className="stat-card"><span className="stat-value">{dashboardData.average_confidence}%</span><span className="stat-label">Avg Prediction Score</span></div>
                <div className="stat-card"><span className="stat-value">{dashboardData.avg_processing_time || "—"}{dashboardData.avg_processing_time ? "s" : ""}</span><span className="stat-label">Avg Processing Time</span></div>
              </div>
              {!isAdmin && (<div className="dashboard-card clinician-workload"><div><h3 className="panel-title">Screening workload</h3><p className="chart-context">Daily screening volume by severity stage. Use the attention list to prioritise follow-up.</p></div><div className="stats-grid-3 clinician-workload-stats"><div className="stat-card"><span className="stat-value">{dashboardData.screenings_today}</span><span className="stat-label">Screenings today</span></div><div className="stat-card stat-urgent"><span className="stat-value">{dashboardData.urgent_referrals}</span><span className="stat-label">Urgent referrals</span></div><div className="stat-card"><span className="stat-value">{dashboardData.pending_decisions}</span><span className="stat-label">Pending clinical decisions</span></div></div>{dailyData.length > 0 && <ResponsiveContainer width="100%" height={240}><BarChart data={dailyData} margin={{ top: 10, right: 10, left: -10, bottom: 5 }}><XAxis dataKey="day" tick={{ fontSize: 10 }} tickFormatter={(day) => new Date(day).toLocaleDateString("en-GB", { day: "numeric", month: "short" })} /><YAxis allowDecimals={false} tick={{ fontSize: 11 }} /><Tooltip labelFormatter={(day) => new Date(day).toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric" })} /><Bar dataKey="stage_0" name="No DR" stackId="severity" fill={STAGE_COLORS[0]} /><Bar dataKey="stage_1" name="Mild" stackId="severity" fill={STAGE_COLORS[1]} /><Bar dataKey="stage_2" name="Moderate" stackId="severity" fill={STAGE_COLORS[2]} /><Bar dataKey="stage_3" name="Severe" stackId="severity" fill={STAGE_COLORS[3]} /><Bar dataKey="stage_4" name="Proliferative" stackId="severity" fill={STAGE_COLORS[4]} radius={[3, 3, 0, 0]} /></BarChart></ResponsiveContainer>}<div className="attention-list"><div className="attention-list-header"><h3 className="panel-title">Patients needing attention</h3><span>Latest 8</span></div>{attentionData.length > 0 ? attentionData.map((screening) => <div className="attention-row" key={screening.id}><span className="patient-id">{screening.patient_id}</span><span className="history-badge" style={{ backgroundColor: STAGE_COLORS[screening.prediction_stage] || "#888" }}>Stage {screening.prediction_stage}</span><span>{screening.prediction_label}</span><span>{screening.clinical_action ? "Urgent referral" : "Decision pending"}</span></div>) : <p className="no-results">No patients currently need attention.</p>}</div></div>)}
              <div className="charts-grid">
                {stageData.length > 0 && (<div className="dashboard-card"><h3 className="panel-title">Stage Distribution</h3><div className="donut-container"><ResponsiveContainer width="100%" height={220}><PieChart><Pie data={stageData.map(s => ({ name: s.prediction_label, value: s.count }))} cx="50%" cy="50%" innerRadius={55} outerRadius={90} paddingAngle={3} dataKey="value">{stageData.map((s, i) => (<Cell key={i} fill={STAGE_COLORS[s.prediction_stage] || "#888"} />))}</Pie><Tooltip formatter={(v, n) => [`${v} screenings`, n]} /></PieChart></ResponsiveContainer><div className="donut-legend">{stageData.map((s) => (<div key={s.prediction_stage} className="legend-item"><span className="legend-dot" style={{ backgroundColor: STAGE_COLORS[s.prediction_stage] }} /><span className="legend-label">{s.prediction_label}</span><span className="legend-count">{s.count}</span></div>))}</div></div></div>)}
                <div className="dashboard-card"><h3 className="panel-title">Referral Outcomes</h3><ResponsiveContainer width="100%" height={220}><BarChart data={referralData} layout="vertical" margin={{ top: 5, right: 30, left: 20, bottom: 5 }}><XAxis type="number" allowDecimals={false} tick={{ fontSize: 11 }} /><YAxis type="category" dataKey="label" tick={{ fontSize: 9 }} width={150} /><Tooltip formatter={(v) => [`${v} screenings`]} /><Bar dataKey="count" radius={[0, 4, 4, 0]} barSize={24}>{referralData.map((e, i) => (<Cell key={i} fill={["#2D8A4E", "#B8860B", "#E07C24", "#D32F2F"][i] || "#888"} />))}</Bar></BarChart></ResponsiveContainer></div>
              </div>
            </>)}

            {dashTab === "activity" && (<>
              {adminData && (<>
                <div className="stats-grid-4">
                  <div className="stat-card"><span className="stat-value">{dashboardData.total_screenings}</span><span className="stat-label">Total screenings</span></div>
                  <div className="stat-card"><span className="stat-value">{adminData.clinical_actions?.pending_review || 0}</span><span className="stat-label">Pending clinical decision</span></div>
                  <div className="stat-card"><span className="stat-value">{adminData.clinical_actions?.total_actioned || 0}</span><span className="stat-label">Decisions recorded</span></div>
                  <div className="stat-card"><span className="stat-value">{adminData.clinical_actions?.acceptance_rate || 0}%</span><span className="stat-label">Acceptance rate</span></div>
                </div>
                <div className="report-bar">
                  <div className="date-range">
                    <label>From</label>
                    <input type="date" value={reportDateFrom} onChange={(e) => setReportDateFrom(e.target.value)} />
                    <label>To</label>
                    <input type="date" value={reportDateTo} onChange={(e) => setReportDateTo(e.target.value)} />
                  </div>
                  <button className="btn-sm btn-primary-sm" onClick={() => downloadAdminReport("activity")}>Generate Activity Report</button>
                </div>
              </>)}

              {recentData.length > 0 && (<div className="dashboard-card"><h3 className="panel-title">Recent screenings</h3><div className="recent-table"><div className="recent-row recent-row-header"><span>Date</span><span>Patient</span><span>Eye</span><span>Result</span><span>Score</span></div>{recentData.map((s) => { const isUrgent = s.prediction_stage >= 3; const sev = SEVERITY_CONFIG[s.severity] || {}; return (<div key={s.id} className={`recent-row ${isUrgent ? "recent-row-urgent" : ""}`}><span className="recent-date">{new Date(s.created_at).toLocaleDateString("en-GB", { day: "numeric", month: "short" })}</span><span className="recent-patient">{s.patient_id}</span><span className="recent-eye">{s.eye === "OD" ? "Right" : s.eye === "OS" ? "Left" : "—"}</span><span className="recent-result"><span className="history-badge" style={{ backgroundColor: sev.color || "#888" }}>Stage {s.prediction_stage}</span>{s.prediction_label}</span><span className="recent-confidence">{s.confidence}%{s.confidence < 60 && <span className="confidence-warn" title="Low prediction score"> ⚠</span>}</span></div>) })}</div></div>)}
              {recentData.length === 0 && <div className="dashboard-card"><p className="no-results">No screenings recorded yet.</p></div>}

              {dailyData.length > 0 && (<div className="dashboard-card"><h3 className="panel-title">Screening activity</h3><ResponsiveContainer width="100%" height={220}><LineChart data={dailyData} margin={{ top: 5, right: 10, left: -10, bottom: 5 }}><XAxis dataKey="day" tick={{ fontSize: 10 }} tickFormatter={(d) => new Date(d).toLocaleDateString("en-GB", { day: "numeric", month: "short" })} /><YAxis allowDecimals={false} tick={{ fontSize: 11 }} /><Tooltip labelFormatter={(d) => new Date(d).toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric" })} /><Line type="monotone" dataKey="count" name="Screenings" stroke="#1C3A59" strokeWidth={2} dot={{ r: 4, fill: "#1C3A59" }} /><Line type="monotone" dataKey="referrals" name="Referrals" stroke="#B83A3A" strokeWidth={2} dot={{ r: 4, fill: "#B83A3A" }} strokeDasharray="5 3" /></LineChart></ResponsiveContainer></div>)}

              {adminData && (
                <div className="charts-grid">
                  <div className="dashboard-card"><h3 className="panel-title">Clinical decisions</h3>{actionData.length > 0 ? (<div className="donut-container"><ResponsiveContainer width="100%" height={200}><PieChart><Pie data={actionData.map(a => ({ name: ACTION_LABELS[a.action] || a.action, value: a.count }))} cx="50%" cy="50%" innerRadius={45} outerRadius={80} paddingAngle={3} dataKey="value">{actionData.map((a, i) => (<Cell key={i} fill={ACTION_COLORS[a.action] || "#888"} />))}</Pie><Tooltip formatter={(v, n) => [`${v} screenings`, n]} /></PieChart></ResponsiveContainer><div className="donut-legend">{actionData.map((a) => (<div key={a.action} className="legend-item"><span className="legend-dot" style={{ backgroundColor: ACTION_COLORS[a.action] || "#888" }} /><span className="legend-label">{ACTION_LABELS[a.action] || a.action}</span><span className="legend-count">{a.count}</span></div>))}</div></div>) : <p className="no-results">No clinical decisions recorded yet.</p>}</div>
                  <div className="dashboard-card patient-followup-card"><div className="patient-followup-header"><div><h3 className="panel-title">Repeat screenings and latest risk</h3><p className="chart-context">Top 10 shown. Bar colour indicates the latest recorded DR stage.</p></div><input className="patient-filter" type="search" value={patientSearch} onChange={(event) => { setPatientSearch(event.target.value); setPatientPage(0) }} placeholder="Search patient ID" aria-label="Search patients by ID" /></div><div className="patient-view-controls" aria-label="Patient ranking"><button className={`technical-tab ${patientView === "follow-up" ? "technical-tab-active" : ""}`} onClick={() => { setPatientView("follow-up"); setPatientPage(0) }}>Needs follow-up</button><button className={`technical-tab ${patientView === "risk" ? "technical-tab-active" : ""}`} onClick={() => { setPatientView("risk"); setPatientPage(0) }}>Highest current risk</button><button className={`technical-tab ${patientView === "volume" ? "technical-tab-active" : ""}`} onClick={() => { setPatientView("volume"); setPatientPage(0) }}>Most screenings</button></div>{chartPatients.length > 0 ? <ResponsiveContainer width="100%" height={240}><BarChart data={chartPatients} layout="vertical" margin={{ top: 5, right: 20, left: 10, bottom: 5 }}><XAxis type="number" allowDecimals={false} tick={{ fontSize: 11 }} /><YAxis type="category" dataKey="patient_id" tick={{ fontSize: 9 }} width={80} /><Tooltip formatter={(value, name) => name === "Screenings" ? [`${value} screenings`, name] : [value, name]} labelFormatter={(patientId) => { const patient = chartPatients.find((item) => item.patient_id === patientId); return `${patientId} · Latest: ${patient?.latest_label || "No screening"}` }} /><Bar dataKey="screening_count" name="Screenings" radius={[0, 4, 4, 0]} barSize={18}>{chartPatients.map((patient) => <Cell key={patient.patient_id} fill={STAGE_COLORS[patient.latest_stage] || "#87959B"} />)}</Bar></BarChart></ResponsiveContainer> : <p className="no-results">No patients match this view.</p>}<div className="patient-followup-table"><div className="patient-followup-row patient-followup-row-header"><span>Patient</span><span>Screenings</span><span>Latest result</span><span>Last screening</span></div>{pagePatients.map((patient) => <div key={patient.patient_id} className="patient-followup-row"><span>{patient.patient_id}</span><span>{patient.screening_count}</span><span><span className="history-badge" style={{ backgroundColor: STAGE_COLORS[patient.latest_stage] || "#87959B" }}>{patient.latest_label || "Not screened"}</span></span><span>{patient.latest_screening_at ? new Date(patient.latest_screening_at).toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric" }) : "—"}</span></div>)}</div><div className="pagination-controls"><span>{visiblePatients.length} patient{visiblePatients.length === 1 ? "" : "s"}</span><button className="btn-xs" disabled={patientPage === 0} onClick={() => setPatientPage(patientPage - 1)}>Previous</button><span>Page {patientPage + 1} of {patientPageCount}</span><button className="btn-xs" disabled={patientPage >= patientPageCount - 1} onClick={() => setPatientPage(patientPage + 1)}>Next</button></div></div>
                </div>
              )}
            </>)}

            {dashTab === "technical" && isAdmin && adminData && (<>
              <div className="report-bar">
                <div className="date-range">
                  <label>From</label>
                  <input type="date" value={reportDateFrom} onChange={(e) => setReportDateFrom(e.target.value)} />
                  <label>To</label>
                  <input type="date" value={reportDateTo} onChange={(e) => setReportDateTo(e.target.value)} />
                </div>
                <button className="btn-sm btn-primary-sm" onClick={() => downloadAdminReport("performance")}>Generate Performance Report</button>
              </div>
              <div className="technical-tabs" role="tablist" aria-label="Technical dashboard sections">
                <button type="button" role="tab" aria-selected={technicalTab === "resources"} className={`technical-tab ${technicalTab === "resources" ? "technical-tab-active" : ""}`} onClick={() => setTechnicalTab("resources")}>System resources</button>
                <button type="button" role="tab" aria-selected={technicalTab === "processing"} className={`technical-tab ${technicalTab === "processing" ? "technical-tab-active" : ""}`} onClick={() => setTechnicalTab("processing")}>Processing performance</button>
                <button type="button" role="tab" aria-selected={technicalTab === "behaviour"} className={`technical-tab ${technicalTab === "behaviour" ? "technical-tab-active" : ""}`} onClick={() => setTechnicalTab("behaviour")}>Model behaviour</button>
              </div>
              {technicalTab === "resources" && systemInfo && (
                <div className="dashboard-card">
                  <h3 className="panel-title">System resources</h3>
                  <div className="tech-grid">
                    <div className="tech-item"><span className="tech-label">CPU</span><span className="tech-value">{systemInfo.cpu}</span></div>
                    <div className="tech-item"><span className="tech-label">RAM</span><span className="tech-value">{systemInfo.ram_gb} GB</span></div>
                    <div className="tech-item"><span className="tech-label">GPU</span><span className="tech-value">{systemInfo.gpu}</span></div>
                    <div className="tech-item"><span className="tech-label">OS</span><span className="tech-value">{systemInfo.os}</span></div>
                    <div className="tech-item"><span className="tech-label">Deployment</span><span className="tech-value">{systemInfo.deployment_mode}</span></div>
                    <div className="tech-item tech-highlight"><span className="tech-label">Internet required for screening</span><span className="tech-value">No</span></div>
                  </div>
                </div>
              )}

              {technicalTab === "processing" && (<div className="dashboard-card">
                <h3 className="panel-title">Processing performance</h3>
                <p className="tech-subtitle">Averaged across {adminData.processing_time.total_tracked} screenings</p>
                <div className="timing-table">
                  <div className="timing-row timing-row-header"><span>Component</span><span>Avg time</span></div>
                  <div className="timing-row"><span>Preprocessing (CLAHE)</span><span>{adminData.processing_time.breakdown?.preprocess || "—"}s</span></div>
                  <div className="timing-row"><span>EfficientNet-B0 inference</span><span>{adminData.processing_time.breakdown?.inference || "—"}s</span></div>
                  <div className="timing-row"><span>Grad-CAM generation</span><span>{adminData.processing_time.breakdown?.gradcam || "—"}s</span></div>
                  <div className="timing-row"><span>LIME generation</span><span>{adminData.processing_time.breakdown?.lime || "—"}s</span></div>
                  <div className="timing-row timing-row-total"><span>Total analysis time</span><span>{adminData.processing_time.avg}s</span></div>
                </div>
                <div className="stats-grid-4" style={{ marginTop: "1rem" }}>
                  <div className="stat-card"><span className="stat-value">{adminData.processing_time.min}s</span><span className="stat-label">Fastest</span></div>
                  <div className="stat-card"><span className="stat-value">{adminData.processing_time.avg}s</span><span className="stat-label">Average</span></div>
                  <div className="stat-card"><span className="stat-value">{adminData.processing_time.max}s</span><span className="stat-label">Slowest</span></div>
                  <div className="stat-card"><span className="stat-value">{adminData.processing_time.total_tracked}</span><span className="stat-label">Screenings timed</span></div>
                </div>
              </div>)}

              {technicalTab === "behaviour" && (<div className="dashboard-card">
                <h3 className="panel-title">Model behaviour</h3>
                <p className="confidence-disclaimer"><strong>About confidence:</strong> This is the model's certainty in an individual prediction, not its overall accuracy, reliability, or clinical performance. Review low-confidence results carefully alongside the retinal image and clinical judgement.</p>
                <div className="stats-grid-4" style={{ marginBottom: "1rem" }}>
                  <div className="stat-card"><span className="stat-value">{adminData.confidence.low_confidence_count}</span><span className="stat-label">Low confidence (&lt;60%)</span></div>
                  <div className="stat-card"><span className="stat-value">{adminData.confidence.avg}%</span><span className="stat-label">Mean confidence</span></div>
                  <div className="stat-card"><span className="stat-value">{adminData.confidence.min}%</span><span className="stat-label">Min confidence</span></div>
                  <div className="stat-card"><span className="stat-value">{adminData.confidence.max}%</span><span className="stat-label">Max confidence</span></div>
                </div>
                <div className="charts-grid">
                  <div className="dashboard-card"><h3 className="panel-title">Confidence distribution</h3><ResponsiveContainer width="100%" height={200}><BarChart data={adminData.confidence_distribution} margin={{ top: 5, right: 10, left: -10, bottom: 5 }}><XAxis dataKey="band" tick={{ fontSize: 11 }} /><YAxis allowDecimals={false} tick={{ fontSize: 11 }} /><Tooltip formatter={(v) => [`${v} screenings`]} /><Bar dataKey="count" fill="#1C3A59" radius={[4, 4, 0, 0]} /></BarChart></ResponsiveContainer></div>
                  {adminData.confidence_over_time?.length > 0 && (<div className="dashboard-card"><h3 className="panel-title">Confidence and screening volume over time</h3><p className="chart-context">Average confidence is shown as a line; bars show how many screenings contributed to each day's average.</p><ResponsiveContainer width="100%" height={200}><ComposedChart data={adminData.confidence_over_time} margin={{ top: 5, right: 10, left: -10, bottom: 5 }}><XAxis dataKey="day" tick={{ fontSize: 10 }} tickFormatter={(d) => new Date(d).toLocaleDateString("en-GB", { day: "numeric", month: "short" })} /><YAxis yAxisId="confidence" domain={[0, 100]} tick={{ fontSize: 11 }} tickFormatter={(v) => `${v}%`} /><YAxis yAxisId="volume" orientation="right" allowDecimals={false} tick={{ fontSize: 11 }} /><Tooltip labelFormatter={(d) => new Date(d).toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric" })} formatter={(v, n) => [n === "Avg confidence" ? `${v}%` : v, n]} /><Bar yAxisId="volume" dataKey="count" name="Screenings" fill="#C9A227" fillOpacity={.72} radius={[3, 3, 0, 0]} barSize={22} /><Line yAxisId="confidence" type="monotone" dataKey="avg_confidence" name="Avg confidence" stroke="#1C3A59" strokeWidth={2} dot={{ r: 4, fill: "#1C3A59" }} /></ComposedChart></ResponsiveContainer></div>)}
                </div>
              </div>)}
            </>)}

            {dashTab === "users" && isAdmin && (
              <div className="dashboard-card">
                <div className="users-header"><h3 className="panel-title">System Users ({adminUsers.length})</h3><button className="btn-sm btn-primary-sm" onClick={() => setShowAddUser(!showAddUser)}>{showAddUser ? "Cancel" : "+ Add User"}</button></div>
                {showAddUser && (<div className="add-user-form"><div className="form-grid"><div className="form-field"><label>Full Name *</label><input type="text" placeholder="e.g. Dr. Sarah Kimani" value={newUser.full_name} onChange={(e) => setNewUser({ ...newUser, full_name: e.target.value })} /></div><div className="form-field"><label>Username *</label><input type="text" placeholder="e.g. skimani" value={newUser.username} onChange={(e) => setNewUser({ ...newUser, username: e.target.value })} /></div><div className="form-field"><label>Password *</label><input type="password" placeholder="Set a password" value={newUser.password} onChange={(e) => setNewUser({ ...newUser, password: e.target.value })} /></div><div className="form-field"><label>Role</label><select value={newUser.role} onChange={(e) => setNewUser({ ...newUser, role: e.target.value })}><option value="clinician">Clinician</option><option value="admin">Administrator</option></select></div></div><button className="btn-primary" style={{ marginTop: "0.75rem" }} onClick={addNewUser}>Create User</button></div>)}
                <div className="user-table"><div className="user-row user-row-header"><span>Name</span><span>Username</span><span>Role</span><span>Status</span><span>Registered</span><span>Actions</span></div>{adminUsers.map((u) => (<div key={u.id} className={`user-row ${u.status === "pending" ? "user-row-pending" : u.status === "inactive" ? "user-row-inactive" : ""}`}>{editingUser?.id === u.id ? (<><span><input type="text" className="inline-edit" value={editingUser.full_name} onChange={(e) => setEditingUser({ ...editingUser, full_name: e.target.value })} /></span><span>{u.username}</span><span><select className="inline-edit" value={editingUser.role} onChange={(e) => setEditingUser({ ...editingUser, role: e.target.value })}><option value="clinician">Clinician</option><option value="admin">Admin</option></select></span><span><span className={`status-tag status-${u.status}`}>{u.status}</span></span><span className="recent-date">{new Date(u.created_at).toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric" })}</span><span className="user-actions-cell"><button className="btn-xs" onClick={saveUserEdit}>Save</button><button className="btn-xs" onClick={() => setEditingUser(null)}>Cancel</button></span></>) : (<><span>{u.full_name}</span><span>{u.username}</span><span><span className="role-tag">{u.role}</span></span><span><span className={`status-tag status-${u.status}`}>{u.status}</span></span><span className="recent-date">{new Date(u.created_at).toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric" })}</span><span className="user-actions-cell">{u.id !== user.id && (<>{u.status === "pending" && <button className="btn-xs btn-approve" onClick={() => updateUserStatus(u.id, "active")}>Approve</button>}{u.status === "active" && <button className="btn-xs btn-deactivate" onClick={() => updateUserStatus(u.id, "inactive")}>Deactivate</button>}{u.status === "inactive" && <button className="btn-xs btn-approve" onClick={() => updateUserStatus(u.id, "active")}>Activate</button>}<button className="btn-xs" onClick={() => setEditingUser({ ...u })}>Edit</button></>)}{u.id === user.id && <span className="you-tag">You</span>}</span></>)}</div>))}</div>
                {adminUsers.length === 0 && <p className="no-results">No users registered.</p>}
              </div>
            )}

            <button className="btn-primary" onClick={goToPatients} style={{ maxWidth: "300px", margin: "1.5rem auto 0" }}>Begin screening</button>
          </section>)
        })()}
    </>
  )
}
