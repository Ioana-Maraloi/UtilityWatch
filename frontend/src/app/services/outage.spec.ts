import { TestBed } from '@angular/core/testing';

import { Outage } from './outage';

describe('Outage', () => {
  let service: Outage;

  beforeEach(() => {
    TestBed.configureTestingModule({});
    service = TestBed.inject(Outage);
  });

  it('should be created', () => {
    expect(service).toBeTruthy();
  });
});
