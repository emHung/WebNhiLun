"use client";
import Link from "next/link";
import { useEffect, useRef, useState, type FormEvent } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { apiRequest } from "@/lib/api";
import {
  PortalShell,
  StatusMessage,
  useLoad,
  type Activity,
} from "@/components/portal/shared";

export function SimpleCreateActivityPage() {
  const params = useSearchParams();
  const {
    data: organization,
    loading,
    error,
  } = useLoad<{ name: string; status: string } | null>(
    "/organizer/organization",
  );
  const [form, setForm] = useState({
    title: "",
    category: "",
    event_date: "",
    event_time: "",
    deadline_date: "",
    city: "",
    location: "",
    capacity: "20",
    verified_hours: "0",
    description: "",
  });
  const [draftId, setDraftId] = useState<string | null>(params.get("draft"));
  const [banner, setBanner] = useState<File | null>(null);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const requestKey = useRef<string | null>(null);
  const loadedDraft = useRef<string | null>(null);
  const draft = useLoad<
    Activity & {
      idempotency_key?: string;
      short_description?: string;
      draft_payload?: Record<string, string | number>;
    }
  >(draftId ? `/organizer/activities/${encodeURIComponent(draftId)}` : null);
  useEffect(() => {
    if (!draft.data || loadedDraft.current === draft.data.id) return;
    const record = draft.data;
    loadedDraft.current = record.id;
    requestKey.current = record.idempotency_key || requestKey.current;
    setForm({
      title: record.title,
      category: record.category,
      event_date: record.event_date,
      event_time: record.event_time,
      deadline_date: record.deadline_date || "",
      city: record.city,
      location: record.location,
      capacity: String(record.capacity),
      verified_hours: String(record.verified_hours),
      description: record.description,
    });
  }, [draft.data]);
  const router = useRouter();
  function update(key: keyof typeof form, value: string) {
    setForm((current) => ({ ...current, [key]: value }));
  }
  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setMessage("");
    const publish =
      (event.nativeEvent as SubmitEvent).submitter?.getAttribute("value") ===
      "publish";
    requestKey.current ||= crypto.randomUUID();
    const payload = {
      ...form,
      capacity: Number(form.capacity),
      verified_hours: Number(form.verified_hours),
      deadline_date: form.deadline_date || null,
      idempotency_key: requestKey.current,
      publish: false,
      schedule: draft.data?.schedule || [],
      requirements: draft.data?.requirements,
      items_to_bring: draft.data?.items_to_bring,
      contact: draft.data?.contact,
      short_description: draft.data?.short_description || "",
      draft_payload: draft.data?.draft_payload,
    };
    try {
      const draft = await apiRequest<{ id: string }>(
        draftId
          ? `/organizer/activities/${encodeURIComponent(draftId)}`
          : "/organizer/activities",
        { method: draftId ? "PUT" : "POST", body: JSON.stringify(payload) },
      );
      setDraftId(draft.id);
      if (banner) {
        const file = new FormData();
        file.append("file", banner);
        await apiRequest(
          `/organizer/activities/${encodeURIComponent(draft.id)}/banner`,
          { method: "POST", body: file },
        );
        setBanner(null);
      }
      if (publish) {
        await apiRequest(
          `/organizer/activities/${encodeURIComponent(draft.id)}`,
          {
            method: "PUT",
            body: JSON.stringify({ ...payload, publish: true }),
          },
        );
        router.push("/organizer/manage");
      } else {
        setMessage(
          "Đã lưu bản nháp. Bạn có thể tiếp tục chỉnh sửa hoặc gửi duyệt.",
        );
        router.replace(
          `/organizer/create-event?draft=${encodeURIComponent(draft.id)}`,
        );
      }
    } catch (e) {
      setMessage(e instanceof Error ? e.message : "Không lưu được hoạt động.");
    } finally {
      setBusy(false);
    }
  }
  return (
    <PortalShell>
      <main className="container simple-page">
        <h1>{draftId ? "Chỉnh sửa bản nháp" : "Tạo hoạt động"}</h1>
        <StatusMessage
          loading={loading || draft.loading}
          error={error || draft.error}
        />
        {organization && (
          <p>
            Đơn vị tổ chức: <strong>{organization.name}</strong>
          </p>
        )}
        {!loading && !error && !organization && (
          <p>
            Bạn cần{" "}
            <Link href="/organizer/manage?onboard=1">đăng ký tổ chức</Link>{" "}
            trước.
          </p>
        )}
        {organization && (!draftId || draft.data) && !draft.error && (
          <form className="portal-card simple-form" onSubmit={save}>
            <label>
              Tên hoạt động
              <input
                required
                minLength={3}
                maxLength={250}
                value={form.title}
                onChange={(e) => update("title", e.target.value)}
              />
            </label>
            <div className="simple-form-grid">
              <label>
                Lĩnh vực
                <input
                  required
                  maxLength={120}
                  value={form.category}
                  onChange={(e) => update("category", e.target.value)}
                  placeholder="Ví dụ: Môi trường"
                />
              </label>
              <label>
                Ngày diễn ra
                <input
                  type="date"
                  required
                  value={form.event_date}
                  onChange={(e) => update("event_date", e.target.value)}
                />
              </label>
              <label>
                Thời gian
                <input
                  required
                  maxLength={100}
                  value={form.event_time}
                  onChange={(e) => update("event_time", e.target.value)}
                  placeholder="Ví dụ: 08:00 - 11:00"
                />
              </label>
              <label>
                Hạn đăng ký
                <input
                  type="date"
                  max={form.event_date || undefined}
                  value={form.deadline_date}
                  onChange={(e) => update("deadline_date", e.target.value)}
                />
              </label>
              <label>
                Tỉnh hoặc thành phố
                <input
                  required
                  maxLength={120}
                  value={form.city}
                  onChange={(e) => update("city", e.target.value)}
                />
              </label>
              <label>
                Địa điểm
                <input
                  required
                  maxLength={500}
                  value={form.location}
                  onChange={(e) => update("location", e.target.value)}
                />
              </label>
              <label>
                Số người tham gia
                <input
                  type="number"
                  required
                  min={1}
                  max={100000}
                  value={form.capacity}
                  onChange={(e) => update("capacity", e.target.value)}
                />
              </label>
              <label>
                Số giờ công nhận
                <input
                  type="number"
                  required
                  min={0}
                  max={1000}
                  value={form.verified_hours}
                  onChange={(e) => update("verified_hours", e.target.value)}
                />
              </label>
            </div>
            <label>
              Mô tả
              <textarea
                maxLength={20000}
                rows={5}
                value={form.description}
                onChange={(e) => update("description", e.target.value)}
              />
            </label>
            <label>
              Ảnh hoạt động (không bắt buộc)
              <input
                type="file"
                accept="image/jpeg,image/png,image/webp"
                onChange={(e) => setBanner(e.target.files?.[0] || null)}
              />
            </label>
            <p role="status">{message}</p>
            {organization.status !== "approved" && (
              <p>
                Tổ chức đang chờ kiểm duyệt. Bạn có thể lưu bản nháp và gửi hoạt
                động sau khi tổ chức được duyệt.
              </p>
            )}
            <div className="simple-actions">
              <button
                className="btn btn-outline"
                type="submit"
                value="draft"
                disabled={busy}
              >
                Lưu bản nháp
              </button>
              <button
                className="btn btn-primary"
                type="submit"
                value="publish"
                disabled={busy || organization.status !== "approved"}
              >
                {busy ? "Đang lưu..." : "Gửi Admin duyệt"}
              </button>
              <Link href="/organizer/manage">Về quản lý</Link>
            </div>
          </form>
        )}
      </main>
    </PortalShell>
  );
}
