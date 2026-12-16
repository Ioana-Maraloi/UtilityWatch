import { Routes } from '@angular/router';

import { Home } from './pages/home/home';
import { Login } from './pages/login/login';
import { Register } from './pages/register/register';
import { Profile } from './pages/profile/profile';
import { MonitoredAddresses } from './pages/monitored-addresses/monitored-addresses';
import { Dispatcher } from './pages/dispatcher/dispatcher';
import { Admin } from './pages/admin/admin';

import { authGuard } from './guards/auth-guard';
import { roleGuard } from './guards/role-guard';

export const routes: Routes = [
  {
    path: '',
    component: Home
  },
  {
    path: 'login',
    component: Login
  },
  {
    path: 'register',
    component: Register
  },
  {
    path: 'profile',
    component: Profile,
    canActivate: [authGuard]
  },
  {
    path: 'monitored-addresses',
    component: MonitoredAddresses,
    canActivate: [roleGuard],
    data: { roles: ['citizen'] }
  },
  {
    path: 'dispatcher',
    component: Dispatcher,
    canActivate: [roleGuard],
    data: { roles: ['dispatcher'] }
  },
  {
    path: 'admin',
    component: Admin,
    canActivate: [roleGuard],
    data: { roles: ['admin'] }
  },
  {
    path: '**',
    redirectTo: ''
  }
];