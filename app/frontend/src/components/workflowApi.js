export const API_URL = import.meta.env.DEV ? "http://localhost:8000" : window.location.origin

export async function workflowApi(path, options = {}) {
  const response = await fetch(`${API_URL}/api${path}`, { cache: "no-store", ...options, credentials: "include" })
  if (!response.ok) {
    const body = await response.json().catch(() => ({}))
    const detail = typeof body.detail === "string" ? body.detail : "Check the form and try again."
    throw new Error(response.status === 401 ? "Your session ended. Sign in again." : detail)
  }
  return response.json()
}

export const jsonRequest = body => ({ method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) })
export const eyeName = eye => eye === "OS" ? "Left eye" : eye === "OD" ? "Right eye" : "Eye not selected"
export const dateLabel = date => date ? new Date(date.includes("T") ? date : `${date.replace(" ", "T")}Z`).toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric" }) : "—"
