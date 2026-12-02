import { useEffect, useRef, useState } from "react"
import "./ScreeningAssistant.css"

const API_URL = import.meta.env.DEV ? "http://localhost:8000" : window.location.origin
const EXAMPLES = ["How do I start a screening?", "How do I choose or replace an image?", "What does mild NPDR mean?", "How is moderate DR different from severe DR?", "What does the guideline say about referral?"]

export default function ScreeningAssistant({ standalone = false, contextLabel }) {
  const [question, setQuestion] = useState("")
  const [reply, setReply] = useState(null)
  const [error, setError] = useState("")
  const [busy, setBusy] = useState(false)
  const request = useRef(null)
  useEffect(() => () => request.current?.abort(), [])

  async function ask(event) {
    event.preventDefault()
    if (!question.trim() || busy) return
    const controller = new AbortController()
    request.current = controller
    setBusy(true)
    setReply(null)
    setError("")
    const timeout = setTimeout(() => controller.abort(), 15000)
    try {
      const response = await fetch(`${API_URL}/api/demo/assistant/question`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question }), signal: controller.signal,
      })
      if (!response.ok) throw new Error(response.status === 404
        ? "The educational demo is not enabled on this server."
        : "The answer is unavailable. Please try again.")
      setReply(await response.json())
    } catch (err) {
      setError(err.name === "AbortError" ? "The request stopped. Please try again." : err.message)
    } finally {
      clearTimeout(timeout)
      setBusy(false)
    }
  }

  const card = <aside className="screening-assistant" aria-labelledby="assistant-title">
    <p className="assistant-eyebrow">EDUCATIONAL DEMO</p>
    <h2 id="assistant-title">Screening assistant</h2>
    <p className="assistant-label">Source-checked demo information. Clinical review pending.</p>
    <p>Ask for app steps or general reference information. This demo does not read patient records or decide care.</p>
    {contextLabel && <p className="assistant-label">Reviewing: {contextLabel}</p>}
    <h3>How can I help?</h3>
    <div className="assistant-examples">{EXAMPLES.map(example => <button key={example} type="button"
      disabled={busy} onClick={() => { setQuestion(example); setReply(null); setError("") }}>{example}</button>)}</div>
    <form onSubmit={ask}>
      <label htmlFor="assistant-question">Your question</label>
      <textarea id="assistant-question" value={question} maxLength={2000} rows={3} disabled={busy}
        onChange={event => { setQuestion(event.target.value); setReply(null); setError("") }} />
      <button className="assistant-ask" type="submit" disabled={busy || !question.trim()}>{busy ? "Finding an answer…" : "Ask a question"}</button>
    </form>
    <div aria-live="polite" aria-busy={busy}>
      {error && <p role="alert">{error}</p>}
      {reply && <div className="assistant-reply"><p className="assistant-label">{reply.label}</p><p>{reply.message}</p>
        {reply.sources?.map(source => <p key={source.url || source.title}>{source.url
          ? <a href={source.url} target="_blank" rel="noreferrer">{source.title}</a>
          : <strong>{source.title}</strong>}<br />{source.section}</p>)}
      </div>}
    </div>
    <p className="assistant-note">Fixed demo answers · Rule-based selection · No trained Gemma</p>
  </aside>
  return standalone ? <main className="assistant-demo-page"><header><strong>Explain<span>DR</span></strong><p>Educational defence demonstration</p></header>{card}<a href="./">Return to ExplainDR</a></main> : card
}
