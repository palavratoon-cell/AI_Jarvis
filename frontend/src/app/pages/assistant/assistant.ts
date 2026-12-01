import { Component, effect, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute } from '@angular/router';
import { toSignal } from '@angular/core/rxjs-interop';
import { ApiService } from '../../core/api.service';
import { Agent, ChatMessage, ChatReply, ConversationSummary, Mode } from '../../core/models';
import { errorMessage } from '../../core/errors';

@Component({
  selector: 'app-assistant',
  imports: [FormsModule],
  templateUrl: './assistant.html',
  styleUrl: './assistant.scss',
})
export class AssistantPage {
  private readonly api = inject(ApiService);
  private readonly route = inject(ActivatedRoute);
  private readonly query = toSignal(this.route.queryParamMap);

  protected readonly modes = signal<Mode[]>([]);
  protected readonly agents = signal<Agent[]>([]);
  protected readonly conversations = signal<ConversationSummary[]>([]);
  protected readonly messages = signal<ChatMessage[]>([]);
  protected readonly lastReply = signal<ChatReply | null>(null);
  protected readonly error = signal<string | null>(null);
  protected readonly sending = signal(false);

  protected conversationId: string | undefined;
  protected mode = 'assistant';
  protected agentId = '';
  protected requireLocal = false;
  protected draft = '';

  constructor() {
    this.api.modes().subscribe({ next: (m) => this.modes.set(m), error: (e) => this.error.set(errorMessage(e)) });
    this.api.agents().subscribe({ next: (a) => this.agents.set(a), error: (e) => this.error.set(errorMessage(e)) });
    this.refreshConversations();

    // Itens do menu por especialidade abrem o assistente no modo "specialist" com o agente indicado.
    effect(() => {
      const agent = this.query()?.get('agent');
      if (agent) {
        this.mode = 'specialist';
        this.agentId = agent;
      } else {
        this.mode = 'assistant';
        this.agentId = '';
      }
      this.newConversation();
    });
  }

  protected get needsAgent(): boolean {
    return this.mode === 'specialist';
  }

  protected get usableAgents(): Agent[] {
    return this.agents().filter((a) => a.status === 'active');
  }

  protected newConversation(): void {
    this.conversationId = undefined;
    this.messages.set([]);
    this.lastReply.set(null);
    this.error.set(null);
  }

  protected open(c: ConversationSummary): void {
    this.error.set(null);
    this.api.conversation(c.id).subscribe({
      next: (d) => {
        this.conversationId = d.conversation.id;
        this.mode = d.conversation.mode;
        this.agentId = d.conversation.agentId ?? '';
        this.messages.set(d.messages);
        this.lastReply.set(null);
      },
      error: (e) => this.error.set(errorMessage(e)),
    });
  }

  protected send(): void {
    const text = this.draft.trim();
    if (!text || this.sending()) return;
    if (this.needsAgent && !this.agentId) {
      this.error.set('Selecione um agente especialista.');
      return;
    }
    this.error.set(null);
    this.sending.set(true);
    this.messages.update((m) => [...m, { role: 'user', content: text }]);
    this.draft = '';

    this.api
      .chat({
        conversationId: this.conversationId,
        mode: this.mode,
        agentId: this.agentId || undefined,
        message: text,
        requireLocal: this.requireLocal,
      })
      .subscribe({
        next: (r) => {
          this.conversationId = r.conversationId;
          this.messages.update((m) => [...m, r.message]);
          this.lastReply.set(r);
          this.sending.set(false);
          this.refreshConversations();
        },
        error: (e) => {
          this.sending.set(false);
          this.error.set(errorMessage(e));
        },
      });
  }

  private refreshConversations(): void {
    this.api.conversations().subscribe({ next: (c) => this.conversations.set(c), error: () => undefined });
  }
}
