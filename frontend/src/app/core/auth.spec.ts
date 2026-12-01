import { TestBed } from '@angular/core/testing';
import { provideHttpClient, withInterceptors, HttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { provideRouter, Router } from '@angular/router';
import { AuthService } from './auth.service';
import { authInterceptor } from './auth.http';

const user = { id: '1', email: 'a@b.co', displayName: 'A', role: 'ADMIN', enabled: true, createdAt: '' } as const;

describe('Auth', () => {
  let http: HttpTestingController;
  let client: HttpClient;
  let auth: AuthService;
  let router: Router;

  beforeEach(() => {
    sessionStorage.clear();
    TestBed.configureTestingModule({
      providers: [
        provideRouter([]),
        provideHttpClient(withInterceptors([authInterceptor])),
        provideHttpClientTesting(),
      ],
    });
    http = TestBed.inject(HttpTestingController);
    client = TestBed.inject(HttpClient);
    auth = TestBed.inject(AuthService);
    router = TestBed.inject(Router);
  });

  afterEach(() => http.verify());

  it('stores token and user on login and exposes role flags', () => {
    auth.login('a@b.co', 'x').subscribe();
    const req = http.expectOne('/api/auth/login');
    expect(req.request.headers.has('Authorization')).toBe(false);
    req.flush({ accessToken: 'tok', tokenType: 'Bearer', expiresIn: 3600, user });

    expect(auth.isAuthenticated()).toBe(true);
    expect(auth.isAdmin()).toBe(true);
    expect(auth.canSeeAudit()).toBe(true);
    expect(sessionStorage.getItem('nexus.token')).toBe('tok');
  });

  it('adds the bearer token to API calls only', () => {
    auth.login('a@b.co', 'x').subscribe();
    http.expectOne('/api/auth/login').flush({ accessToken: 'tok', tokenType: 'Bearer', expiresIn: 1, user });

    client.get('/api/agents').subscribe();
    expect(http.expectOne('/api/agents').request.headers.get('Authorization')).toBe('Bearer tok');

    client.get('/outro/recurso').subscribe();
    expect(http.expectOne('/outro/recurso').request.headers.has('Authorization')).toBe(false);
  });

  it('logs out and redirects on 401 from the API', () => {
    const nav = vi.spyOn(router, 'navigate').mockResolvedValue(true);
    auth.login('a@b.co', 'x').subscribe();
    http.expectOne('/api/auth/login').flush({ accessToken: 'tok', tokenType: 'Bearer', expiresIn: 1, user });

    client.get('/api/dashboard').subscribe({ error: () => undefined });
    http.expectOne('/api/dashboard').flush({}, { status: 401, statusText: 'Unauthorized' });

    expect(auth.isAuthenticated()).toBe(false);
    expect(sessionStorage.getItem('nexus.token')).toBeNull();
    expect(nav).toHaveBeenCalledWith(['/login']);
  });

  it('does not log out when login itself fails with 401', () => {
    auth.login('a@b.co', 'bad').subscribe({ error: () => undefined });
    http.expectOne('/api/auth/login').flush({ detail: 'Credenciais inválidas.' }, { status: 401, statusText: 'Unauthorized' });
    expect(auth.isAuthenticated()).toBe(false);
  });

  it('non-admin roles do not get admin or audit flags', () => {
    auth.login('a@b.co', 'x').subscribe();
    http.expectOne('/api/auth/login').flush({
      accessToken: 't', tokenType: 'Bearer', expiresIn: 1, user: { ...user, role: 'USER' },
    });
    expect(auth.isAdmin()).toBe(false);
    expect(auth.canSeeAudit()).toBe(false);
  });
});
