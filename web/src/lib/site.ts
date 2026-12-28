export const SITE_NAME = "joulegap";
export const SITE_URL = (
  process.env.NEXT_PUBLIC_APP_URL || "https://joulegap.tanisheesh.in"
).replace(/\/$/, "");
export const REPO_URL = "https://github.com/tanisheesh/joulegap";
export const SOFTWARE_DOI_URL = "https://doi.org/10.5281/zenodo.25711630"; // All versions
export const TAGLINE = "Does faster code use less energy?";
export const DESCRIPTION =
  "Usually, but not always. See 90 code changes measured with a real energy meter on one laptop, then compare two versions of your own program. Open source.";
export const CONTACT_EMAIL = "hi@tanisheesh.in";
export const LAST_UPDATED = "2026-12-28";

export function docUrl(path: string): string {
  return `${REPO_URL}/blob/main/${path}`;
}
