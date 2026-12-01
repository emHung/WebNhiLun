import type { SupabaseClient } from "@supabase/supabase-js";

type MfaApi = SupabaseClient["auth"]["mfa"];

export async function verifiedTotp(mfa: MfaApi) {
  const result = await mfa.listFactors();
  if (result.error) throw result.error;
  return result.data.totp.find((factor) => factor.status === "verified");
}

export async function prepareTotp(mfa: MfaApi) {
  const factors = await mfa.listFactors();
  if (factors.error) throw factors.error;
  const verified = factors.data.totp.find((item) => item.status === "verified");
  if (verified) return { id: verified.id, uri: null };
  for (const item of factors.data.all) {
    if (item.status === "unverified" && item.factor_type === "totp" && item.friendly_name === "NhiLun") {
      const removed = await mfa.unenroll({ factorId: item.id });
      if (removed.error) throw removed.error;
    }
  }
  const result = await mfa.enroll({ factorType: "totp", friendlyName: "NhiLun" });
  if (result.error) throw result.error;
  return { id: result.data.id, uri: result.data.totp.uri };
}
