import { useEffect, useRef, useState } from "react"
import "./ScreeningAssistant.css"

const API_URL = import.meta.env.DEV ? "http://localhost:8000" : window.location.origin
const QUICK_QUESTIONS = [
  "What does mild NPDR mean?",
  "What did the model predict for the left eye?",
  "What do the ADA's 2026 Standards of Care recommend regarding referral for moderate NPDR?",
]

function Answer({ reply }) {
  return <div className="assistant-reply">
    {reply.question && <strong>{reply.question}</strong>}
    <p>{reply.message}</p>
    {reply.record_context && <p className="assistant-note">
      Screening {reply.record_context.encounter_id} · {reply.record_context.eye} eye · Revision {reply.record_context.revision}
      {reply.fields_used?.length ? ` · Fields used: ${reply.fields_used.join(", ")}` : ""}
    </p>}
    {reply.sources?.map(source => <p key={source.id} className="assistant-note">
      {source.url?.startsWith("https://")
        ? <a href={source.url} target="_blank" rel="noreferrer">{source.title}</a>
        : <strong>{source.title}</strong>}
      {source.publication_year && ` (${source.publication_year})`}
      <br />{source.location}
    </p>)}
    {reply.follow_up_note && <p className="assistant-note">{reply.follow_up_note}</p>}
  </div>
}

export default function ResearchScreeningAssistant({ packet, contextLabel }) {
  const [question, setQuestion] = useState("")
  const [turns, setTurns] = useState([])
  const [examples, setExamples] = useState([])
  const [available, setAvailable] = useState(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState("")
  const request = useRef(null)
  const latest = useRef(null)

  useEffect(() => {
    const controller = new AbortController()
    fetch(`${API_URL}/api/assistant/examples`, { credentials: "include", signal: controller.signal })
      .then(async response => {
        if (!response.ok) throw Error("The screening assistant is unavailable in this configuration.")
        const payload = await response.json()
        setExamples(payload.examples)
        setAvailable(true)
      })
      .catch(error => { if (error.name !== "AbortError") { setAvailable(false); setError(error.message) } })
    return () => { controller.abort(); request.current?.abort() }
  }, [])

  useEffect(() => {
    latest.current?.scrollIntoView({ block: "nearest" })
  }, [turns])

  async function submit(path, body, onSuccess) {
    if (busy) return
    const controller = new AbortController()
    request.current = controller
    setBusy(true)
    setError("")
    const timeout = setTimeout(() => controller.abort(), 15000)
    try {
      const response = await fetch(`${API_URL}/api/assistant/${path}`, {
        method: "POST", credentials: "include", headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body), signal: controller.signal,
      })
      const result = await response.json()
      if (!response.ok) throw Error(typeof result.detail === "string" ? result.detail : "The question could not be checked.")
      onSuccess(result)
    } catch (error) {
      setError(error.name === "AbortError" ? "The request timed out. Please try again." : error.message)
    } finally {
      clearTimeout(timeout)
      setBusy(false)
    }
  }

  function ask(event) {
    event.preventDefault()
    const text = question.trim()
    if (!text) return
    submit("chat", { question: text, selection: {
      session_id: packet.session_id, assessment_id: packet.assessment_id,
      eye: packet.eye, expected_revision: packet.revision,
    } }, reply => {
      setTurns(previous => [...previous, { question: text, reply }].slice(-12))
      setQuestion("")
    })
  }

  return <aside className="screening-assistant" aria-labelledby="research-assistant-title">
    <p className="assistant-eyebrow">RESEARCH PREVIEW</p>
    <h2 id="research-assistant-title">Screening assistant</h2>
    <p className="assistant-label">Source-checked references and authorised screening information. Clinical validation remains future work.</p>
    <p className="assistant-note">Reviewing {contextLabel}</p>
    {available && <>
      <div className="assistant-examples">{QUICK_QUESTIONS.map(example => <button key={example} type="button"
        disabled={busy} onClick={() => setQuestion(example)}>{example}</button>)}</div>
      <label className="assistant-more-examples">More example questions
        <select value="" disabled={busy} onChange={event => setQuestion(event.target.value)}>
          <option value="">Choose a question</option>
          {examples.filter(example => !QUICK_QUESTIONS.includes(example)).map(example =>
            <option key={example} value={example}>{example}</option>)}
        </select>
      </label>
      <div role="log" aria-label="Screening conversation" className="assistant-conversation">
        {turns.map((turn, index) => <section key={`${index}-${turn.question}`}>
          <p className="assistant-user-question">{turn.question}</p>
          {(turn.reply.parts || [turn.reply]).map((part, partIndex) => <Answer key={partIndex} reply={part} />)}
        </section>)}
        <div ref={latest} />
      </div>
      <form onSubmit={ask}>
        <label htmlFor="research-assistant-question">Your question</label>
        <textarea id="research-assistant-question" rows={3} maxLength={2000} value={question}
          disabled={busy} onChange={event => setQuestion(event.target.value)} />
        <p className="assistant-note">For several requests, enter complete questions separated by a semicolon.</p>
        <button className="assistant-ask" type="submit" disabled={busy || !question.trim()}>{busy ? "Checking…" : "Ask a question"}</button>
      </form>
      {turns.length > 0 && <button className="assistant-reset" type="button" disabled={busy}
        onClick={() => submit("reset", {}, () => { setTurns([]); setQuestion("") })}>New conversation</button>}
    </>}
    {available === null && <p role="status">Loading screening questions…</p>}
    {error && <p role="alert">{error}</p>}
  </aside>
}
