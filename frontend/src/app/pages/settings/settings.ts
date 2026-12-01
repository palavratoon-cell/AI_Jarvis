import { Component, inject, signal } from '@angular/core';
import { ApiService } from '../../core/api.service';
import { ProviderInfo } from '../../core/models';
import { errorMessage } from '../../core/errors';

@Component({
  selector: 'app-settings',
  template: `
    <h1>Configurações</h1>
    <p class="subtitle">
      Provedores de modelos configurados no Model Gateway. Chaves nunca são exibidas; os modelos são definidos
      no arquivo de configuração do serviço de IA.
    </p>
    @if (error()) {
      <div class="alert error" role="alert">{{ error() }}</div>
    }
    @if (loaded() && providers().length === 0) {
      <div class="alert warn">
        Nenhum provedor configurado. O chat ficará indisponível até que modelos reais sejam definidos
        (veja <code>ai-core/config/models.example.json</code>).
      </div>
    }
    <div class="grid cols-wide">
      @for (p of providers(); track p.provider) {
        <div class="card provider" [attr.data-provider]="p.provider">
          <div style="display:flex;justify-content:space-between">
            <strong>{{ p.provider }}</strong>
            <span class="badge" [class.ok]="p.enabled" [class.danger]="!p.enabled">{{ p.enabled ? 'Habilitado' : 'Desabilitado' }}</span>
          </div>
          <p class="muted">tipo: {{ p.kind }} · {{ p.privacy === 'local' ? 'local' : 'externo' }} · prioridade {{ p.priority }}</p>
          @if (p.disabled_reason) {
            <p class="alert warn">{{ p.disabled_reason }}</p>
          }
          @if (p.circuit_open) {
            <p class="alert error">Circuit breaker aberto (falhas consecutivas).</p>
          }
          <ul>
            @for (m of p.models; track m.id) {
              <li>{{ m.id }} <span class="muted">({{ m.specialties.join(', ') }})</span></li>
            }
          </ul>
        </div>
      }
    </div>
  `,
})
export class SettingsPage {
  protected readonly providers = signal<ProviderInfo[]>([]);
  protected readonly loaded = signal(false);
  protected readonly error = signal<string | null>(null);

  constructor() {
    inject(ApiService).models().subscribe({
      next: (p) => { this.providers.set(p); this.loaded.set(true); },
      error: (e) => this.error.set(errorMessage(e)),
    });
  }
}
