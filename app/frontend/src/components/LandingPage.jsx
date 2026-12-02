import { useState } from "react"

export default function LandingPage({ user, onEnter }) {
  const [expandedStage, setExpandedStage] = useState(null)
  return (
    <div className="landing">
      <nav className="landing-nav">
        <button type="button" className="logo logo-button" onClick={() => window.scrollTo(0, 0)} aria-label="Back to the top of the page">
          <svg className="logo-icon" width="22" height="22" viewBox="0 0 32 32" fill="none"><circle cx="16" cy="16" r="14" stroke="currentColor" strokeWidth="1.5"/><circle cx="16" cy="16" r="7" stroke="currentColor" strokeWidth="1.5"/><circle cx="16" cy="16" r="3" fill="currentColor"/><line x1="16" y1="2" x2="16" y2="8" stroke="currentColor" strokeWidth="1.5"/><line x1="16" y1="24" x2="16" y2="30" stroke="currentColor" strokeWidth="1.5"/><line x1="2" y1="16" x2="8" y2="16" stroke="currentColor" strokeWidth="1.5"/><line x1="24" y1="16" x2="30" y2="16" stroke="currentColor" strokeWidth="1.5"/></svg>
          {" "}Explain<span className="logo-accent">DR</span>
        </button>
        <button className="btn-primary landing-cta-sm" onClick={onEnter}>
          {user ? "Dashboard" : "Sign In"}
        </button>
      </nav>

      <section className="landing-hero">
        <div className="hero-content">
          <h2 className="hero-title">Explainable AI for<br />Diabetic Retinopathy Screening</h2>
          <p className="hero-desc">
            ExplainDR is a screening tool that helps healthcare workers check for signs of
            diabetic eye disease in retinal photographs. The system uses artificial intelligence
            to assess each image and clearly shows which parts of the eye it looked at — so
            you can see <em>why</em> it reached its result.
          </p>
          <button className="btn-primary hero-cta" onClick={onEnter}>
            {user ? "Go to Dashboard" : "Get Started"}
          </button>
        </div>
        <div className="hero-image">
          <img src="/hero-eye.png" alt="Eye examination at a clinical facility" />
        </div>
      </section>

      <section className="landing-features">
        <h3 className="features-title">How It Works</h3>
        <div className="features-grid">
          <div className="feature-card"><div className="feature-icon"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M23 19a2 2 0 0 1-2 2H3a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h4l2-3h6l2 3h4a2 2 0 0 1 2 2z"/><circle cx="12" cy="13" r="4"/></svg></div><h4>Upload Fundus Image</h4><p>Capture a retinal photograph using a standard fundus camera and upload the image through the screening interface.</p></div>
          <div className="feature-card"><div className="feature-icon"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M12 2a7 7 0 0 1 7 7c0 2.38-1.19 4.47-3 5.74V17a2 2 0 0 1-2 2h-4a2 2 0 0 1-2-2v-2.26C6.19 13.47 5 11.38 5 9a7 7 0 0 1 7-7z"/><line x1="9" y1="21" x2="15" y2="21"/></svg></div><h4>AI Classification</h4><p>The system uses an EfficientNet-B0 deep learning model to assess the image and predict the diabetic retinopathy severity stage (0–4).</p></div>
          <div className="feature-card"><div className="feature-icon"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/><line x1="11" y1="8" x2="11" y2="14"/><line x1="8" y1="11" x2="14" y2="11"/></svg></div><h4>Visual Explanations</h4><p>Grad-CAM and LIME explainability methods highlight which retinal regions influenced the prediction, helping clinicians understand and trust the result.</p></div>
          <div className="feature-card"><div className="feature-icon"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/><polyline points="10 9 9 9 8 9"/></svg></div><h4>Clinical Reports</h4><p>Generate downloadable PDF screening reports with the prediction, confidence scores, explanation images, and referral recommendations.</p></div>
        </div>
      </section>

      <section className="landing-stages">
        <h3 className="features-title">Stages of Diabetic Eye Disease</h3>
        <p className="features-subtitle">Diabetic retinopathy is damage to the blood vessels in the back of the eye caused by diabetes. It gets worse in stages.</p>
        <div className="stages-row">
          {[
            { stage: 0, label: "No DR", color: "#2D8A4E", desc: "The eye looks healthy — no signs of damage from diabetes.", tip: "DR stands for Diabetic Retinopathy. At this stage, the small blood vessels in the retina show no signs of damage." },
            { stage: 1, label: "Mild", color: "#B8860B", desc: "Very small swellings (microaneurysms) appear in the tiny blood vessels of the eye.", tip: "Microaneurysms are tiny balloon-like bulges in the small blood vessels of the retina. They are usually the first visible sign of diabetic eye damage." },
            { stage: 2, label: "Moderate", color: "#E07C24", desc: "More blood vessels are affected. Small bleeds or fatty deposits may appear in the retina.", tip: "As more blood vessels become damaged, they may leak blood (haemorrhages) or fluid containing fats (hard exudates) into the retina." },
            { stage: 3, label: "Severe", color: "#D32F2F", desc: "Many blood vessels are blocked, starving parts of the retina of blood supply.", tip: "When many blood vessels are blocked, the retina sends signals to grow new blood vessels. This is a warning sign. Urgent specialist referral is needed." },
            { stage: 4, label: "Proliferative", color: "#7B1FA2", desc: "New, fragile blood vessels grow on the retina. These can bleed and cause vision loss.", tip: "The new blood vessels are fragile and grow in the wrong places. They can bleed into the eye or pull on the retina, potentially causing blindness." },
          ].map((s) => {
            const tipId = `stage-${s.stage}-details`
            const isExpanded = expandedStage === s.stage
            return (
            <div key={s.stage} className="stage-card" style={{ borderTopColor: s.color }}>
              <span className="stage-num" style={{ color: s.color }}>Stage {s.stage}</span>
              <strong>{s.label}</strong>
              <p>{s.desc}</p>
              <button type="button" className="info-btn" aria-expanded={isExpanded} aria-controls={tipId} aria-label={`Learn more about Stage ${s.stage}: ${s.label}`} onClick={() => setExpandedStage(isExpanded ? null : s.stage)}>?</button>
              {isExpanded && <div id={tipId} className="info-tip" role="region" aria-label={`Stage ${s.stage} details`}>{s.tip}</div>}
            </div>
          )})}
        </div>
        <p className="dme-note">
          <strong>Important:</strong> Diabetic macular edema (swelling of the central retina)
          can occur at any stage and may cause rapid vision loss. This system screens for
          retinopathy stages only — macular edema requires separate clinical assessment.
        </p>
      </section>

      <section className="landing-about">
        <div className="about-content">
          <h3 className="features-title">About This Project</h3>
          <p>ExplainDR is a research prototype developed as part of an MSc Information Technology thesis at <strong>Strathmore University</strong>, Nairobi, Kenya.</p>
          <p>The system combines <strong>EfficientNet-B0</strong> for lightweight classification with <strong>Grad-CAM</strong> and <strong>LIME</strong> explainability methods to provide visual evidence supporting each screening result.</p>
        </div>
      </section>

      <footer className="landing-footer">
        <p>ExplainDR Prototype — MSc Information Technology Thesis Project, Strathmore University. Not for clinical use.</p>
        <button className="btn-primary" onClick={onEnter}>{user ? "Go to Dashboard" : "Sign In to ExplainDR"}</button>
      </footer>
    </div>
  )
}
