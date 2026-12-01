import { Component, inject, signal } from '@angular/core';
import { DatePipe } from '@angular/common';
import { ApiService } from '../../core/api.service';
import { AuditEntry } from '../../core/models';
import { errorMessage } from '../../core/errors';

@Component({
  selector: 'app-security',
  imports: [DatePipe],
  template: `
    <h1>Segurança e auditoria</h1>
    <p class="subtitle">Registro de eventos de autenticação e administração (somente leitura).</p>
    @if (error()) {
      <div class="alert error" role="alert">{{ error() }}</div>
    }
    <div class="card table-wrap">
      <table>
        <thead><tr><th>Data</th><th>Ação</th><th>Alvo</th><th>Resultado</th><th>IP</th></tr></thead>
        <tbody>
          @for (e of entries(); track e.id) {
            <tr>
              <td>{{ e.createdAt | date: 'dd/MM/yyyy HH:mm:ss' }}</td>
              <td>{{ e.action }}</td><td>{{ e.target }}</td><td>{{ e.outcome }}</td><td>{{ e.ip }}</td>
            </tr>
          } @empty {
            <tr><td colspan="5" class="muted">Nenhum evento registrado.</td></tr>
          }
        </tbody>
      </table>
    </div>
  `,
})
export class SecurityPage {
  protected readonly entries = signal<AuditEntry[]>([]);
  protected readonly error = signal<string | null>(null);

  constructor() {
    inject(ApiService).audit().subscribe({
      next: (e) => this.entries.set(e),
      error: (e) => this.error.set(errorMessage(e)),
    });
  }
}
