import { TestBed } from '@angular/core/testing';
import {
  ActivatedRouteSnapshot,
  RouterStateSnapshot,
  Router,
  provideRouter
} from '@angular/router';
import { of, firstValueFrom, isObservable } from 'rxjs';

import { roleGuard } from './role-guard';
import { Auth } from '../services/auth';
import { Role } from '../models/user.model';

describe('roleGuard', () => {
  let userRole: Role;
  let authenticated: boolean;

  beforeEach(() => {
    userRole = 'citizen';
    authenticated = true;

    TestBed.configureTestingModule({
      providers: [
        provideRouter([]),
        {
          provide: Auth,
          useValue: {
            isAuthenticated: () => authenticated,
            getMe: () => of({ role: userRole }),
            logout: () => {
              authenticated = false;
            }
          }
        }
      ]
    });
  });

  const executeGuard = async (roles: Role[]) => {
    const result = TestBed.runInInjectionContext(() =>
      roleGuard(
        { data: { roles } } as unknown as ActivatedRouteSnapshot,
        {} as RouterStateSnapshot
      )
    );

    return isObservable(result)
      ? firstValueFrom(result)
      : result;
  };

  it('should allow users with the correct role', async () => {
    userRole = 'dispatcher';

    expect(await executeGuard(['dispatcher'])).toBe(true);
  });

  it('should reject users with an incorrect role', async () => {
    userRole = 'citizen';

    const router = TestBed.inject(Router);

    expect(await executeGuard(['admin'])).toEqual(
      router.createUrlTree(['/'])
    );
  });

  it('should redirect unauthenticated users to login', async () => {
    authenticated = false;

    const router = TestBed.inject(Router);

    expect(await executeGuard(['citizen'])).toEqual(
      router.createUrlTree(['/login'])
    );
  });

  it('should allow access when one of the roles matches', async () => {
    userRole = 'admin';

    expect(
      await executeGuard(['dispatcher', 'admin'])
    ).toBe(true);
  });
});