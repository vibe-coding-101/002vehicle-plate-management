/**
 * 计算停车费用
 * @param {number} durationMinutes - 停留时长（分钟）
 * @param {string} vehicleType - 车辆类型: monthly | temporary | unregistered
 * @param {object} settings - 收费标准
 * @param {number} settings.freeDurationMinutes - 免费时长（分钟）
 * @param {number} settings.tempFirstHourRate - 首小时费率
 * @param {number} settings.tempAddonHourRate - 后续每小时费率
 * @returns {object} { fee, feeDetail }
 */
function calculateFee(durationMinutes, vehicleType, settings) {
  const {
    freeDurationMinutes = 15,
    tempFirstHourRate = 5,
    tempAddonHourRate = 3,
  } = settings;

  // 月租车辆免费
  if (vehicleType === 'monthly') {
    return { fee: 0, feeDetail: null };
  }

  // 不超过免费时长
  if (durationMinutes <= freeDurationMinutes) {
    return {
      fee: 0,
      feeDetail: {
        freeMinutes: freeDurationMinutes,
        billableMinutes: 0,
        firstHourRate: tempFirstHourRate,
        addonHourRate: tempAddonHourRate,
        addonHours: 0,
        total: 0,
      },
    };
  }

  const billableMinutes = durationMinutes - freeDurationMinutes;

  // 首小时
  let total = tempFirstHourRate;
  const remainingMinutes = billableMinutes - 60;

  // 后续小时
  let addonHours = 0;
  if (remainingMinutes > 0) {
    addonHours = Math.ceil(remainingMinutes / 60);
    total += addonHours * tempAddonHourRate;
  }

  return {
    fee: total,
    feeDetail: {
      freeMinutes: freeDurationMinutes,
      billableMinutes,
      firstHourRate: tempFirstHourRate,
      addonHourRate: tempAddonHourRate,
      addonHours,
      total,
    },
  };
}

module.exports = { calculateFee };
