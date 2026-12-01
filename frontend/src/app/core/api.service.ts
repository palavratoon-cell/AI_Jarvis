import { Injectable, inject } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import {
  Agent, AuditEntry, ChatReply, ConversationDetail, ConversationSummary, Dashboard, Mode, ProviderInfo, Role, User,
} from './models';

export interface ChatPayload {
  conversationId?: string;
  mode: string;
  agentId?: string;
  message: string;
  requireLocal?: boolean;
}

@Injectable({ providedIn: 'root' })
export class ApiService {
  private readonly http = inject(HttpClient);

  dashboard() { return this.http.get<Dashboard>('/api/dashboard'); }
  agents() { return this.http.get<Agent[]>('/api/agents'); }
  modes() { return this.http.get<Mode[]>('/api/modes'); }
  models() { return this.http.get<ProviderInfo[]>('/api/models'); }
  chat(payload: ChatPayload) { return this.http.post<ChatReply>('/api/chat', payload); }
  conversations() { return this.http.get<ConversationSummary[]>('/api/conversations'); }
  conversation(id: string) { return this.http.get<ConversationDetail>(`/api/conversations/${id}`); }
  users() { return this.http.get<User[]>('/api/users'); }
  createUser(body: { email: string; displayName: string; password: string; role: Role }) {
    return this.http.post<User>('/api/users', body);
  }
  updateUser(id: string, body: { role?: Role; enabled?: boolean }) {
    return this.http.patch<User>(`/api/users/${id}`, body);
  }
  audit() { return this.http.get<AuditEntry[]>('/api/audit'); }
}
