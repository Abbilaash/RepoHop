export class AuthService {
  verifyToken(token: string) {
    return token.length > 0;
  }
}
