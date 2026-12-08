import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'
import App from './App.jsx'
import ScreeningAssistant from './components/ScreeningAssistant.jsx'
import HostedWorkspace from './components/HostedWorkspace.jsx'

createRoot(document.getElementById('root')).render(
  <StrictMode>
    {import.meta.env.VITE_HOSTED_APP === 'true' ? <HostedWorkspace><App /></HostedWorkspace> : new URLSearchParams(window.location.search).get('demo') === 'assistant'
      ? <ScreeningAssistant standalone /> : <App />}
  </StrictMode>,
)
