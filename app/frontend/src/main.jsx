import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'
import App from './App.jsx'
import ScreeningAssistant from './components/ScreeningAssistant.jsx'

createRoot(document.getElementById('root')).render(
  <StrictMode>
    {new URLSearchParams(window.location.search).get('demo') === 'assistant'
      ? <ScreeningAssistant standalone /> : <App />}
  </StrictMode>,
)
