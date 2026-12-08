import { useState, useRef, useEffect, useCallback } from "react"
import "./App.css"
import LandingPage from "./components/LandingPage"
import AuthPage from "./components/AuthPage"
import Header from "./components/Header"
import PatientsScreen from "./components/PatientsScreen"
import ResultsScreen from "./components/ResultsScreen"
import DashboardScreen from "./components/DashboardScreen"
import ScreeningAssistant from "./components/ScreeningAssistant"
import ClinicianWorkspace from "./components/ClinicianWorkspace"

// Vite development uses the separately started FastAPI server. In the packaged
// desktop app, the frontend and API are served by the same local server.
const API_URL = import.meta.env.DEV ? "http://localhost:8000" : window.location.origin

// Protected API routes require the signed session cookie in development too.
const apiFetch = (url, options = {}) => fetch(url, { ...options, credentials: "include" })

const SEVERITY_CONFIG = {
  normal:        { color: "#2D8A4E", bg: "#E8F5EC", label: "No Action Required" },
  mild:          { color: "#B8860B", bg: "#FFF8E1", label: "Routine Monitoring" },
  moderate:      { color: "#E07C24", bg: "#FFF3E0", label: "Specialist Referral" },
  severe:        { color: "#D32F2F", bg: "#FFEBEE", label: "Urgent Referral" },
  proliferative: { color: "#7B1FA2", bg: "#F3E5F5", label: "Immediate Referral" },
}

const LOADING_STEPS = [
  { label: "Checking image quality", duration: 1500 },
  { label: "Preparing image for analysis", duration: 2000 },
  { label: "Assessing retinal condition", duration: 3000 },
  { label: "Identifying key regions", duration: 3000 },
  { label: "Verifying important areas", duration: 12000 },
  { label: "Preparing your report", duration: 2000 },
]

const STAGE_COLORS = ["#2D8A4E", "#B8860B", "#E07C24", "#D32F2F", "#7B1FA2"]

