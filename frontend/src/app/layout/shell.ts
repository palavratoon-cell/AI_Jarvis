import { Component, computed, inject, signal } from '@angular/core';
import { Router, RouterLink, RouterOutlet } from '@angular/router';
import { AuthService } from '../core/auth.service';
import { NAV_ITEMS, NavItem } from './nav';

@Component({
  selector: 'app-shell',
  imports: [RouterOutlet, RouterLink],
  templateUrl: './shell.html',
  styleUrl: './shell.scss',
})
export class Shell {
  protected readonly auth = inject(AuthService);
  private readonly router = inject(Router);

  protected readonly theme = signal<'dark' | 'light'>(
    (localStorage.getItem('nexus.theme') as 'dark' | 'light') ?? 'dark',
  );
  protected readonly menuOpen = signal(false);

  protected readonly items = computed<NavItem[]>(() =>
    NAV_ITEMS.filter((i) => {
      if (i.requires === 'admin') return this.auth.isAdmin();
      if (i.requires === 'audit') return this.auth.canSeeAudit();
      return true;
    }),
  );

  constructor() {
    this.applyTheme();
  }

  protected toggleTheme(): void {
    this.theme.update((t) => (t === 'dark' ? 'light' : 'dark'));
    localStorage.setItem('nexus.theme', this.theme());
    this.applyTheme();
  }

  protected isActive(item: NavItem): boolean {
    const url = this.router.url;
    if (item.query) {
      return url.startsWith(item.path) && url.includes(`agent=${item.query['agent']}`);
    }
    if (item.path === '/assistant') {
      return url.startsWith('/assistant') && !url.includes('agent=');
    }
    return url.startsWith(item.path);
  }

  protected logout(): void {
    this.auth.logout();
  }

  private applyTheme(): void {
    document.documentElement.setAttribute('data-theme', this.theme());
  }
}
