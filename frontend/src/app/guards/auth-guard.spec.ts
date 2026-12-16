import { TestBed } from '@angular/core/testing';
import {
  ActivatedRouteSnapshot,
  RouterStateSnapshot,
  Router,
  provideRouter
} from '@angular/router';
import { of, throwError, firstValueFrom, isObservable } from 'rxjs';

import { authGuard } from './auth-guard';
import { Auth } from '../services/auth';

describe('authGuard', () => {
  let authenticated: boolean;
  let validToken: boolean;

  beforeEach(() => {
    authenticated = false;
    validToken = true;

    TestBed.configureTestingModule({
      providers: [
        provideRouter([]),
        {
          provide: Auth,
          useValue: {
            isAuthenticated: () => authenticated,
            getMe: () => validToken
              ? of({ role: 'citizen' })
              : throwError(() => ({ status: 401 })),
            logout: () => {
              authenticated = false;
            }
          }
        }
      ]
    });
  });

  const executeGuard = async () => {
    const result = TestBed.runInInjectionContext(() =>
      authGuard(
        {} as ActivatedRouteSnapshot,
        {} as RouterStateSnapshot
      )
    );

    return isObservable(result)
      ? firstValueFrom(result)
      : result;
  };

  it('should redirect unauthenticated users to login', async () => {
    const router = TestBed.inject(Router);

    expect(await executeGuard()).toEqual(
      router.createUrlTree(['/login'])
    );
  });

  it('should allow authenticated users', async () => {
    authenticated = true;

    expect(await executeGuard()).toBe(true);
  });

  it('should redirect users with an invalid token', async () => {
    authenticated = true;
    validToken = false;

    const router = TestBed.inject(Router);

    expect(await executeGuard()).toEqual(
      router.createUrlTree(['/login'])
    );

    expect(authenticated).toBe(false);
  });
});