import { Routes } from '@angular/router';
import { adminGuard, auditGuard, authGuard } from './core/auth.http';

export const routes: Routes = [
  { path: 'login', title: 'Entrar — NEXUS AI', loadComponent: () => import('./pages/login/login').then((m) => m.Login) },
  {
    path: '',
    canActivate: [authGuard],
    loadComponent: () => import('./layout/shell').then((m) => m.Shell),
    children: [
      { path: '', pathMatch: 'full', redirectTo: 'dashboard' },
      { path: 'dashboard', title: 'Dashboard — NEXUS AI', loadComponent: () => import('./pages/dashboard/dashboard').then((m) => m.DashboardPage) },
      { path: 'assistant', title: 'Assistente — NEXUS AI', loadComponent: () => import('./pages/assistant/assistant').then((m) => m.AssistantPage) },
      { path: 'agents', title: 'Agentes — NEXUS AI', loadComponent: () => import('./pages/agents/agents').then((m) => m.AgentsPage) },
      { path: 'settings', title: 'Configurações — NEXUS AI', loadComponent: () => import('./pages/settings/settings').then((m) => m.SettingsPage) },
      { path: 'admin/users', canActivate: [adminGuard], title: 'Administração — NEXUS AI', loadComponent: () => import('./pages/users/users').then((m) => m.UsersPage) },
      { path: 'security', canActivate: [auditGuard], title: 'Segurança — NEXUS AI', loadComponent: () => import('./pages/security/security').then((m) => m.SecurityPage) },
      { path: 'p/:feature', title: 'Indisponível — NEXUS AI', loadComponent: () => import('./pages/phase/phase').then((m) => m.PhasePage) },
    ],
  },
  { path: '**', redirectTo: '' },
];
