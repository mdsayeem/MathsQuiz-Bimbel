import {
  LayoutDashboard,
  ListChecks,
  LogOut,
} from "lucide-react";
import {
  NavLink,
  Outlet,
  useNavigate,
} from "react-router-dom";

import { Logo } from "../components/UI";


function AdminLayout() {
  const navigate = useNavigate();

  function getDesktopNavClass({
    isActive,
  }) {
    return [
      "flex items-center gap-3",
      "rounded-xl px-4 py-3",
      "font-bold transition",
      isActive
        ? "bg-violet-600 text-white shadow-lg shadow-violet-200"
        : "text-slate-600 hover:bg-violet-50 hover:text-violet-700",
    ].join(" ");
  }

  function getMobileNavClass({
    isActive,
  }) {
    return [
      "flex min-h-12 flex-1",
      "items-center justify-center",
      "gap-2 rounded-xl px-3",
      "text-sm font-black",
      "transition",
      isActive
        ? "bg-violet-600 text-white shadow-md shadow-violet-200"
        : "bg-slate-50 text-slate-600 hover:bg-violet-50 hover:text-violet-700",
    ].join(" ");
  }

  function handleLogout() {
    localStorage.removeItem(
      "adminToken",
    );

    localStorage.removeItem(
      "adminUser",
    );

    /*
     * After logout, return to the
     * public student homepage.
     */
    navigate("/", {
      replace: true,
    });
  }

  return (
    <div className="min-h-screen bg-slate-50">
      {/* Desktop sidebar */}
      <aside className="fixed inset-y-0 left-0 z-30 hidden w-64 border-r border-slate-200 bg-white p-5 lg:block">
        <Logo />

        <nav className="mt-10 space-y-2">
          <NavLink
            end
            to="/admin"
            className={
              getDesktopNavClass
            }
          >
            <LayoutDashboard
              size={21}
            />

            Dashboard
          </NavLink>

          <NavLink
            to="/admin/quizzes"
            className={
              getDesktopNavClass
            }
          >
            <ListChecks size={21} />

            Kuis
          </NavLink>
        </nav>

        <button
          type="button"
          onClick={handleLogout}
          className="absolute bottom-6 left-5 flex items-center gap-2 rounded-xl px-4 py-3 font-bold text-red-600 transition hover:bg-red-50"
        >
          <LogOut size={20} />

          Keluar
        </button>
      </aside>

      <div className="lg:pl-64">
        {/* Mobile header */}
        <header className="sticky top-0 z-30 border-b border-slate-200 bg-white/95 px-4 py-4 shadow-sm backdrop-blur-md lg:hidden">
          <div className="flex items-center justify-between gap-3">
            <Logo />

            <button
              type="button"
              onClick={handleLogout}
              aria-label="Keluar dan kembali ke halaman utama"
              title="Keluar"
              className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl text-red-600 transition hover:bg-red-50"
            >
              <LogOut size={21} />
            </button>
          </div>

          {/* Mobile navigation */}
          <nav className="mt-4 flex gap-2">
            <NavLink
              end
              to="/admin"
              className={
                getMobileNavClass
              }
            >
              <LayoutDashboard
                size={19}
              />

              Dashboard
            </NavLink>

            <NavLink
              to="/admin/quizzes"
              className={
                getMobileNavClass
              }
            >
              <ListChecks size={19} />

              Kuis
            </NavLink>
          </nav>
        </header>

        <main className="mx-auto max-w-7xl p-4 sm:p-8">
          <Outlet />
        </main>
      </div>
    </div>
  );
}


export default AdminLayout;