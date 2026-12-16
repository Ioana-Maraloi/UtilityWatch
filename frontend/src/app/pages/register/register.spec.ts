import { ComponentFixture, TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { provideHttpClient } from '@angular/common/http';
import { provideHttpClientTesting } from '@angular/common/http/testing';

import { Register } from './register';

describe('Register', () => {
  let component: Register;
  let fixture: ComponentFixture<Register>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [Register],
      providers: [
        provideRouter([]),
        provideHttpClient(),
        provideHttpClientTesting()
      ]
    }).compileComponents();

    fixture = TestBed.createComponent(Register);
    component = fixture.componentInstance;
    await fixture.whenStable();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });

  it('should have an invalid form initially', () => {
    expect(component.form.invalid).toBe(true);
  });

  it('should reject passwords shorter than 8 characters', () => {
    component.form.setValue({
      full_name: 'Test User',
      email: 'test@example.com',
      password: '123',
      confirm_password: '123'
    });

    expect(component.form.invalid).toBe(true);
  });

  it('should reject passwords longer than 72 characters', () => {
    component.form.setValue({
      full_name: 'Test User',
      email: 'test@example.com',
      password: 'a'.repeat(73),
      confirm_password: 'a'.repeat(73)
    });

    expect(component.form.controls.password.hasError('maxlength')).toBe(true);
    expect(component.form.invalid).toBe(true);
  });

  it('should show password requirements beside the password field', () => {
    const guidance = fixture.nativeElement.querySelector('#password-guidance');

    expect(guidance.textContent).toContain('Între 8 și 72 de caractere');
  });

  it('should reject different passwords', () => {
    component.form.setValue({
      full_name: 'Test User',
      email: 'test@example.com',
      password: 'password123',
      confirm_password: 'password456'
    });

    component.submit();

    expect(component.error).toBe('Parolele nu coincid.');
  });
});