function App() {
  const [user, setUser] = useState(null)
  const [authChecked, setAuthChecked] = useState(false)
  const [showLanding, setShowLanding] = useState(import.meta.env.VITE_HOSTED_APP !== 'true')
  const [view, setView] = useState("patients")
  const [patients, setPatients] = useState([])
  const [searchQuery, setSearchQuery] = useState("")
  const [selectedPatient, setSelectedPatient] = useState(null)
  const [showRegister, setShowRegister] = useState(false)
  const [newPatient, setNewPatient] = useState({ patient_id: "", name: "", age: "", sex: "" })
  const [patientHistory, setPatientHistory] = useState([])
  const [dashboardData, setDashboardData] = useState(null)
  const [adminData, setAdminData] = useState(null)
  const [adminUsers, setAdminUsers] = useState([])
  const [systemInfo, setSystemInfo] = useState(null)
  const [dashTab, setDashTab] = useState("overview")
  const [showAddUser, setShowAddUser] = useState(false)
  const [newUser, setNewUser] = useState({ username: "", password: "", full_name: "", role: "clinician" })
  const [editingUser, setEditingUser] = useState(null)
  const [reportDateFrom, setReportDateFrom] = useState("")
  const [reportDateTo, setReportDateTo] = useState("")
  const [selectedFile, setSelectedFile] = useState(null)
  const [previewUrl, setPreviewUrl] = useState(null)
  const [selectedEye, setSelectedEye] = useState("Unknown")
  const [result, setResult] = useState(null)
  const [error, setError] = useState(null)
  const [loading, setLoading] = useState(false)
  const [loadingStep, setLoadingStep] = useState(0)
  const [activeImage, setActiveImage] = useState("heatmap")
  const [showTechnical, setShowTechnical] = useState(false)
  const [clinicalAction, setClinicalAction] = useState(null)
  const [reportDownloaded, setReportDownloaded] = useState(false)
  const [registeringPatient, setRegisteringPatient] = useState(false)
  const [downloadingReport, setDownloadingReport] = useState(false)
  const fileInputRef = useRef(null)
  const loadingTimerRef = useRef(null)

  useEffect(() => {
    const restoreSession = async () => {
      try {
        const response = await apiFetch(`${API_URL}/api/auth/session`, { credentials: "include" })
        if (response.ok) {
          setUser(await response.json())
          setShowLanding(false)
        }
      } finally {
        setAuthChecked(true)
      }
    }
    void restoreSession()
  }, [])

  // ── Data fetchers ──
  const fetchPatients = useCallback(async (query = "") => {
    try {
      const res = await apiFetch(`${API_URL}/api/patients?q=${encodeURIComponent(query)}`)
      const data = await res.json()
      setPatients(Array.isArray(data) ? data : [])
    } catch { setPatients([]) }
  }, [])

  const handleSearch = (e) => { const q = e.target.value; setSearchQuery(q); fetchPatients(q) }

  // ── Patient handlers ──
  const handleRegister = async () => {
    if (registeringPatient) return
    if (!newPatient.patient_id || !newPatient.name) { setError("Patient ID and name are required."); return }
    setRegisteringPatient(true)
    try {
      const res = await apiFetch(`${API_URL}/api/patients`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ ...newPatient, age: newPatient.age ? parseInt(newPatient.age) : null, sex: newPatient.sex || null }),
      })
      const data = await res.json()
      if (!res.ok) { setError(data.detail || "Registration failed."); return }
      setSelectedPatient(data); setShowRegister(false); setNewPatient({ patient_id: "", name: "", age: "", sex: "" }); setError(null); setView("upload")
    } catch { setError("Could not reach the backend.") }
    finally { setRegisteringPatient(false) }
  }

  const handleSelectPatient = (p) => { setSelectedPatient(p); setError(null); setView("upload") }

  const handleViewHistory = async (patient) => {
    setSelectedPatient(patient)
    try {
      const res = await apiFetch(`${API_URL}/api/patients/${patient.id}/screenings`)
      const data = await res.json()
      setPatientHistory(data); setView("history")
    } catch { setError("Could not load screening history.") }
  }

  // ── Analysis handlers ──
  const handleFileChange = (e) => { const file = e.target.files[0]; if (!file) return; setSelectedFile(file); setPreviewUrl(URL.createObjectURL(file)); setResult(null); setError(null) }

  const handleAnalyse = async () => {
    if (!selectedFile || !selectedPatient) return
    setLoading(true); setLoadingStep(0); setError(null); setResult(null); setClinicalAction(null); setReportDownloaded(false)
    let step = 0
    const advanceStep = () => { step++; if (step < LOADING_STEPS.length) { setLoadingStep(step); loadingTimerRef.current = setTimeout(advanceStep, LOADING_STEPS[step].duration) } }
    loadingTimerRef.current = setTimeout(advanceStep, LOADING_STEPS[0].duration)
    const formData = new FormData(); formData.append("file", selectedFile); formData.append("eye", selectedEye)
    try {
      const response = await apiFetch(`${API_URL}/api/patients/${selectedPatient.id}/screenings`, { method: "POST", body: formData })
      const data = await response.json()
      if (!response.ok) { setError(data.detail || "Analysis failed.") } else { setResult(data); setView("results") }
    } catch { setError("Could not reach the backend.") }
    finally { clearTimeout(loadingTimerRef.current); setLoading(false); setLoadingStep(0) }
  }

  const submitClinicalAction = async (action) => {
    const sid = result?.screening_id
    if (!sid) { setClinicalAction(action); return }
    try {
      const res = await apiFetch(`${API_URL}/api/screenings/${sid}/action`, { method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ action }) })
      if (res.ok) { setClinicalAction(action) } else { setClinicalAction(action) }
    } catch { setClinicalAction(action) }
  }

  const handleDownloadReport = async () => {
    if (downloadingReport) return
    if (!result) return
    setDownloadingReport(true)
    try {
      const response = await apiFetch(`${API_URL}/api/report/generate`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(result) })
      if (!response.ok) { const data = await response.json(); setError(data.detail || "Report generation failed."); return }
      const blob = await response.blob(); const url = URL.createObjectURL(blob)
      const a = document.createElement("a"); a.href = url; a.download = `ExplainDR_Report_${result.filename || "screening"}.pdf`
      document.body.appendChild(a); a.click(); document.body.removeChild(a); URL.revokeObjectURL(url)
      setReportDownloaded(true)
    } catch { setError("Could not generate report.") }
    finally { setDownloadingReport(false) }
  }

  const downloadScreeningReport = async (screeningId) => {
    try {
      const res = await apiFetch(`${API_URL}/api/screenings/${screeningId}/report`)
      if (!res.ok) { setError("Could not generate report."); return }
      const blob = await res.blob(); const url = URL.createObjectURL(blob)
      const a = document.createElement("a"); a.href = url; a.download = `ExplainDR_Report_${screeningId}.pdf`
      document.body.appendChild(a); a.click(); document.body.removeChild(a); URL.revokeObjectURL(url)
    } catch { setError("Could not generate report.") }
  }

  const downloadAdminReport = async (type) => {
    const params = new URLSearchParams()
    if (reportDateFrom) params.append("date_from", reportDateFrom)
    if (reportDateTo) params.append("date_to", reportDateTo)
    const endpoint = type === "activity" ? "activity" : "performance"
    const url = `${API_URL}/api/reports/${endpoint}?${params.toString()}`
    try {
      const res = await apiFetch(url)
      if (!res.ok) { setError("Could not generate report."); return }
      const blob = await res.blob(); const u = URL.createObjectURL(blob)
      const a = document.createElement("a"); a.href = u; a.download = `ExplainDR_${type}_Report.pdf`
      document.body.appendChild(a); a.click(); document.body.removeChild(a); URL.revokeObjectURL(u)
    } catch { setError("Could not generate report.") }
  }

  const downloadPatientHistory = async (patientId) => {
    try {
      const res = await apiFetch(`${API_URL}/api/reports/patient/${patientId}/history`)
      if (!res.ok) { setError("Could not generate report."); return }
      const blob = await res.blob(); const u = URL.createObjectURL(blob)
      const a = document.createElement("a"); a.href = u; a.download = `ExplainDR_Patient_History_${patientId}.pdf`
      document.body.appendChild(a); a.click(); document.body.removeChild(a); URL.revokeObjectURL(u)
    } catch { setError("Could not generate report.") }
  }

  // ── Admin handlers ──
  const updateUserStatus = async (userId, status) => {
    try {
      const res = await apiFetch(`${API_URL}/api/admin/users/${userId}`, { method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ status }) })
      if (res.ok) { const updated = await res.json(); setAdminUsers(adminUsers.map(u => u.id === userId ? updated : u)) }
    } catch { setError("Could not update user.") }
  }

  const saveUserEdit = async () => {
    if (!editingUser) return
    try {
      const res = await apiFetch(`${API_URL}/api/admin/users/${editingUser.id}`, { method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ full_name: editingUser.full_name, role: editingUser.role }) })
      if (res.ok) { const updated = await res.json(); setAdminUsers(adminUsers.map(u => u.id === updated.id ? updated : u)); setEditingUser(null) }
    } catch { setError("Could not update user.") }
  }

  const addNewUser = async () => {
    if (!newUser.username || !newUser.password || !newUser.full_name) { setError("All fields required."); return }
    try {
      const res = await apiFetch(`${API_URL}/api/admin/users`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(newUser) })
      const data = await res.json()
      if (!res.ok) { setError(data.detail || "Failed to create user."); return }
      setAdminUsers([data, ...adminUsers]); setShowAddUser(false); setNewUser({ username: "", password: "", full_name: "", role: "clinician" }); setError(null)
    } catch { setError("Could not create user.") }
  }

  // ── Navigation ──
  const goToPatients = () => { setView("patients"); setSelectedFile(null); setPreviewUrl(null); setResult(null); setError(null); setActiveImage("heatmap"); setShowTechnical(false); setSelectedEye("Unknown"); setReportDownloaded(false); if (fileInputRef.current) fileInputRef.current.value = ""; fetchPatients() }
  const goToUpload = () => { setView("upload"); setSelectedFile(null); setPreviewUrl(null); setResult(null); setError(null); setSelectedEye("Unknown"); setClinicalAction(null); setReportDownloaded(false); if (fileInputRef.current) fileInputRef.current.value = "" }

  const goToDashboard = useCallback(async () => {
    setError(null); setDashTab("overview")
    try {
      const res = await apiFetch(`${API_URL}/api/dashboard`); const data = await res.json(); setDashboardData(data)
      if (user?.role === "admin") {
        const adminRes = await apiFetch(`${API_URL}/api/admin/stats`); const ad = await adminRes.json(); setAdminData(ad)
        const usersRes = await apiFetch(`${API_URL}/api/admin/users`); const us = await usersRes.json(); setAdminUsers(Array.isArray(us) ? us : [])
        try { const sysRes = await apiFetch(`${API_URL}/api/system-info`); const si = await sysRes.json(); setSystemInfo(si) } catch { setSystemInfo(null) }
      }
      setView("dashboard")
    } catch { setError("Could not load dashboard.") }
  }, [user])

  useEffect(() => {
    if (!user || user.role === "clinician") return
    const loadInitialData = async () => {
      await Promise.all([fetchPatients(), goToDashboard()])
    }
    void loadInitialData()
  }, [user, fetchPatients, goToDashboard])

  const handleLogout = async () => {
    try { await apiFetch(`${API_URL}/api/auth/logout`, { method: "POST", credentials: "include" }) } catch { /* Clear the local state even if the server is unavailable. */ }
    setUser(null); setView("patients"); setSelectedPatient(null); setResult(null); setDashboardData(null); setAdminData(null); setShowLanding(true)
  }

  const severity = result ? SEVERITY_CONFIG[result.prediction?.severity] : null
  const screeningStep = reportDownloaded ? 5 : clinicalAction ? 4 : view === "results" ? 3 : view === "upload" ? 2 : 1

  // ── RENDER ──
  if (!authChecked) return <div className="app" />
  if (showLanding) return <div className="app"><LandingPage user={user} onEnter={() => { setShowLanding(false); if (user) goToDashboard() }} /></div>
  if (!user) return <div className="app"><AuthPage API_URL={API_URL} onLogin={setUser} onShowLanding={() => setShowLanding(true)} /></div>
  if (user.role === "clinician") return <ClinicianWorkspace user={user} onLogout={handleLogout} />

  return (
    <div className="app">
      <Header user={user} view={view} selectedPatient={selectedPatient} screeningStep={screeningStep} onDashboard={goToDashboard} onPatients={goToPatients} onShowLanding={() => setShowLanding(true)} onLogout={handleLogout} onChangePatient={goToPatients} />

      <main className="main">
        {error && <p className="error-msg">{error}</p>}

        {/* DASHBOARD */}
        {view === "dashboard" && <DashboardScreen dashboardData={dashboardData} adminData={adminData} adminUsers={adminUsers} systemInfo={systemInfo} user={user} dashTab={dashTab} setDashTab={setDashTab} reportDateFrom={reportDateFrom} setReportDateFrom={setReportDateFrom} reportDateTo={reportDateTo} setReportDateTo={setReportDateTo} downloadAdminReport={downloadAdminReport} showAddUser={showAddUser} setShowAddUser={setShowAddUser} newUser={newUser} setNewUser={setNewUser} addNewUser={addNewUser} editingUser={editingUser} setEditingUser={setEditingUser} saveUserEdit={saveUserEdit} updateUserStatus={updateUserStatus} goToPatients={goToPatients} severityConfig={SEVERITY_CONFIG} stageColors={STAGE_COLORS} />}
        {view === "patients" && <PatientsScreen patients={patients} searchQuery={searchQuery} onSearch={handleSearch} onSelectPatient={handleSelectPatient} onViewHistory={handleViewHistory} showRegister={showRegister} onStartRegistration={async () => { setShowRegister(true); try { const res = await apiFetch(`${API_URL}/api/patients/next-id`); const data = await res.json(); setNewPatient({ ...newPatient, patient_id: data.patient_id }) } catch { /* The registration form remains available if the ID request fails. */ } }} newPatient={newPatient} setNewPatient={setNewPatient} onRegister={handleRegister} onCancelRegistration={() => setShowRegister(false)} registrationLoading={registeringPatient} />}

        {/* HISTORY */}
        {view === "history" && selectedPatient && (
          <section className="history-section"><div className="history-card">
            <div className="history-header"><div><h2 className="section-title">Screening History</h2><p className="section-desc">{selectedPatient.name} ({selectedPatient.patient_id}){selectedPatient.age ? ` — ${selectedPatient.age} years` : ""}{selectedPatient.sex ? `, ${selectedPatient.sex}` : ""}</p></div><div className="history-actions"><button className="btn-sm btn-secondary-sm" onClick={() => downloadPatientHistory(selectedPatient.id)}>Download History Report</button><button className="btn-primary btn-sm-pad" onClick={() => { setView("upload"); setError(null) }}>New Screening</button></div></div>
            {patientHistory.length === 0 ? (<p className="no-results">No screenings recorded yet.</p>) : (<div className="history-table"><div className="history-row history-row-header"><span>Date</span><span>Eye</span><span>Result</span><span>Confidence</span><span></span></div>{patientHistory.map((s) => { const sev = SEVERITY_CONFIG[s.severity] || {}; return (<div key={s.id} className="history-row"><span className="history-date">{new Date(s.created_at).toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric" })}</span><span className="history-eye">{s.eye === "OD" ? "Right" : s.eye === "OS" ? "Left" : "—"}</span><span className="history-result"><span className="history-badge" style={{ backgroundColor: sev.color || "#888" }}>Stage {s.prediction_stage}</span>{s.prediction_label}</span><span className="history-confidence">{s.confidence}%{s.confidence < 60 && <span className="confidence-warn" title="Low confidence — review recommended"> ⚠</span>}</span><span><button className="btn-xs" onClick={() => downloadScreeningReport(s.id)}>Report</button></span></div>) })}</div>)}
            <button className="btn-secondary" onClick={goToPatients} style={{ marginTop: "1.5rem" }}>Back to Patients</button>
          </div></section>
        )}

        {/* UPLOAD */}
        {view === "upload" && (
          <section className="upload-section"><div className={`upload-layout ${loading ? "upload-layout-split" : ""}`}>
            <div className="upload-card">
              <h2 className="section-title">Screening</h2><p className="section-desc">Upload a retinal photograph for {selectedPatient?.name || "the patient"}.</p>
              <div className="eye-selector"><label className="eye-label">Eye:</label>{["OD", "OS", "Unknown"].map((eye) => (<button key={eye} className={`eye-btn ${selectedEye === eye ? "eye-active" : ""}`} onClick={() => setSelectedEye(eye)}>{eye === "OD" ? "Right (OD)" : eye === "OS" ? "Left (OS)" : "Unknown"}</button>))}</div>
              {selectedEye === "Unknown" && <p className="eye-warning">⚠ Eye laterality is unknown. Please verify the image before saving this screening.</p>}
              <label className="file-drop" htmlFor="file-input">{previewUrl ? (<img src={previewUrl} alt="Selected fundus" className="preview-img" />) : (<div className="drop-placeholder"><svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" /><polyline points="17 8 12 3 7 8" /><line x1="12" y1="3" x2="12" y2="15" /></svg><span>Select a JPEG or PNG fundus image</span></div>)}<input ref={fileInputRef} id="file-input" type="file" accept="image/jpeg, image/png" onChange={handleFileChange} hidden /></label>
              {selectedFile && <p className="file-name">{selectedFile.name}</p>}
              <button className="btn-primary" onClick={handleAnalyse} disabled={!selectedFile || loading}>{loading ? "Analysing..." : "Analyse Image"}</button>
            </div>
            {loading && (<div className="loading-panel-side"><h3 className="loading-title">Analysis in Progress</h3><div className="loading-steps">{LOADING_STEPS.map((s, i) => (<div key={i} className={`loading-step ${i < loadingStep ? "step-done" : i === loadingStep ? "step-active" : "step-pending"}`}><span className="step-icon">{i < loadingStep ? "✓" : i === loadingStep ? "●" : "○"}</span><span className="step-label">{s.label}</span></div>))}</div><div className="loading-bar-track"><div className="loading-bar-fill" style={{ width: `${((loadingStep + 1) / LOADING_STEPS.length) * 100}%` }} /></div></div>)}
          </div></section>
        )}

        {/* RESULTS */}
        {view === "results" && result && severity && <ResultsScreen result={result} severity={severity} activeImage={activeImage} setActiveImage={setActiveImage} showTechnical={showTechnical} setShowTechnical={setShowTechnical} clinicalAction={clinicalAction} onClinicalAction={submitClinicalAction} onDownloadReport={handleDownloadReport} reportDownloading={downloadingReport} onScreenAnother={goToUpload} onViewHistory={() => handleViewHistory(selectedPatient)} />}
        {view === "results" && result && <ScreeningAssistant key={result.screening_id || result.filename} />}
      </main>

      <footer className="footer"><p>ExplainDR Prototype — MSc Information Technology Thesis Project, Strathmore University. Not for clinical use.</p></footer>
    </div>
  )
}

export default App
