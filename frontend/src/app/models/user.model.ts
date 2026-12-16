export type Role = 'citizen' | 'dispatcher' | 'admin';

export interface User {
  id: string;
  email: string;
  full_name: string;
  role: Role;
}