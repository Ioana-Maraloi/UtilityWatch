import { Component } from '@angular/core';
import { Map as BucharestMap } from '../../components/map/map';

@Component({
  selector: 'app-home',
  imports: [BucharestMap],
  templateUrl: './home.html',
  styleUrl: './home.scss',
})
export class Home {}
