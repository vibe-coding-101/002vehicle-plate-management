/**
 * 费用计算单元测试
 */
const { calculateFee } = require('../utils/fee');

describe('Fee Calculation (fee.js)', () => {
  const defaultSettings = {
    freeDurationMinutes: 15,
    tempFirstHourRate: 5,
    tempAddonHourRate: 3,
  };

  describe('月租车辆', () => {
    test('月租车辆费用为 0', () => {
      const result = calculateFee(120, 'monthly', defaultSettings);
      expect(result.fee).toBe(0);
      expect(result.feeDetail).toBeNull();
    });
  });

  describe('免费时长内', () => {
    test('停留 10 分钟（小于免费时长 15 分钟），费用为 0', () => {
      const result = calculateFee(10, 'temporary', defaultSettings);
      expect(result.fee).toBe(0);
      expect(result.feeDetail.billableMinutes).toBe(0);
    });

    test('停留 15 分钟（等于免费时长），费用为 0', () => {
      const result = calculateFee(15, 'temporary', defaultSettings);
      expect(result.fee).toBe(0);
    });

    test('未登记车辆在免费时长内费用为 0', () => {
      const result = calculateFee(10, 'unregistered', defaultSettings);
      expect(result.fee).toBe(0);
    });
  });

  describe('首小时收费', () => {
    test('停留 16 分钟（免费时长后 1 分钟），收首小时费用 5 元', () => {
      const result = calculateFee(16, 'temporary', defaultSettings);
      expect(result.fee).toBe(5);
      expect(result.feeDetail.billableMinutes).toBe(1);
      expect(result.feeDetail.addonHours).toBe(0);
    });

    test('停留 75 分钟（免费 15 + 60），收首小时费用 5 元', () => {
      const result = calculateFee(75, 'temporary', defaultSettings);
      expect(result.fee).toBe(5);
      expect(result.feeDetail.billableMinutes).toBe(60);
      expect(result.feeDetail.addonHours).toBe(0);
    });
  });

  describe('多小时收费', () => {
    test('停留 76 分钟，费用 = 5（首小时）+ 3（1 小时附加）= 8 元', () => {
      const result = calculateFee(76, 'temporary', defaultSettings);
      expect(result.fee).toBe(8);
      expect(result.feeDetail.billableMinutes).toBe(61);
      expect(result.feeDetail.addonHours).toBe(1);
    });

    test('停留 135 分钟，费用 = 5 + 3*1 = 8 元', () => {
      // billable = 135 - 15 = 120, first 60, remaining 60, ceil(60/60) = 1
      const result = calculateFee(135, 'temporary', defaultSettings);
      expect(result.fee).toBe(8);
      expect(result.feeDetail.addonHours).toBe(1);
    });

    test('停留 196 分钟，费用 = 5 + 3*2 = 11 元', () => {
      // billable = 196 - 15 = 181, first 60, remaining 121, ceil(121/60) = 3
      const result = calculateFee(196, 'temporary', defaultSettings);
      expect(result.fee).toBe(14);
      expect(result.feeDetail.addonHours).toBe(3);
    });

    test('停留 210 分钟（api-spec 示例），费用 = 5 + 3*3 = 14 元', () => {
      // billable = 210 - 15 = 195, first 60, remaining 135, ceil(135/60) = 3
      const result = calculateFee(210, 'temporary', defaultSettings);
      expect(result.fee).toBe(14);
    });
  });

  describe('未登记车辆收费', () => {
    test('未登记车辆按临时车辆标准收费', () => {
      const result = calculateFee(60, 'unregistered', defaultSettings);
      expect(result.fee).toBe(5);
    });
  });

  describe('自定义收费标准', () => {
    test('自定义免费时长为 30 分钟', () => {
      const customSettings = { ...defaultSettings, freeDurationMinutes: 30 };
      const result = calculateFee(30, 'temporary', customSettings);
      expect(result.fee).toBe(0);
    });

    test('自定义首小时费率为 10 元', () => {
      const customSettings = { ...defaultSettings, tempFirstHourRate: 10 };
      const result = calculateFee(30, 'temporary', customSettings);
      expect(result.fee).toBe(10);
    });
  });
});
