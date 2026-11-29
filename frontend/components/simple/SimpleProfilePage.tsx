"use client";
import { useEffect, useState, type FormEvent } from "react";
import Link from "next/link";
import { apiRequest } from "@/lib/api";
import { VolunteerWorkspaceFrame } from "@/components/portal/VolunteerWorkspaceFrame";
import {
  PortalShell,
  StatusMessage,
  useLoad,
  type Profile,
} from "@/components/portal/shared";

export function SimpleProfilePage() {
  const { data, loading, error, refresh } = useLoad<Profile>("/me/profile");
  const [form, setForm] = useState({ name: "", phone: "", city: "", dob: "" });
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    if (data)
      setForm({
        name: data.name,
        phone: data.phone || "",
        city: data.city || "",
        dob: data.dob?.slice(0, 10) || "",
      });
  }, [data]);
  async function save(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setMessage("");
    try {
      await apiRequest("/me/profile", {
        method: "PATCH",
        body: JSON.stringify({ ...form, dob: form.dob || null }),
      });
      setMessage("Đã lưu hồ sơ.");
      refresh();
    } catch (e) {
      setMessage(e instanceof Error ? e.message : "Không lưu được hồ sơ.");
    } finally {
      setBusy(false);
    }
  }
  return (
    <PortalShell>
      <VolunteerWorkspaceFrame active="/profile" profile={data}>
        <div className="simple-page">
          <h1>Hồ sơ cá nhân</h1>
          <StatusMessage loading={loading} error={error} />
          {data && (
            <form className="portal-card simple-form" onSubmit={save}>
              <p>
                {data.email} · {data.role_title || data.role}
              </p>
              <label>
                Họ và tên
                <input
                  required
                  minLength={1}
                  maxLength={150}
                  value={form.name}
                  onChange={(e) => setForm({ ...form, name: e.target.value })}
                />
              </label>
              <label>
                Số điện thoại
                <input
                  type="tel"
                  maxLength={40}
                  value={form.phone}
                  onChange={(e) => setForm({ ...form, phone: e.target.value })}
                />
              </label>
              <label>
                Tỉnh hoặc thành phố
                <input
                  maxLength={120}
                  value={form.city}
                  onChange={(e) => setForm({ ...form, city: e.target.value })}
                />
              </label>
              <label>
                Ngày sinh
                <input
                  type="date"
                  value={form.dob}
                  onChange={(e) => setForm({ ...form, dob: e.target.value })}
                />
              </label>
              <p role="status">{message}</p>
              <button className="btn btn-primary" disabled={busy}>
                {busy ? "Đang lưu..." : "Lưu hồ sơ"}
              </button>
              {data.role === "volunteer" && (
                <Link
                  className="btn btn-outline"
                  href="/organizer/manage?onboard=1"
                >
                  Đăng ký tổ chức
                </Link>
              )}
            </form>
          )}
        </div>
      </VolunteerWorkspaceFrame>
    </PortalShell>
  );
}
