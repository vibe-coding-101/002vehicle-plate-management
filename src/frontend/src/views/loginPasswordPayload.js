export function buildForcedPasswordChangePayload(currentPassword, newPassword, confirmPassword) {
  return {
    currentPassword,
    newPassword,
    confirmPassword
  }
}
