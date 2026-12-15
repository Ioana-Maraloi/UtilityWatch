import { inject } from '@angular/core';
import { CanActivateFn, Router } from '@angular/router';
import { map, catchError, of } from 'rxjs';

import { Auth } from '../services/auth';
import { Role } from '../models/user.model';

export const roleGuard: CanActivateFn = (route) => {
  const auth = inject(Auth);
  const router = inject(Router);

  const allowedRoles = route.data['roles'] as Role[];

  if (!auth.isAuthenticated()) {
    return router.createUrlTree(['/login']);
  }

  return auth.getMe().pipe(
    map(user => {
      return allowedRoles?.includes(user.role)
        ? true
        : router.createUrlTree(['/']);
    }),
    catchError(() => {
      auth.logout();
      return of(router.createUrlTree(['/login']));
    })
  );
};