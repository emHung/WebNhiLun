"use client";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { createClient } from "@/lib/supabase/client";
import { prepareTotp, verifiedTotp } from "@/lib/supabase/mfa-setup";
import { apiRequest } from "@/lib/api";
import styles from "./page.module.css";

export default function MfaPage() {
  const router = useRouter();
  const [factor, setFactor] = useState("");
  const [qr, setQr] = useState("");
  const [code, setCode] = useState("");
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  const [ready, setReady] = useState(false);
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    let active = true;
    setReady(false); setMessage("");
    const client = createClient();
    void (async () => {
      const user = await client.auth.getUser();
      if (!active) return;
      if (user.error || !user.data.user) { router.replace("/auth"); return; }
      const existing = await verifiedTotp(client.auth.mfa);
      if (!active) return;
      setFactor(existing?.id || "");
      setReady(true);
    })().catch(() => {
      if (active) setMessage("Không tải được cấu hình xác thực. Kiểm tra kết nối rồi bấm Thử lại.");
    });
    return () => { active = false; };
  }, [router, attempt]);

  async function enroll() {
    if (busy) return;
    setBusy(true); setMessage("");
    try {
      const setup = await prepareTotp(createClient().auth.mfa);
      if (setup.uri) {
        const QRCode = await import("qrcode");
        setQr(await QRCode.toDataURL(setup.uri, { width: 240, margin: 2 }));
      }
      setFactor(setup.id);
    } catch {
      setMessage("Không tạo được mã thiết lập. Vui lòng kiểm tra kết nối rồi thử lại. Cấu hình đã xác minh được giữ nguyên.");
    } finally { setBusy(false); }
  }

  async function verify(event: React.FormEvent) {
    event.preventDefault();
    if (busy || !/^\d{6}$/.test(code)) return;
    setBusy(true); setMessage("");
    try {
      const result = await createClient().auth.mfa.challengeAndVerify({ factorId: factor, code });
      if (result.error) throw result.error;
      const profile = await apiRequest<{ requires_mfa: boolean }>("/auth/me");
      if (profile.requires_mfa) throw new Error("MFA verification incomplete");
      setQr(""); setCode("");
      router.replace("/dashboard"); router.refresh();
    } catch {
      setMessage("Chưa xác nhận được mã. Nhập mã mới từ ứng dụng, kiểm tra giờ trên điện thoại và thử lại.");
    } finally { setBusy(false); }
  }

  return <main className={styles.page}>
    <section className={styles.card} aria-labelledby="mfa-heading">
      <div className={styles.icon} aria-hidden="true"><i className="ri-shield-keyhole-line" /></div>
      <span className={styles.eyebrow}>BẢO VỆ TÀI KHOẢN QUẢN TRỊ</span>
      <h1 id="mfa-heading">Xác thực hai lớp</h1>
      <p className={styles.intro}>Bạn đã đăng nhập. Hãy xác nhận thêm bằng ứng dụng tạo mã để vào khu vực quản trị.</p>
      {!ready && !message && <p role="status">Đang kiểm tra cấu hình xác thực…</p>}
      {message && <p className={styles.alert} role="alert">{message}</p>}
      {!ready && message && <button className={styles.primary} onClick={() => setAttempt((value) => value + 1)}>Thử lại</button>}
      {ready && !factor && <>
        <ol className={styles.steps}>
          <li>Mở Google Authenticator, Microsoft Authenticator hoặc ứng dụng tạo mã bạn đang dùng.</li>
          <li>Bấm nút bên dưới để tạo mã QR, rồi dùng ứng dụng quét mã.</li>
          <li>Nhập mã 6 chữ số từ ứng dụng để hoàn tất.</li>
        </ol>
        <button className={styles.primary} onClick={enroll} disabled={busy}>{busy ? "Đang tạo mã QR…" : "Thiết lập ứng dụng xác thực"}</button>
      </>}
      {qr && <div className={styles.qr}>
        <p>Quét mã bằng ứng dụng xác thực trên điện thoại.</p>
        <img src={qr} alt="Mã QR thiết lập xác thực hai lớp" width={240} height={240} />
        <small>Không chia sẻ hoặc gửi ảnh mã QR này cho người khác.</small>
      </div>}
      {ready && factor && <form className={styles.form} onSubmit={verify}>
        {!qr && <p>Nhập mã từ ứng dụng đã liên kết với tài khoản này. Mã không được gửi qua email hoặc SMS.</p>}
        <label htmlFor="mfa-code">Mã xác thực 6 chữ số</label>
        <input id="mfa-code" value={code} onChange={(event) => setCode(event.target.value.replace(/\D/g, "").slice(0, 6))} inputMode="numeric" autoComplete="one-time-code" pattern="[0-9]{6}" maxLength={6} placeholder="000000" required aria-describedby="mfa-code-help" />
        <small id="mfa-code-help">Mã thay đổi liên tục. Nếu hết hạn, nhập mã mới đang hiển thị.</small>
        <button className={styles.primary} disabled={busy || code.length !== 6}>{busy ? "Đang xác nhận…" : "Xác nhận và tiếp tục"}</button>
      </form>}
      <p className={styles.help}>Đã mất ứng dụng tạo mã? Liên hệ chủ hệ thống để khôi phục quyền truy cập.</p>
      <a className={styles.back} href="/">← Về trang chủ</a>
    </section>
  </main>;
}
