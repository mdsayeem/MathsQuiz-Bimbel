import {
  GraduationCap,
  LayoutDashboard,
} from "lucide-react";
import {
  Link,
  Outlet,
  useLocation,
} from "react-router-dom";

import { Logo } from "../components/UI";


function StudentLayout() {
  const location = useLocation();

  const isHomePage =
    location.pathname === "/";

  const isAdminLoggedIn = Boolean(
    localStorage.getItem("adminToken"),
  );

  const teacherDestination =
    isAdminLoggedIn
      ? "/admin"
      : "/admin/login";

  const teacherButtonText =
    isAdminLoggedIn
      ? "Dashboard Guru"
      : "Login Guru";

  const TeacherIcon =
    isAdminLoggedIn
      ? LayoutDashboard
      : GraduationCap;

  return (
    <div className="min-h-screen">
      <header className="mx-auto flex max-w-6xl items-center justify-between gap-4 px-5 py-5">
        <Link
          to="/"
          aria-label="MathQuest"
          className="inline-flex shrink-0"
        >
          <Logo />
        </Link>

        {isHomePage && (
          <Link
            to={teacherDestination}
            className={[
              "inline-flex min-h-11",
              "items-center justify-center",
              "gap-2 rounded-xl",
              "border-2 border-violet-200",
              "bg-white/80 px-4",
              "text-sm font-black",
              "text-violet-700",
              "shadow-sm backdrop-blur-md",
              "transition",
              "hover:-translate-y-0.5",
              "hover:border-violet-300",
              "hover:bg-violet-50",
              "hover:shadow-md",
              "focus:ring-4",
              "focus:ring-violet-100",
              "focus:outline-none",
              "sm:px-5",
            ].join(" ")}
          >
            <TeacherIcon
              size={19}
              strokeWidth={2.5}
            />

            <span className="hidden sm:inline">
              {teacherButtonText}
            </span>

            <span className="sm:hidden">
              Guru
            </span>
          </Link>
        )}
      </header>

      <main>
        <Outlet />
      </main>

      <footer className="px-5 py-7 text-center text-sm font-semibold text-slate-500">
        Belajar matematika dengan cara yang menyenangkan.
      </footer>
    </div>
  );
}


export default StudentLayout;