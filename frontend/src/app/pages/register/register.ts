import { Component, inject } from '@angular/core';
import {
  ReactiveFormsModule,
  FormBuilder,
  Validators
} from '@angular/forms';
import { Router, RouterLink } from '@angular/router';

import { Auth } from '../../services/auth';

@Component({
  selector: 'app-register',
  imports: [ReactiveFormsModule, RouterLink],
  templateUrl: './register.html',
  styleUrl: './register.scss'
})
export class Register {
  private fb = inject(FormBuilder);
  private auth = inject(Auth);
  private router = inject(Router);

  error = '';
  loading = false;

  form = this.fb.nonNullable.group({
    full_name: ['', Validators.required],
    email: ['', [Validators.required, Validators.email]],
    password: ['', [
      Validators.required,
      Validators.minLength(8),
      Validators.maxLength(72)
    ]],
    confirm_password: ['', Validators.required]
  });

  submit(): void {
    if (this.form.invalid || this.loading) {
      return;
    }

    const data = this.form.getRawValue();

    if (data.password !== data.confirm_password) {
      this.error = 'Parolele nu coincid.';
      return;
    }

    this.error = '';
    this.loading = true;

    this.auth.register({
      full_name: data.full_name,
      email: data.email,
      password: data.password
    }).subscribe({
      next: () => {
        this.loading = false;
        this.router.navigate(['/login']);
      },
      error: () => {
        this.error = 'Inregistrarea a esuat.';
        this.loading = false;
      }
    });
  }
}