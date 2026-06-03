import { SettingModel, ISetting } from './setting.model';

export class SettingRepository {
  async get() { return SettingModel.findOne(); }
  async upsert(data: Partial<ISetting>) {
    const existing = await SettingModel.findOne();
    if (existing) return SettingModel.findByIdAndUpdate(existing._id, data, { new: true });
    return SettingModel.create(data);
  }
}
export const settingRepository = new SettingRepository();
