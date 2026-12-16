import { TestBed } from '@angular/core/testing';
import {
  HttpClient,
  provideHttpClient,
  withInterceptors
} from '@angular/common/http';
import {
  HttpTestingController,
  provideHttpClientTesting
} from '@angular/common/http/testing';
import { Router, provideRouter } from '@angular/router';

import { authInterceptor } from './auth-interceptor';
import { Auth } from '../services/auth';
import { environment } from '../../environments/environment';

describe('authInterceptor', () => {
  let http: HttpClient;
  let httpMock: HttpTestingController;
  let token: string | null;
  let loggedOut: boolean;
  let redirectedTo: string[];

  beforeEach(() => {
    token = 'test-token';
    loggedOut = false;
    redirectedTo = [];

    TestBed.configureTestingModule({
      providers: [
        provideRouter([]),
        provideHttpClient(
          withInterceptors([authInterceptor])
        ),
        provideHttpClientTesting(),
        {
          provide: Auth,
          useValue: {
            getToken: () => token,
            logout: () => {
              loggedOut = true;
              token = null;
            }
          }
        }
      ]
    });

    http = TestBed.inject(HttpClient);
    httpMock = TestBed.inject(HttpTestingController);

    const router = TestBed.inject(Router);

    router.navigate = (commands: string[]) => {
      redirectedTo = commands;
      return Promise.resolve(true);
    };
  });

  afterEach(() => {
    httpMock.verify();
  });

  it('should add JWT token to backend requests', () => {
    const url = `${environment.apiUrl}/outages`;

    http.get(url).subscribe();

    const req = httpMock.expectOne(url);

    expect(req.request.headers.get('Authorization'))
      .toBe('Bearer test-token');

    req.flush([]);
  });

  it('should not add JWT token to external requests', () => {
    const url = 'https://www.arcgis.com/test';

    http.get(url).subscribe();

    const req = httpMock.expectOne(url);

    expect(req.request.headers.has('Authorization'))
      .toBe(false);

    req.flush({});
  });

  it('should not add JWT token to login requests', () => {
    const url = `${environment.apiUrl}/auth/login`;

    http.post(url, {}).subscribe();

    const req = httpMock.expectOne(url);

    expect(req.request.headers.has('Authorization'))
      .toBe(false);

    req.flush({});
  });

  it('should not add JWT token to register requests', () => {
    const url = `${environment.apiUrl}/auth/register`;

    http.post(url, {}).subscribe();

    const req = httpMock.expectOne(url);

    expect(req.request.headers.has('Authorization'))
      .toBe(false);

    req.flush({});
  });

  it('should not add Authorization header without a token', () => {
    token = null;

    const url = `${environment.apiUrl}/outages`;

    http.get(url).subscribe();

    const req = httpMock.expectOne(url);

    expect(req.request.headers.has('Authorization'))
      .toBe(false);

    req.flush([]);
  });

  it('should logout and redirect on 401 response', () => {
    const url = `${environment.apiUrl}/auth/me`;

    http.get(url).subscribe({
      error: () => {}
    });

    const req = httpMock.expectOne(url);

    req.flush(
      { detail: 'Invalid token' },
      {
        status: 401,
        statusText: 'Unauthorized'
      }
    );

    expect(loggedOut).toBe(true);
    expect(redirectedTo).toEqual(['/login']);
  });

  it('should not logout on 403 response', () => {
    const url = `${environment.apiUrl}/admin/users`;

    http.get(url).subscribe({
      error: () => {}
    });

    const req = httpMock.expectOne(url);

    req.flush(
      { detail: 'Forbidden' },
      {
        status: 403,
        statusText: 'Forbidden'
      }
    );

    expect(loggedOut).toBe(false);
  });
});