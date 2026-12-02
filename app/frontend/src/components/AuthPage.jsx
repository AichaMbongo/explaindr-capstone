import { useState } from "react"

export default function AuthPage({ API_URL, onLogin, onShowLanding }) {
  const [authView, setAuthView] = useState("login")
  const [form, setForm] = useState({ username: "", password: "", full_name: "", role: "clinician" })
  const [error, setError] = useState(null)
  const [submitting, setSubmitting] = useState(false)

  const handleLogin = async () => {
    if (submitting) return
    setError(null)
    setSubmitting(true)
    try {
      const res = await fetch(`${API_URL}/api/auth/login`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify({ username: form.username, password: form.password }),
      })
      const data = await res.json()
      if (!res.ok) { setError(data.detail || "Login failed."); return }
      if (data.error) { setError(data.error === "pending" ? "Your account is pending admin approval." : "Your account has been deactivated."); return }
      onLogin(data)
    } catch { setError("Could not reach the server.") }
    finally { setSubmitting(false) }
  }

  const handleRegister = async () => {
    if (submitting) return
    setError(null)
    if (!form.username || !form.password || !form.full_name) { setError("All fields are required."); return }
    setSubmitting(true)
    try {
      const res = await fetch(`${API_URL}/api/auth/register`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(form),
      })
      const data = await res.json()
      if (!res.ok) { setError(data.detail || "Registration failed."); return }
      if (data.status === "pending") {
        setError(null)
        setAuthView("login")
        setForm({ username: "", password: "", full_name: "", role: "clinician" })
        alert("Registration successful! Your account is pending approval by an administrator.")
        return
      }
      onLogin(data)
    } catch { setError("Could not reach the server.") }
    finally { setSubmitting(false) }
  }

  return (
    <div className="auth-page">
      <div className="auth-image">
        <img src="/hero-eye.png" alt="Eye examination" />
        <div className="auth-image-overlay">
          <h2>ExplainDR</h2>
          <p>AI-powered diabetic retinopathy screening with transparent, explainable results.</p>
        </div>
      </div>
      <div className="auth-panel">
        <div className="auth-card">
          <button type="button" className="logo logo-button auth-logo" onClick={onShowLanding} aria-label="Go to ExplainDR home page">
            <svg className="logo-icon" width="28" height="28" viewBox="0 0 32 32" fill="none"><circle cx="16" cy="16" r="14" stroke="currentColor" strokeWidth="1.5"/><circle cx="16" cy="16" r="7" stroke="currentColor" strokeWidth="1.5"/><circle cx="16" cy="16" r="3" fill="currentColor"/><line x1="16" y1="2" x2="16" y2="8" stroke="currentColor" strokeWidth="1.5"/><line x1="16" y1="24" x2="16" y2="30" stroke="currentColor" strokeWidth="1.5"/><line x1="2" y1="16" x2="8" y2="16" stroke="currentColor" strokeWidth="1.5"/><line x1="24" y1="16" x2="30" y2="16" stroke="currentColor" strokeWidth="1.5"/></svg>
            {" "}Explain<span className="logo-accent">DR</span>
          </button>
          <p className="auth-subtitle">Explainable Diabetic Retinopathy Screening</p>

          <div className="auth-tabs">
            <button className={`auth-tab ${authView === "login" ? "auth-tab-active" : ""}`} disabled={submitting} onClick={() => { setAuthView("login"); setError(null) }}>Sign In</button>
            <button className={`auth-tab ${authView === "register" ? "auth-tab-active" : ""}`} disabled={submitting} onClick={() => { setAuthView("register"); setError(null) }}>Register</button>
          </div>

          {authView === "login" && (
            <div className="auth-form">
              <div className="form-field"><label>Username</label><input type="text" value={form.username} onChange={(e) => setForm({ ...form, username: e.target.value })} placeholder="Enter your username" /></div>
              <div className="form-field"><label>Password</label><input type="password" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} placeholder="Enter your password" onKeyDown={(e) => e.key === "Enter" && handleLogin()} /></div>
              <button className="btn-primary" onClick={handleLogin} disabled={submitting}>{submitting ? "Signing in..." : "Sign In"}</button>
            </div>
          )}

          {authView === "register" && (
            <div className="auth-form">
              <div className="form-field"><label>Full Name</label><input type="text" value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} placeholder="e.g. Dr. Sarah Kimani" /></div>
              <div className="form-field"><label>Username</label><input type="text" value={form.username} onChange={(e) => setForm({ ...form, username: e.target.value })} placeholder="Choose a username" /></div>
              <div className="form-field"><label>Password</label><input type="password" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} placeholder="Choose a password" /></div>
              <p>New clinician accounts need administrator approval.</p>
              <button className="btn-primary" onClick={handleRegister} disabled={submitting}>{submitting ? "Creating account..." : "Create Account"}</button>
            </div>
          )}

          {error && <p className="error-msg">{error}</p>}
        </div>
      </div>
    </div>
  )
}
