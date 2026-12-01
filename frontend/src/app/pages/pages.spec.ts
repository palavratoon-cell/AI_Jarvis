import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { provideRouter } from '@angular/router';
import { DashboardPage } from './dashboard/dashboard';
import { AssistantPage } from './assistant/assistant';
import { PhasePage } from './phase/phase';
import { ActivatedRoute, convertToParamMap } from '@angular/router';
import { BehaviorSubject } from 'rxjs';

function setup() {
  TestBed.configureTestingModule({
    providers: [provideRouter([]), provideHttpClient(), provideHttpClientTesting()],
  });
  return TestBed.inject(HttpTestingController);
}

describe('DashboardPage', () => {
  it('renders unavailable indicators honestly and real ones with values', async () => {
    const http = setup();
    const fixture = TestBed.createComponent(DashboardPage);
    http.expectOne('/api/dashboard').flush({
      scope: 'user',
      indicators: [
        { key: 'requests', label: 'Requisições', value: 7, unit: 'req', available: true },
        { key: 'docs', label: 'Documentos', available: false, note: 'Disponível na Fase 2' },
      ],
      modelUsage: [],
    });
    await fixture.whenStable();
    const el = fixture.nativeElement as HTMLElement;
    expect(el.querySelector('[data-key="requests"]')?.textContent).toContain('7');
    const docs = el.querySelector('[data-key="docs"]')?.textContent ?? '';
    expect(docs).toContain('Indisponível');
    expect(docs).toContain('Fase 2');
    expect(el.textContent).toContain('Nenhuma requisição registrada');
    http.verify();
  });

  it('shows an error message when the API fails', async () => {
    const http = setup();
    const fixture = TestBed.createComponent(DashboardPage);
    http.expectOne('/api/dashboard').flush({ detail: 'falhou' }, { status: 500, statusText: 'err' });
    await fixture.whenStable();
    expect((fixture.nativeElement as HTMLElement).querySelector('[role="alert"]')?.textContent).toContain('falhou');
  });
});

describe('AssistantPage', () => {
  function create(query: Record<string, string> = {}) {
    const params = new BehaviorSubject(convertToParamMap(query));
    TestBed.configureTestingModule({
      providers: [
        provideRouter([]), provideHttpClient(), provideHttpClientTesting(),
        { provide: ActivatedRoute, useValue: { queryParamMap: params.asObservable(), snapshot: {} } },
      ],
    });
    const http = TestBed.inject(HttpTestingController);
    const fixture = TestBed.createComponent(AssistantPage);
    fixture.detectChanges();
    http.expectOne('/api/modes').flush([
      { id: 'assistant', label: 'Assistente', default_agent: 'nexus-core', available: true, phase: 1 },
      { id: 'council', label: 'Conselho', default_agent: 'nexus-core', available: false, phase: 3 },
    ]);
    http.expectOne('/api/agents').flush([]);
    http.expectOne('/api/conversations').flush([]);
    return { http, fixture };
  }

  it('disables modes that are not available yet', async () => {
    const { fixture } = create();
    await fixture.whenStable();
    fixture.detectChanges();
    const options = Array.from((fixture.nativeElement as HTMLElement).querySelectorAll('#mode option')) as HTMLOptionElement[];
    expect(options.find((o) => o.textContent?.includes('Conselho'))?.disabled).toBe(true);
    expect(options.find((o) => o.textContent?.includes('Assistente'))?.disabled).toBe(false);
  });

  it('sends the message, renders plain-text reply and shows the evidence notice', async () => {
    const { http, fixture } = create();
    await fixture.whenStable();
    const cmp = fixture.componentInstance as unknown as { draft: string; send(): void };
    cmp.draft = 'Olá';
    cmp.send();
    const req = http.expectOne('/api/chat');
    expect(req.request.body).toMatchObject({ mode: 'assistant', message: 'Olá', requireLocal: false });
    req.flush({
      conversationId: 'c1',
      message: { role: 'assistant', content: '<img src=x onerror=alert(1)> resposta' },
      agentId: 'nexus-core', mode: 'assistant', provider: 'p', model: 'm',
      usage: { promptTokens: 3, completionTokens: 4, costUsd: 0, estimated: true }, latencyMs: 12,
      cached: false, redactions: ['email'], evidenceStatus: 'unverified_parametric', notice: 'Sem fonte verificada.',
    });
    http.expectOne('/api/conversations').flush([]);
    await fixture.whenStable();
    fixture.detectChanges();
    const el = fixture.nativeElement as HTMLElement;
    expect(el.querySelector('img')).toBeNull();
    expect(el.textContent).toContain('<img src=x onerror=alert(1)> resposta');
    expect(el.textContent).toContain('unverified_parametric');
    expect(el.textContent).toContain('email');
    http.verify();
  });

  it('uses specialist mode when opened with an agent query param', async () => {
    const { http, fixture } = create({ agent: 'nexus-aero' });
    await fixture.whenStable();
    const cmp = fixture.componentInstance as unknown as { draft: string; send(): void };
    cmp.draft = 'Pergunta';
    cmp.send();
    expect(http.expectOne('/api/chat').request.body).toMatchObject({ mode: 'specialist', agentId: 'nexus-aero' });
  });
});

describe('PhasePage', () => {
  it('states clearly that the feature is unavailable', async () => {
    TestBed.configureTestingModule({
      providers: [
        provideRouter([]),
        { provide: ActivatedRoute, useValue: { paramMap: new BehaviorSubject(convertToParamMap({ feature: 'library' })) } },
      ],
    });
    const fixture = TestBed.createComponent(PhasePage);
    await fixture.whenStable();
    const text = (fixture.nativeElement as HTMLElement).textContent ?? '';
    expect(text).toContain('Não disponível nesta fase');
    expect(text).toContain('Fase 2');
  });
});
