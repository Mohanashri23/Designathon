// Shared TypeScript types for PersonaX frontend

export interface Persona {
  id: string;
  name: string;
  emoji: string;
  age_range: string;
  tech_literacy: string;
  goals: string[];
  frustrations: string[];
  accessibility_needs: string[];
  tone: string;
  system_prompt_hint: string;
}

export type RunStatus = 'queued' | 'running' | 'done' | 'error';

export type FindingSeverity = 'critical' | 'high' | 'medium' | 'low';

export interface Finding {
  id: string;
  persona_id: string;
  persona_name: string;
  step: string;
  observation: string;
  why: string;
  severity: FindingSeverity;
  suggestion: string;
  screenshot_url?: string;
  wcag_criteria?: string;
  review_status?: 'pending' | 'accepted' | 'rejected' | 'deferred';
}

export interface RunRecord {
  id: string;
  url: string;
  persona_ids: string[];
  status: RunStatus;
  created_at: string;
  results: Finding[];
  error?: string | null;
}
