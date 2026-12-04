/** Body of every failing backend response (docs/architecture.md, "API conventions"). */
export interface ErrorEnvelope {
  error: {
    code: string
    message: string
    request_id: string | null
  }
}
