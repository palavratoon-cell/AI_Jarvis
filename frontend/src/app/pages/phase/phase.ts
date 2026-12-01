import { Component, computed, inject } from '@angular/core';
import { ActivatedRoute } from '@angular/router';
import { toSignal } from '@angular/core/rxjs-interop';
import { map } from 'rxjs';
import { NAV_ITEMS } from '../../layout/nav';

@Component({
  selector: 'app-phase',
  template: `
    @if (item(); as i) {
      <h1>{{ i.label }}</h1>
      <div class="card" style="max-width:640px">
        <p><span class="badge warn">Não disponível nesta fase</span></p>
        <p>{{ i.description }}</p>
        <p class="muted">Prevista para a Fase {{ i.phase }} do roadmap. Nenhum dado é simulado nesta tela.</p>
      </div>
    } @else {
      <h1>Página não encontrada</h1>
    }
  `,
})
export class PhasePage {
  private readonly feature = toSignal(inject(ActivatedRoute).paramMap.pipe(map((p) => p.get('feature'))));
  protected readonly item = computed(() =>
    NAV_ITEMS.find((n) => n.path === `/p/${this.feature()}`),
  );
}
