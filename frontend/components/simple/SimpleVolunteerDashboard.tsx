"use client";
import Link from "next/link";
import { useState } from "react";
import { apiRequest } from "@/lib/api";
import { VolunteerWorkspaceFrame } from "@/components/portal/VolunteerWorkspaceFrame";
import {
  PortalShell,
  StatusMessage,
  formatDate,
  useLoad,
  type Application,
  type Profile,
} from "@/components/portal/shared";

const labels: Record<string, string> = {
  pending: "Chờ duyệt",
  approved: "Đã duyệt",
  rejected: "Từ chối",
  cancelled: "Đã hủy",
};

export function SimpleVolunteerDashboard() {
  const { data: profile, refresh: refreshProfile } =
    useLoad<Profile>("/me/profile");
  const { data, loading, error, refresh } =
    useLoad<Application[]>("/me/applications");
  const [filter, setFilter] = useState("all");
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState<string | null>(null);
  const applications = data || [];
  const visible = applications.filter(
    (item) => filter === "all" || item.status === filter,
  );
  async function cancel(item: Application) {
    if (!window.confirm(`Hủy đăng ký ${item.activity_title}?`)) return;
    setBusy(item.id);
    setMessage("");
    try {
      await apiRequest(
        `/me/applications/${encodeURIComponent(item.id)}/cancel`,
        { method: "POST" },
      );
      setMessage("Đã hủy đơn đăng ký.");
      refresh();
    } catch (e) {
      setMessage(e instanceof Error ? e.message : "Không hủy được đơn.");
    } finally {
      setBusy(null);
    }
  }
  return (
    <PortalShell>
      <VolunteerWorkspaceFrame
        active="/volunteer/dashboard?section=applications"
        profile={profile}
      >
        <div className="simple-page">
          <div className="simple-heading">
            <div>
              <h1>Hoạt động của tôi</h1>
              <p>
                Xin chào {profile?.name || "bạn"}. Theo dõi đăng ký và kết quả
                tại đây.
              </p>
            </div>
            <Link className="btn btn-primary" href="/activities">
              Tìm hoạt động
            </Link>
          </div>
          <div className="simple-steps">
            <section className="portal-card">
              <strong>{applications.length}</strong>
              <p>Đơn đăng ký</p>
            </section>
            <section className="portal-card">
              <strong>
                {
                  applications.filter((a) => a.checkin_status === "checked_in")
                    .length
                }
              </strong>
              <p>Hoạt động hoàn thành</p>
            </section>
            <section className="portal-card">
              <strong>{profile?.verified_hours || 0} giờ</strong>
              <p>Đóng góp được công nhận</p>
            </section>
          </div>
          <section className="portal-card">
            <div className="simple-heading">
              <h2>Danh sách đăng ký</h2>
              <button
                className="btn btn-outline btn-sm"
                onClick={() => {
                  refresh();
                  refreshProfile();
                }}
              >
                Làm mới dữ liệu
              </button>
              <label>
                Trạng thái{" "}
                <select
                  value={filter}
                  onChange={(e) => setFilter(e.target.value)}
                >
                  <option value="all">Tất cả</option>
                  {Object.entries(labels).map(([value, label]) => (
                    <option key={value} value={value}>
                      {label}
                    </option>
                  ))}
                </select>
              </label>
            </div>
            <StatusMessage loading={loading} error={error} />
            <p role="status">{message}</p>
            <div className="simple-table">
              <table>
                <thead>
                  <tr>
                    <th>Hoạt động</th>
                    <th>Ngày tham gia</th>
                    <th>Kết quả</th>
                    <th>Thao tác</th>
                  </tr>
                </thead>
                <tbody>
                  {visible.map((item) => (
                    <tr key={item.id}>
                      <td>
                        <Link
                          href={`/activities/${encodeURIComponent(item.slug || item.activity_id)}`}
                        >
                          {item.activity_title}
                        </Link>
                        <small>{item.id}</small>
                      </td>
                      <td>
                        {item.event_date
                          ? formatDate(item.event_date)
                          : "Chưa có lịch"}
                      </td>
                      <td>
                        {item.checkin_status === "checked_in"
                          ? "Đã hoàn thành"
                          : labels[item.status] || item.status}
                        {item.reject_reason && (
                          <small>{item.reject_reason}</small>
                        )}
                      </td>
                      <td>
                        {item.checkin_status === "checked_in" ? (
                          <Link href="/certificates">Xem chứng nhận</Link>
                        ) : (
                          !item.is_historical &&
                          ["pending", "approved"].includes(item.status) && (
                            <button
                              className="btn btn-outline btn-sm"
                              disabled={busy !== null}
                              onClick={() => cancel(item)}
                            >
                              {busy === item.id ? "Đang hủy..." : "Hủy đơn"}
                            </button>
                          )
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            {!loading && !error && !visible.length && (
              <p>Chưa có đơn đăng ký trong nhóm này.</p>
            )}
          </section>
        </div>
      </VolunteerWorkspaceFrame>
    </PortalShell>
  );
}
