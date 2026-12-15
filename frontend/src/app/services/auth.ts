import { Injectable, inject, signal } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { tap, switchMap } from 'rxjs';

import { environment } from '../../environments/environment';
import {
  LoginRequest,
  LoginResponse,
  RegisterRequest
} from '../models/auth.model';
import { User } from '../models/user.model';

@Injectable({
  providedIn: 'root'
})
export class Auth {
  private http = inject(HttpClient);
  private apiUrl = `${environment.apiUrl}/auth`;

  private currentUser = signal<User | null>(null);
  readonly user = this.currentUser.asReadonly();

  login(data: LoginRequest) {
    return this.http.post<LoginResponse>(
      `${this.apiUrl}/login`, data
    ).pipe(
      tap(response => {
        localStorage.setItem('access_token', response.access_token);
      }),
      switchMap(() => this.getMe())
    );
  }

  register(data: RegisterRequest) {
    return this.http.post<User>(
      `${this.apiUrl}/register`, data
    );
  }

  getMe() {
    return this.http.get<User>(`${this.apiUrl}/me`).pipe(
      tap(user => this.currentUser.set(user))
    );
  }

  getToken(): string | null {
    return localStorage.getItem('access_token');
  }

  isAuthenticated(): boolean {
    return !!this.getToken();
  }

  logout(): void {
    localStorage.removeItem('access_token');
    this.currentUser.set(null);
  }
}