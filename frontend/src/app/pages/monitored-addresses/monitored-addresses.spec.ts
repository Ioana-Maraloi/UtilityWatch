import { ComponentFixture, TestBed } from '@angular/core/testing';

import { MonitoredAddresses } from './monitored-addresses';

describe('MonitoredAddresses', () => {
  let component: MonitoredAddresses;
  let fixture: ComponentFixture<MonitoredAddresses>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [MonitoredAddresses],
    }).compileComponents();

    fixture = TestBed.createComponent(MonitoredAddresses);
    component = fixture.componentInstance;
    await fixture.whenStable();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });
});
