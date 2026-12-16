import { Component, inject, OnInit } from '@angular/core';
import { RouterOutlet } from '@angular/router';
import { Navbar } from './components/navbar/navbar';
import { Auth } from './services/auth';

@Component({
  selector: 'app-root',
  imports: [RouterOutlet, Navbar],
  templateUrl: './app.html',
  styleUrl: './app.scss'
})
export class App implements OnInit {
  private auth = inject(Auth);

  ngOnInit(): void {
    if (this.auth.getToken()) {
      this.auth.getMe().subscribe({
        error: () => this.auth.logout()
      });
    }
  }
}