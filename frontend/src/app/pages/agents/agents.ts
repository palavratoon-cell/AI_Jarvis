import { Component, inject, signal } from '@angular/core';
import { ApiService } from '../../core/api.service';
import { Agent } from '../../core/models';
import { errorMessage } from '../../core/errors';

@Component({
  selector: 'app-agents',
  template: `
    <h1>Central de agentes</h1>
    <p class="subtitle">
      Catálogo de agentes. Nesta fase todos operam apenas como assistentes de conversa: nenhuma ferramenta
      está habilitada e todas as permissões (rede, arquivos, execução de código) são negadas.
    </p>
    @if (error()) {
      <div class="alert error" role="alert">{{ error() }}</div>
    }
    <div class="grid cols-wide">
      @for (a of agents(); track a.id) {
        <div class="card agent" [attr.data-id]="a.id">
          <div style="display:flex;justify-content:space-between;gap:8px">
            <strong>{{ a.name }}</strong>
            <span class="badge" [class.ok]="a.status === 'active'" [class.warn]="a.status === 'planned'">
              {{ a.status === 'active' ? 'Ativo' : 'Planejado (Fase ' + a.phase_available + ')' }}
            </span>
          </div>
          <p class="muted">{{ a.specialty }}</p>
          <p>{{ a.description }}</p>
          @if (a.critical_domain) {
            <p class="badge warn">Domínio crítico — exige revisão profissional</p>
          }
          <p class="muted" style="font-size:12px">
            Ferramentas habilitadas: {{ a.tools_enabled.length || 'nenhuma' }} ·
            planejadas: {{ a.tools_planned.length }}
          </p>
        </div>
      }
    </div>
  `,
})
export class AgentsPage {
  protected readonly agents = signal<Agent[]>([]);
  protected readonly error = signal<string | null>(null);

  constructor() {
    inject(ApiService).agents().subscribe({
      next: (a) => this.agents.set(a),
      error: (e) => this.error.set(errorMessage(e)),
    });
  }
}
