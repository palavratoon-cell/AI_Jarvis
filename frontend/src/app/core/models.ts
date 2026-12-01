export type Role = 'USER' | 'RESEARCHER' | 'ENGINEER' | 'AUDITOR' | 'ADMIN';

export interface User {
  id: string;
  email: string;
  displayName: string;
  role: Role;
  enabled: boolean;
  createdAt: string;
}

export interface LoginResponse {
  accessToken: string;
  tokenType: string;
  expiresIn: number;
  user: User;
}

export interface Agent {
  id: string;
  name: string;
  specialty: string;
  description: string;
  domains: string[];
  critical_domain: boolean;
  tools_enabled: string[];
  tools_planned: string[];
  permissions: Record<string, boolean>;
  limits: Record<string, number>;
  phase_available: number;
  status: 'active' | 'planned';
}

export interface Mode {
  id: string;
  label: string;
  default_agent: string;
  available: boolean;
  phase: number;
}

export interface ModelSpec {
  id: string;
  specialties: string[];
  cost_per_1k_input: number;
  cost_per_1k_output: number;
  daily_token_budget: number | null;
}

export interface ProviderInfo {
  provider: string;
  kind: string;
  privacy: 'local' | 'external';
  priority: number;
  enabled: boolean;
  disabled_reason: string | null;
  circuit_open: boolean;
  models: ModelSpec[];
}

export interface Usage {
  promptTokens: number;
  completionTokens: number;
  costUsd: number;
  estimated: boolean;
}

export interface ChatMessage {
  id?: string;
  role: 'user' | 'assistant';
  content: string;
  evidenceStatus?: string | null;
  agentId?: string | null;
  createdAt?: string;
}

export interface ChatReply {
  conversationId: string;
  message: ChatMessage;
  agentId: string;
  mode: string;
  provider: string;
  model: string;
  usage: Usage;
  latencyMs: number;
  cached: boolean;
  redactions: string[];
  evidenceStatus: string;
  notice: string;
}

export interface ConversationSummary {
  id: string;
  title: string;
  mode: string;
  agentId: string | null;
  updatedAt: string;
}

export interface ConversationDetail {
  conversation: ConversationSummary;
  messages: ChatMessage[];
}

export interface Indicator {
  key: string;
  label: string;
  value?: number;
  unit?: string;
  available: boolean;
  note?: string;
}

export interface ModelUsageRow {
  provider: string;
  model: string;
  requests: number;
  promptTokens: number;
  completionTokens: number;
  costUsd: number;
  avgLatencyMs: number;
  cachedRequests: number;
}

export interface Dashboard {
  scope: 'user' | 'global';
  indicators: Indicator[];
  modelUsage: ModelUsageRow[];
}

export interface AuditEntry {
  id: string;
  userId: string | null;
  action: string;
  target: string | null;
  outcome: string;
  ip: string | null;
  createdAt: string;
}

export interface Problem {
  status?: number;
  code?: string;
  detail?: string;
  fields?: Record<string, string>;
}
