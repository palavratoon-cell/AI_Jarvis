import { Component, inject, signal } from '@angular/core';
import { DecimalPipe } from '@angular/common';
import { ApiService } from '../../core/api.service';
import { Dashboard } from '../../core/models';
import { errorMessage } from '../../core/errors';

@Component({
  selector: 'app-dashboard',
  imports: [DecimalPipe],
  template: `
    <h1>Dashboard</h1>
    <p class="subtitle">
      Indicadores reais calculados a partir do uso registrado. Métricas de funcionalidades de fases futuras
      aparecem como indisponíveis — nenhum valor é simulado.
    </p>
    @if (error()) {
      <div class="alert error" role="alert">{{ error() }}</div>
    }
    @if (data(); as d) {
      <p class="muted">Escopo: {{ d.scope === 'global' ? 'plataforma inteira' : 'somente seus dados' }}</p>
      <div class="grid cols">
        @for (i of d.indicators; track i.key) {
          <div class="card indicator" [attr.data-key]="i.key">
            <div class="muted">{{ i.label }}</div>
            @if (i.available) {
              <div class="value">{{ i.value | number: '1.0-4' }} <small>{{ i.unit }}</small></div>
            } @else {
              <div class="value na">Indisponível</div>
            }
            @if (i.note) {
              <div class="muted note">{{ i.note }}</div>
            }
          </div>
        }
      </div>

      <h2 style="margin-top:24px">Uso por modelo</h2>
      <div class="card table-wrap">
        @if (d.modelUsage.length === 0) {
          <p class="muted">Nenhuma requisição registrada ainda.</p>
        } @else {
          <table>
            <thead>
              <tr><th>Provedor</th><th>Modelo</th><th>Requisições</th><th>Tokens (entrada/saída)</th><th>Custo (US$)</th><th>Latência média</th><th>Cache</th></tr>
            </thead>
            <tbody>
              @for (r of d.modelUsage; track r.provider + r.model) {
                <tr>
                  <td>{{ r.provider }}</td><td>{{ r.model }}</td><td>{{ r.requests }}</td>
                  <td>{{ r.promptTokens }} / {{ r.completionTokens }}</td>
                  <td>{{ r.costUsd | number: '1.0-6' }}</td>
                  <td>{{ r.avgLatencyMs | number: '1.0-0' }} ms</td><td>{{ r.cachedRequests }}</td>
                </tr>
              }
            </tbody>
          </table>
        }
      </div>
    } @else if (!error()) {
      <p class="muted">Carregando...</p>
    }
  `,
  styles: `
    .indicator .value { font-size: 26px; font-weight: 700; margin: 6px 0; }
    .indicator .value small { font-size: 12px; color: var(--muted); font-weight: 400; }
    .indicator .value.na { font-size: 16px; color: var(--muted); }
    .note { font-size: 12px; }
  `,
})
export class DashboardPage {
  protected readonly data = signal<Dashboard | null>(null);
  protected readonly error = signal<string | null>(null);

  constructor() {
    inject(ApiService).dashboard().subscribe({
      next: (d) => this.data.set(d),
      error: (e) => this.error.set(errorMessage(e)),
    });
  }
}
