import { Role } from '../constants/roles';

declare module 'express-serve-static-core' {
  interface Request {
    user?: {
      userId: string;
      email: string;
      role: Role;
    };
  }
}

export {};
