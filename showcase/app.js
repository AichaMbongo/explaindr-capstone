'use strict';
const state = { step: 0, eye: 'Right', imageSelected: false, view: 'original', saved: null, reopened: false };
const content = document.querySelector('#demo-content');
const back = document.querySelector('#demo-back');
const next = document.querySelector('#demo-next');
const guide = { active: false, paused: false, eyeChosen: false, viewed: new Set(), questionAnswered: false, target: null, cueKey: null, motionKey: null, frame: null };
const guideToolbar = document.querySelector('#guide-toolbar');
const guideStart = document.querySelector('#guide-start');
const guideSession = document.querySelector('#guide-session');
const guideInstruction = document.querySelector('#guide-instruction');
const guidePositionNote = document.querySelector('#guide-position-note');
const guidePause = document.querySelector('#guide-pause');
const guidePointer = document.querySelector('#guide-pointer');
const bankPromise = fetch('answers.json').then(response => {
  if (!response.ok) throw new Error('Preview answer library unavailable');
  return response.json();
}).catch(() => null);

function retinalView(mode = 'original') {
  const heat = mode === 'gradcam' ? '<circle cx="160" cy="160" r="145" fill="#3439b0" opacity=".3"/><ellipse cx="208" cy="149" rx="82" ry="88" fill="url(#hot)" clip-path="url(#retina-clip)"/>' : '';
  const lime = mode === 'lime' ? '<g clip-path="url(#retina-clip)" fill="#f6de4760" stroke="#ffe469" stroke-width="3"><path d="M196 95L224 82L245 101L238 128L208 136L190 117Z"/><path d="M170 196L198 185L215 207L203 235L177 229L161 213Z"/><path d="M245 156L269 146L286 167L274 189L249 186L237 169Z"/></g>' : '';
  return `<svg role="img" aria-label="${mode === 'original' ? 'Illustrative retinal image' : mode === 'gradcam' ? 'Simulated Grad-CAM heatmap' : 'Simulated LIME highlighted regions'}" viewBox="0 0 320 320"><use href="#fundus"/>${heat}${lime}</svg>`;
}
function render() {
  document.querySelectorAll('[data-step]').forEach(button => {
    if (Number(button.dataset.step) === state.step) button.setAttribute('aria-current', 'step');
    else button.removeAttribute('aria-current');
    button.setAttribute('aria-label', `Step ${Number(button.dataset.step) + 1}: ${button.querySelector('div').childNodes[0].textContent}`);
  });
  document.querySelector('#eye-badge').textContent = `${state.eye} eye (${state.eye === 'Right' ? 'OD' : 'OS'})`;
  document.querySelector('#step-count').textContent = `Step ${state.step + 1} of 6`;
  back.disabled = state.step === 0;
  next.textContent = state.step === 5 ? 'Start again' : 'Continue';
  next.disabled = state.step === 2 && !state.imageSelected;
  const panels = [
    `<h3>Begin with a fictional record.</h3><p class="panel-text">In the local application, clinicians select or create a patient record. Patients do not need login accounts.</p><div class="record-option"><span>D</span><div><strong>Demo participant</strong><small>Research ID: DEMO-001</small></div><span class="fictional">Fictional record</span></div><p class="panel-note">This public preview has no patient registration or sign-in. The record is only an illustration.</p>`,
    `<h3>Which eye are we reviewing?</h3><p class="panel-text">Eye selection stays visible through the assessment, results and stored-result questions.</p><div class="eye-options">${['Right','Left'].map(eye => `<button class="eye-choice" data-eye="${eye}" aria-pressed="${state.eye === eye}"><svg aria-hidden="true"><use href="#eye-icon"/></svg><strong>${eye} eye</strong><small>${eye === 'Right' ? 'OD' : 'OS'}</small></button>`).join('')}</div><p class="panel-note">The choice updates this fictional example only.</p>`,
    `<h3>Select the demonstration image.</h3><p class="panel-text">The actual application accepts local fundus photographs. Here, we use a drawing so you can explore without uploading anything.</p><div class="sample-picker">${retinalView()}<div><p>Built-in retinal illustration<br>No real patient image or model inference.</p><button class="button outline" id="select-sample">${state.imageSelected ? 'Illustration selected' : 'Use demonstration image'}</button>${state.imageSelected ? '<p class="inline-success">✓ Ready to explore the illustrative result.</p>' : ''}</div></div>`,
    `<h3>Examine the suggestion and its context.</h3><div class="view-tabs" role="tablist" aria-label="Illustrative explanation views">${[['original','Original'],['gradcam','Grad-CAM'],['lime','LIME']].map(([value,label]) => `<button id="tab-${value}" role="tab" aria-selected="${state.view === value}" aria-controls="result-view" tabindex="${state.view === value ? '0' : '-1'}" data-view="${value}">${label}</button>`).join('')}</div><div class="result-layout" id="result-view" role="tabpanel" aria-labelledby="tab-${state.view}"><div class="result-image">${retinalView(state.view)}<small>Illustrative views · not recorded model outputs</small></div><div class="result-copy"><span class="grade-label">Illustrative suggestion</span><strong class="grade-big">Moderate DR</strong><span class="review-tag">Human review required</span><p>In the real application, the grade comes from the local classifier. This example is predetermined.</p></div></div><p class="method-caption">${state.view === 'original' ? 'Keep the original image available for comparison. This is a drawing, not a clinical photograph.' : state.view === 'gradcam' ? 'Grad-CAM provides a rough spatial view of model influence. This simulated heatmap does not identify lesions.' : 'LIME tests masked image regions against the model. These simulated highlights do not confirm lesions.'}</p>`,
    `<h3>Ask about the explanation methods.</h3><p class="panel-text">Try two technical reference answers from the application's fixed answer library. This preview does not inspect images or retrieve real records.</p><div class="question-examples"><button data-question="What does Grad-CAM show?">What does Grad-CAM show?</button><button data-question="Explain LIME in simple English.">Explain LIME in simple English.</button></div><form class="ask-form" id="ask-form"><label class="visually-hidden" for="question-input">Your question about Grad-CAM or LIME</label><input id="question-input" name="question" placeholder="Ask about Grad-CAM or LIME…" maxlength="240" autocomplete="off" required><button class="button primary" type="submit">Ask</button></form><span class="field-label">Two supported topics in this preview. Unmatched questions receive a fallback.</span><div id="answer-output" aria-live="polite"></div>`,
    `<h3>${state.reopened ? 'Revisit the sample assessment.' : 'Keep the human review separate.'}</h3><p class="panel-text">The local application saves the AI result alongside a separate assessment and notes. Here, you can save and reopen a fictional summary for this page visit.</p><div class="record-summary"><dl><dt>Record</dt><dd>DEMO-001 · fictional</dd><dt>Eye</dt><dd>${state.saved && state.reopened ? state.saved.eye : state.eye} eye</dd><dt>AI suggestion</dt><dd>Moderate DR · illustrative</dd><dt>Review status</dt><dd>Human review required</dd></dl></div><div class="history-controls"><button class="button primary" id="save-sample">Save sample assessment</button><button class="button outline" id="reopen-sample" ${state.saved ? '' : 'disabled'}>Reopen sample history</button></div><p id="save-status" class="inline-success" role="status">${state.reopened ? '✓ The saved fictional summary is displayed above.' : state.saved ? '✓ Sample saved for this page visit.' : ''}</p><p class="panel-note">No clinical decision is made. The sample stays in browser memory only and clears when the page is refreshed.</p>`
  ];
  content.innerHTML = panels[state.step];
  content.querySelectorAll('[data-eye]').forEach(button => button.addEventListener('click', () => { state.eye = button.dataset.eye; state.saved = null; state.reopened = false; guide.eyeChosen = true; render(); }));
  content.querySelector('#select-sample')?.addEventListener('click', () => { state.imageSelected = true; render(); });
  content.querySelectorAll('[data-view]').forEach(button => button.addEventListener('click', () => { state.view = button.dataset.view; guide.viewed.add(state.view); render(); content.querySelector(`[data-view="${state.view}"]`).focus(); }));
  content.querySelector('.view-tabs')?.addEventListener('keydown', event => {
    const modes = ['original','gradcam','lime'];
    if (!['ArrowLeft','ArrowRight','Home','End'].includes(event.key)) return;
    event.preventDefault();
    let index = modes.indexOf(state.view);
    index = event.key === 'Home' ? 0 : event.key === 'End' ? 2 : (index + (event.key === 'ArrowRight' ? 1 : 2)) % 3;
    state.view = modes[index]; guide.viewed.add(state.view); render(); content.querySelector(`[data-view="${state.view}"]`).focus();
  });
  content.querySelectorAll('[data-question]').forEach(button => button.addEventListener('click', () => {
    content.querySelector('#question-input').value = button.dataset.question; answerQuestion(button.dataset.question);
  }));
  content.querySelector('#ask-form')?.addEventListener('submit', event => { event.preventDefault(); answerQuestion(content.querySelector('#question-input').value); });
  content.querySelector('#save-sample')?.addEventListener('click', () => { state.saved = { eye: state.eye }; state.reopened = false; render(); });
  content.querySelector('#reopen-sample')?.addEventListener('click', () => { if (state.saved) { state.reopened = true; render(); } });
  refreshGuide();
}
async function answerQuestion(question) {
  const output = content.querySelector('#answer-output');
  if (!output) return;
  const token = Symbol(); output.requestToken = token;
  const bank = await bankPromise;
  if (!output.isConnected || output.requestToken !== token) return;
  const normalise = text => text.toLowerCase().replace(/[^a-z0-9]+/g,' ').trim();
  const entry = bank?.answers.find(answer => answer.questions.some(variant => normalise(variant) === normalise(question)));
  output.className = 'preview-answer'; output.replaceChildren();
  const label = document.createElement('span');
  const body = document.createElement('p');
  label.textContent = entry ? 'Fixed reference answer' : 'Preview fallback';
  body.textContent = entry ? entry.answer : bank ? 'This preview answers supported Grad-CAM and LIME questions only. Please try one of the examples. It cannot diagnose, prescribe, decide referral or interpret this image.' : 'The preview answer library could not be loaded. Please consult the project repository and try again later.';
  output.append(label,body);
  for (const source of entry?.sources ?? []) {
    const link = document.createElement('a');link.textContent = `Source: ${source.title}`;link.href = source.url;output.append(link);
  }
  if (entry) guide.questionAnswered = true;
  refreshGuide();
}
function guideCue() {
  if (state.step === 0) return { selector: '#demo-next', text: 'Choose Continue to begin with the fictional record.' };
  if (state.step === 1) return guide.eyeChosen
    ? { selector: '#demo-next', text: 'Continue to select the demonstration image.' }
    : { selector: `[data-eye="${state.eye}"]`, anchor: '.eye-options', text: 'Choose the eye you want to review. Either eye works in this demo.' };
  if (state.step === 2) return state.imageSelected
    ? { selector: '#demo-next', text: 'Continue to explore the illustrative result.' }
    : { selector: '#select-sample', text: 'Select the demonstration image. Nothing is uploaded.' };
  if (state.step === 3) {
    if (!guide.viewed.has('gradcam')) return { selector: '#tab-gradcam', anchor: '.view-tabs', text: 'Choose Grad-CAM to explore the illustrative heatmap.' };
    if (!guide.viewed.has('lime')) return { selector: '#tab-lime', anchor: '.view-tabs', text: 'Choose LIME to compare the illustrative highlighted regions.' };
    return { selector: '#demo-next', text: 'Continue to try a supported assistant question.' };
  }
  if (state.step === 4) return guide.questionAnswered
    ? { selector: '#demo-next', text: 'After reading the answer and sources, continue to the sample assessment.' }
    : { selector: '[data-question="What does Grad-CAM show?"]', anchor: '.question-examples', text: 'Try this example question to see a fixed answer with its sources.' };
  if (!state.saved) return { selector: '#save-sample', text: 'Save the fictional assessment for this page visit.' };
  if (!state.reopened) return { selector: '#reopen-sample', side: 'right', text: 'Reopen the sample history to see the saved summary.' };
  return { text: 'Guide complete. You have explored the sample workflow. You can revisit any step or end the guide.' };
}
function clearGuideTarget() {
  if (guide.target) {
    guide.target.classList.remove('guide-target');
    const descriptions = (guide.target.getAttribute('aria-describedby') || '').split(/\s+/).filter(id => id && id !== 'guide-instruction');
    if (descriptions.length) guide.target.setAttribute('aria-describedby', descriptions.join(' '));
    else guide.target.removeAttribute('aria-describedby');
  }
  guide.target = null;
  guidePointer.hidden = true;
}
function refreshGuide() {
  clearGuideTarget();
  guideToolbar.hidden = false;
  guideStart.hidden = guide.active;
  document.querySelector('#guide-intro').hidden = guide.active;
  guideSession.hidden = !guide.active;
  guidePositionNote.textContent = '';
  if (!guide.active) { queueGuidePosition(); return; }
  guidePause.textContent = guide.paused ? 'Resume guide' : 'Pause guide';
  if (guide.paused) {
    guideInstruction.textContent = 'Guide paused. Explore freely, then resume whenever you are ready.';
    guidePause.hidden = false;
    return;
  }
  const cue = guideCue();
  guideInstruction.textContent = cue.text;
  guidePause.hidden = !cue.selector;
  if (!cue.selector) return;
  const target = document.querySelector(cue.selector);
  if (!target || target.disabled) return;
  guide.target = target;
  target.classList.add('guide-target');
  const descriptions = (target.getAttribute('aria-describedby') || '').split(/\s+/).filter(Boolean);
  target.setAttribute('aria-describedby', [...new Set([...descriptions, 'guide-instruction'])].join(' '));
  const cueKey = `${state.step}:${cue.selector}`;
  if (guide.cueKey !== cueKey) { guide.cueKey = cueKey; guide.motionKey = null; }
  queueGuidePosition();
}
function queueGuidePosition() {
  if (guide.frame !== null) return;
  guide.frame = requestAnimationFrame(() => { guide.frame = null; positionGuide(); });
}
function positionGuide() {
  guidePointer.hidden = true;
  if (guide.paused || document.querySelector('dialog[open]')) return;
  const target = guide.active ? guide.target : guideStart;
  if (!target?.isConnected) return;
  const rect = target.getBoundingClientRect();
  const width = document.documentElement.clientWidth;
  const height = window.innerHeight;
  if (rect.width === 0 || rect.height === 0) return;
  if (rect.top < 8 || rect.bottom > height - 8 || rect.left < 0 || rect.right > width) {
    if (guide.active) guidePositionNote.textContent = rect.top < 8 ? 'Scroll up to see the highlighted control.' : 'Scroll down to see the highlighted control.';
    return;
  }
  guidePositionNote.textContent = '';
  const cue = guide.active ? guideCue() : {};
  const anchor = cue.anchor ? document.querySelector(cue.anchor).getBoundingClientRect() : rect;
  const useRight = cue.side === 'right' && rect.right + 44 <= width;
  const left = useRight ? rect.right + 6 : Math.max(4, anchor.left - 40);
  guidePointer.dataset.side = useRight ? 'right' : 'left';
  guidePointer.style.left = `${Math.min(width - 40, left)}px`;
  guidePointer.style.top = `${rect.top + rect.height / 2 - 14}px`;
  guidePointer.hidden = false;
  const motionKey = guide.active ? guide.cueKey : 'guide-invitation';
  if (guide.motionKey !== motionKey) {
    guidePointer.classList.remove('is-nudging');
    void guidePointer.offsetWidth;
    guidePointer.classList.add('is-nudging');
    guide.motionKey = motionKey;
  }
}
guideStart.addEventListener('click', () => { guide.active = true; guide.paused = false; guide.motionKey = null; refreshGuide(); });
guidePause.addEventListener('click', () => { guide.paused = !guide.paused; guide.motionKey = null; refreshGuide(); });
document.querySelector('#guide-end').addEventListener('click', () => { guide.active = false; guide.paused = false; refreshGuide(); guideStart.focus(); });
window.addEventListener('scroll', queueGuidePosition, { passive: true });
window.addEventListener('resize', queueGuidePosition, { passive: true });
const guideResizeObserver = new ResizeObserver(queueGuidePosition);
guideResizeObserver.observe(content);
guideResizeObserver.observe(guideToolbar);
document.querySelectorAll('[data-step]').forEach(button => button.addEventListener('click', () => { state.step = Number(button.dataset.step); render(); }));
back.addEventListener('click', () => { if (state.step > 0) { state.step--; render(); } });
next.addEventListener('click', () => {
  if (state.step === 5) {
    Object.assign(state,{step:0,eye:'Right',imageSelected:false,view:'original',saved:null,reopened:false});
    guide.eyeChosen = false; guide.viewed.clear(); guide.questionAnswered = false; guide.cueKey = null;
  }
  else if (state.step !== 2 || state.imageSelected) state.step++;
  render();
});
const dialog = document.querySelector('#figure-dialog');
document.querySelectorAll('[data-figure]').forEach(button => button.addEventListener('click', () => {
  document.querySelector('#figure-title').textContent = button.dataset.title;
  const image = document.querySelector('#dialog-image');image.src = `assets/${button.dataset.figure}`;image.alt = button.dataset.title;
  dialog.showModal();
  queueGuidePosition();
}));
dialog.addEventListener('close', queueGuidePosition);
document.querySelector('#close-figure').addEventListener('click', () => dialog.close());
dialog.addEventListener('click', event => { if (event.target === dialog) { const rect=dialog.getBoundingClientRect();if(event.clientX < rect.left || event.clientX > rect.right || event.clientY < rect.top || event.clientY > rect.bottom) dialog.close(); } });
render();
