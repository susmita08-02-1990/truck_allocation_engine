const API_BASE = '' // same origin; use proxy or run frontend from same host

export async function fetchEDA(endpoint) {
  const res = await fetch(`${API_BASE}/api/eda/${endpoint}`)
  if (!res.ok) throw new Error(await res.text())
  return res.json()
}

export async function fetchTrucks() {
  const res = await fetch(`${API_BASE}/api/trucks`)
  if (!res.ok) throw new Error(await res.text())
  return res.json()
}

export async function fetchOrders() {
  const res = await fetch(`${API_BASE}/api/orders`)
  if (!res.ok) throw new Error(await res.text())
  return res.json()
}
