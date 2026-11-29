"use client";
import Link from "next/link";
import { MediaImage } from "@/components/portal/MediaImage";
import styles from "./SimpleHomePage.module.css";
import { ActivityCard } from "@/components/portal/ActivityCard";
import {
  PortalShell,
  useLoad,
  type Activity,
} from "@/components/portal/shared";

export function SimpleHomePage() {
  const { data, loading, error, refresh, isValidating } = useLoad<{
    items: Activity[];
  }>("/activities?limit=6");
  return (
    <PortalShell>
      <main className={styles.page}>
        <section className={styles.hero} aria-labelledby="home-title">
          <div className={styles.intro}>
            <span className={styles.eyebrow}>
              <i className="ri-seedling-line" aria-hidden="true" /> NHỮNG ĐIỀU
              TỐT ĐẸP BẮT ĐẦU TỪ BẠN
            </span>
            <h1 id="home-title">
              Một chút thời gian.
              <br />
              <em>Một thay đổi lớn.</em>
            </h1>
            <p>
              Kết nối với những hoạt động tình nguyện phù hợp. Cùng góp sức cho
              cộng đồng, từ những việc nhỏ mỗi ngày.
            </p>
            <div className={styles.actions}>
              <a className={styles.primary} href="#hoat-dong">
                Khám phá hoạt động <span aria-hidden="true">↗</span>
              </a>
              <Link className={styles.secondary} href="/dashboard">
                Hoạt động của tôi <span aria-hidden="true">→</span>
              </Link>
            </div>
            <div className={styles.assurance}>
              <i className="ri-checkbox-circle-line" aria-hidden="true" /> Theo
              dõi đăng ký, giờ đóng góp và chứng nhận tại một nơi.
            </div>
          </div>
          <div className={styles.visual}>
            <MediaImage
              src="/legacy/images/home-hero-volunteer.jpg"
              alt="Các tình nguyện viên cùng tham gia hoạt động cộng đồng"
              loading="eager"
              fetchPriority="high"
              sizes="(max-width: 760px) 100vw, 50vw"
            />
            <div className={styles.photoNote}>
              <i className="ri-heart-2-line" aria-hidden="true" />
              <div>
                <strong>Cùng nhau, mình làm được.</strong>
                <span>Mỗi hành động nhỏ đều có ý nghĩa.</span>
              </div>
            </div>
          </div>
        </section>
        <form
          className={styles.search}
          action="/activities"
          method="get"
          role="search"
        >
          <label htmlFor="home-search">
            <i className="ri-search-line" aria-hidden="true" /> Bạn muốn góp sức
            ở đâu?
          </label>
          <input
            id="home-search"
            name="search"
            type="search"
            maxLength={200}
            placeholder="Tên hoạt động, địa điểm, tổ chức…"
          />
          <button className={styles.primary} type="submit">
            Tìm hoạt động{" "}
            <i className="ri-arrow-right-line" aria-hidden="true" />
          </button>
        </form>
        <section
          id="hoat-dong"
          className={styles.activities}
          aria-labelledby="activities-title"
        >
          <div className={styles.sectionHead}>
            <div>
              <span className={styles.eyebrow}>TÌM MỘT ĐIỀU Ý NGHĨA</span>
              <h2 id="activities-title">Có một nơi đang cần bạn</h2>
              <p>Khám phá hoạt động và chọn cách đóng góp phù hợp với mình.</p>
            </div>
            <Link href="/activities" className={styles.secondary}>
              Xem tất cả <span aria-hidden="true">↗</span>
            </Link>
          </div>
          {loading && (
            <div className={styles.state} role="status">
              Đang tìm những hoạt động dành cho bạn…
            </div>
          )}
          {error && (
            <div className={styles.state} role="alert">
              <i className="ri-cloud-off-line" aria-hidden="true" />
              <h3>Chưa thể tải hoạt động</h3>
              <p>Vui lòng thử lại sau ít phút.</p>
              <button
                type="button"
                className={styles.secondary}
                onClick={refresh}
                disabled={isValidating}
              >
                {isValidating ? "Đang tải lại…" : "Thử lại"}
              </button>
            </div>
          )}
          <div className={styles.grid}>
            {data?.items.map((activity) => (
              <ActivityCard key={activity.id} activity={activity} />
            ))}
          </div>
          {!loading && !error && !data?.items.length && (
            <div className={styles.state}>
              <i className="ri-seedling-line" aria-hidden="true" />
              <h3>Những hoạt động mới đang được chuẩn bị</h3>
              <p>Hãy quay lại để tìm cơ hội tham gia cùng cộng đồng.</p>
            </div>
          )}
        </section>
        <section className={styles.how} aria-labelledby="how-title">
          <div className={styles.sectionHead}>
            <div>
              <span className={styles.eyebrow}>BẮT ĐẦU THẬT ĐƠN GIẢN</span>
              <h2 id="how-title">Từ mong muốn đến hành động</h2>
            </div>
            <span className={styles.muted}>
              Ba bước để cùng tạo nên thay đổi.
            </span>
          </div>
          <ol className={styles.steps}>
            {[
              [
                "ri-compass-3-line",
                "Tìm điều bạn quan tâm",
                "Chọn hoạt động phù hợp với thời gian, địa điểm và khả năng của bạn.",
              ],
              [
                "ri-send-plane-line",
                "Gửi đăng ký tham gia",
                "Nộp đơn và theo dõi kết quả xét duyệt từ ban tổ chức.",
              ],
              [
                "ri-medal-line",
                "Góp sức và được ghi nhận",
                "Tham gia, được điểm danh và nhận chứng nhận cùng giờ đóng góp.",
              ],
            ].map(([icon, title, description], index) => (
              <li key={title}>
                <div className={styles.stepTop}>
                  <i className={icon} aria-hidden="true" />
                  <span>0{index + 1}</span>
                </div>
                <h3>{title}</h3>
                <p>{description}</p>
              </li>
            ))}
          </ol>
        </section>
        <section className={styles.closing}>
          <div>
            <span className={styles.eyebrow}>
              MỘT CỘNG ĐỒNG. NHIỀU CÁCH ĐÓNG GÓP.
            </span>
            <h2>Sẵn sàng bắt đầu hành trình của bạn?</h2>
            <p>
              Chọn một hoạt động, dành một chút thời gian, tạo thêm một điều tốt
              đẹp.
            </p>
          </div>
          <Link className={styles.primary} href="/activities">
            Bắt đầu khám phá <span aria-hidden="true">↗</span>
          </Link>
        </section>
      </main>
    </PortalShell>
  );
}

export function SimpleAboutPage() {
  return (
    <PortalShell>
      <main className="container simple-page">
        <section className="portal-card">
          <h1>Giới thiệu NhiLun</h1>
          <p>
            NhiLun kết nối tình nguyện viên với các hoạt động cộng đồng và hỗ
            trợ ban tổ chức quản lý việc tham gia.
          </p>
          <h2>Dành cho tình nguyện viên</h2>
          <p>
            Tạo tài khoản, chọn hoạt động, gửi đơn và theo dõi kết quả. Sau khi
            tham gia và được điểm danh, bạn có thể xem chứng nhận của mình.
          </p>
          <h2>Dành cho ban tổ chức</h2>
          <p>
            Đăng ký tổ chức, gửi hoạt động để kiểm duyệt, xét duyệt ứng viên và
            ghi nhận sự tham gia.
          </p>
          <Link className="btn btn-primary" href="/activities">
            Khám phá hoạt động
          </Link>
        </section>
      </main>
    </PortalShell>
  );
}
