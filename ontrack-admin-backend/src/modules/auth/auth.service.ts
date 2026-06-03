import { UserModel } from '../users/user.model';
import { comparePassword, hashPassword } from '../../common/utils/password';
import { signToken } from '../../common/utils/jwt';
import { Role } from '../../common/constants/roles';

export class AuthService {
  async login(email: string, password: string) {
    const user = await UserModel.findOne({ email: email.toLowerCase(), role: Role.ADMIN });
    if (!user) throw new Error('Invalid credentials');

    const isMatch = await comparePassword(password, user.password);
    if (!isMatch) throw new Error('Invalid credentials');

    if (user.status !== 'ACTIVE') throw new Error('Account is not active');

    const token = signToken({ userId: user._id.toString(), email: user.email, role: user.role });

    return {
      access_token: token,
      refresh_token: '',
      user: {
        id: user._id.toString(),
        full_name: user.fullName,
        email: user.email,
        role: user.role,
      },
    };
  }

  async getMe(userId: string) {
    const user = await UserModel.findById(userId).select('-password');
    if (!user) throw new Error('User not found');
    return user;
  }

  async changePassword(userId: string, currentPassword: string, newPassword: string) {
    const user = await UserModel.findById(userId);
    if (!user) throw new Error('User not found');

    const isMatch = await comparePassword(currentPassword, user.password);
    if (!isMatch) throw new Error('Current password is incorrect');

    user.password = await hashPassword(newPassword);
    await user.save();
  }
}

export const authService = new AuthService();
