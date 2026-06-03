export const generateEmployeeCode = (prefix = 'EMP'): string => {
  const num = Math.floor(10000 + Math.random() * 90000);
  return `${prefix}${num}`;
};

export const generateStoreCode = (city: string, num: number): string => {
  const prefix = city.substring(0, 3).toUpperCase();
  return `${prefix}${String(num).padStart(3, '0')}`;
};
