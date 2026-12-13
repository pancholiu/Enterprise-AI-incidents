function readBaseUrl(): string {
  const value = import.meta.env.VITE_API_BASE_URL?.trim()
  if (!value) {
    throw new Error(
      'VITE_API_BASE_URL is not set. Copy frontend/.env.example to frontend/.env and restart the dev server.',
    )
  }
  return value.replace(/\/+$/, '')
}

// Read at import time, so a misconfigured app fails at startup rather than looking "offline".
export const API_BASE_URL = readBaseUrl()
