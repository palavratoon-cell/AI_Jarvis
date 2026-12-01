import { Component, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { ApiService } from '../../core/api.service';
import { Role, User } from '../../core/models';
import { errorMessage } from '../../core/errors';

@Component({
  selector: 'app-users',
  imports: [FormsModule],
  template: `
    <h1>Administração de usuários</h1>
    <p class="subtitle">Criação, perfis (RBAC) e ativação de contas. Toda alteração é auditada.</p>
    @if (error()) {
      <div class="alert error" role="alert">{{ error() }}</div>
    }

    <form class="card" (ngSubmit)="create()" #f="ngForm" style="margin-bottom:20px">
      <h2>Novo usuário</h2>
      <div class="grid cols">
        <div class="field"><label for="u-name">Nome</label><input id="u-name" name="name" required [(ngModel)]="displayName" /></div>
        <div class="field"><label for="u-email">E-mail</label><input id="u-email" name="email" type="email" required [(ngModel)]="email" /></div>
        <div class="field"><label for="u-pass">Senha (mín. 12 caracteres)</label><input id="u-pass" name="password" type="password" minlength="12" required autocomplete="new-password" [(ngModel)]="password" /></div>
        <div class="field">
          <label for="u-role">Perfil</label>
          <select id="u-role" name="role" [(ngModel)]="role">
            @for (r of roles; track r) { <option [value]="r">{{ r }}</option> }
          </select>
        </div>
      </div>
      <button class="btn" type="submit" [disabled]="f.invalid || saving()">Criar usuário</button>
    </form>

    <div class="card table-wrap">
      <table>
        <thead><tr><th>Nome</th><th>E-mail</th><th>Perfil</th><th>Status</th><th></th></tr></thead>
        <tbody>
          @for (u of users(); track u.id) {
            <tr>
              <td>{{ u.displayName }}</td><td>{{ u.email }}</td>
              <td>
                <select [attr.aria-label]="'Perfil de ' + u.email" [ngModel]="u.role" (ngModelChange)="changeRole(u, $event)">
                  @for (r of roles; track r) { <option [value]="r">{{ r }}</option> }
                </select>
              </td>
              <td><span class="badge" [class.ok]="u.enabled" [class.danger]="!u.enabled">{{ u.enabled ? 'Ativo' : 'Desativado' }}</span></td>
              <td><button class="btn secondary" (click)="toggle(u)">{{ u.enabled ? 'Desativar' : 'Ativar' }}</button></td>
            </tr>
          }
        </tbody>
      </table>
    </div>
  `,
})
export class UsersPage {
  private readonly api = inject(ApiService);

  protected readonly roles: Role[] = ['USER', 'RESEARCHER', 'ENGINEER', 'AUDITOR', 'ADMIN'];
  protected readonly users = signal<User[]>([]);
  protected readonly error = signal<string | null>(null);
  protected readonly saving = signal(false);

  protected displayName = '';
  protected email = '';
  protected password = '';
  protected role: Role = 'USER';

  constructor() {
    this.load();
  }

  protected create(): void {
    this.saving.set(true);
    this.error.set(null);
    this.api.createUser({ email: this.email, displayName: this.displayName, password: this.password, role: this.role }).subscribe({
      next: () => {
        this.saving.set(false);
        this.displayName = this.email = this.password = '';
        this.role = 'USER';
        this.load();
      },
      error: (e) => { this.saving.set(false); this.error.set(errorMessage(e)); },
    });
  }

  protected changeRole(u: User, role: Role): void {
    this.update(u, { role });
  }

  protected toggle(u: User): void {
    this.update(u, { enabled: !u.enabled });
  }

  private update(u: User, body: { role?: Role; enabled?: boolean }): void {
    this.error.set(null);
    this.api.updateUser(u.id, body).subscribe({
      next: () => this.load(),
      error: (e) => { this.error.set(errorMessage(e)); this.load(); },
    });
  }

  private load(): void {
    this.api.users().subscribe({
      next: (u) => this.users.set(u),
      error: (e) => this.error.set(errorMessage(e)),
    });
  }
}
