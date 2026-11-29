function hasLocation(profile) {
  return Boolean(
    profile?.area?.trim()
    && profile?.city?.trim()
    && Number.isFinite(profile?.lat)
    && Number.isFinite(profile?.lng),
  );
}

export function isWorkerProfileComplete(profile) {
  return hasLocation(profile) && Array.isArray(profile?.skills) && profile.skills.length > 0;
}

export function isEmployerProfileComplete(profile) {
  return hasLocation(profile);
}
