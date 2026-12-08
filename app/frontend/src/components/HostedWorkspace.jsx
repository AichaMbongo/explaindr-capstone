import { useEffect, useState } from 'react'
import './HostedWorkspace.css'

export default function HostedWorkspace({ children }) {
  const [ready, setReady] = useState(null)
  const [accepted, setAccepted] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  useEffect(() => {
    const controller = new AbortController()
    fetch('/api/workspace', {credentials: 'include', cache: 'no-store', signal: controller.signal})
      .then(async response => {
        const result = await response.json()
        if (!response.ok) throw Error(result.detail || 'The workspace could not be checked.')
        setReady(result.ready)
      }).catch(err => { if (err.name !== 'AbortError') { setError(err.message); setReady(false) } })
    return () => controller.abort()
  }, [])

  async function enter(role = 'clinician') {
    if (busy) return
    setBusy(true); setError('')
    try {
      if (!ready) {
        const response = await fetch('/api/workspace', {method: 'POST', credentials: 'include',
          headers: {'Content-Type': 'application/json'}, body: JSON.stringify({fictional_only: accepted})})
        const result = await response.json()
        if (!response.ok) throw Error(result.detail || 'The workspace could not be created.')
      }
      const response = await fetch('/api/auth/login', {method: 'POST', credentials: 'include',
        headers: {'Content-Type': 'application/json'}, body: JSON.stringify({username: role,
          password: role === 'admin' ? 'DemoAdmin123!' : 'DemoClinician123!'})})
      const result = await response.json()
      if (!response.ok) throw Error(result.detail || 'Sign-in could not finish.')
      window.location.reload()
    } catch (err) { setError(err.message); setBusy(false) }
  }

  return <>
    <div className="hosted-notice"><strong>Online research application</strong><span>Fictional records and permitted research images only. Not for clinical use.</span><a href="https://explaindr.vercel.app/">Interactive project demo</a></div>
    {ready ? <>
      <details className="hosted-options"><summary>Workspace and research accounts</summary>
        <p>Records are saved for this browser’s workspace and can be reopened after refresh or server restart. Clearing cookies or switching browsers loses access to this workspace. Saved workspaces expire 30 days after their last saved change.</p>
        <p>The online version needs internet. Images can be up to 3 MiB, with eight images and twelve analyses per research workspace. <a href="https://github.com/AichaMbongo/explaindr-capstone/releases/tag/windows-v1.1.0">Use the Windows application offline.</a></p>
        <p>Fictional accounts: clinician / DemoClinician123! · admin / DemoAdmin123!.</p>
        <button disabled={busy} onClick={() => enter('clinician')}>Open clinician account</button>{' '}
        <button disabled={busy} onClick={() => enter('admin')}>Open administrator account</button>
      </details>
      {error && <p role="alert" className="hosted-error">{error}</p>}
      {children}
    </> : <main className="hosted-entry"><div className="hosted-entry-card">
      <p className="hosted-eyebrow">ExplainDR</p><h1>Explore the working application</h1>
      <p>Upload a fundus image to run the retinal model, compare visual explanations, ask supported questions and save a fictional assessment and report.</p>
      <p>Your browser gets a separate research workspace. Records are saved on the server and remain available when you reopen this browser. Keep its cookies to retain access; this workspace is not shared with other visitors.</p>
      <p>Use fictional identities and images you have permission to upload. Do not enter real patient information. Saved workspaces expire 30 days after their last saved change. Online uploads are limited to 3 MiB and eight images per workspace.</p>
      <label className="hosted-consent"><input type="checkbox" checked={accepted} onChange={event => setAccepted(event.target.checked)} />I will use fictional records and permitted research images only.</label>
      {error && <p role="alert" className="hosted-error">{error}</p>}
      <button className="hosted-enter" disabled={ready === null || !accepted || busy} onClick={() => enter()}>{ready === null ? 'Checking your workspace…' : busy ? 'Opening your workspace…' : 'Open research workspace'}</button>
      <p className="hosted-links"><a href="https://explaindr.vercel.app/">Interactive project demo</a> · <a href="https://github.com/AichaMbongo/explaindr-capstone/releases/tag/windows-v1.1.0">Download for offline use</a></p>
    </div></main>}
  </>
}
