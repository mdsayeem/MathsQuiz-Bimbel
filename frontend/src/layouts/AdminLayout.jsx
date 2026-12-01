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

  function getNavLinkClass({ isActive }) {
    return [
      "flex items-center gap-3",
      "rounded-xl px-4 py-3",
      "font-bold transition",
      isActive
        ? "bg-violet-600 text-white shadow-lg shadow-violet-200"
        : "text-slate-600 hover:bg-violet-50 hover:text-violet-700",
    ].join(" ");
  }

  function handleLogout() {
    localStorage.removeItem("adminToken");
    localStorage.removeItem("adminUser");

    navigate("/admin/login", {
      replace: true,
    });
  }

  return (
    <div className="min-h-screen bg-slate-50">
      <aside className="fixed inset-y-0 left-0 hidden w-64 border-r border-slate-200 bg-white p-5 lg:block">
        <Logo />

        <nav className="mt-10 space-y-2">
          <NavLink
            end
            to="/admin"
            className={getNavLinkClass}
          >
            <LayoutDashboard size={21} />
            Dashboard
          </NavLink>

          <NavLink
            to="/admin/quizzes"
            className={getNavLinkClass}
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
        <header className="flex items-center justify-between border-b border-slate-200 bg-white px-5 py-4 lg:hidden">
          <Logo />

          <button
            type="button"
            onClick={handleLogout}
            aria-label="Keluar dari Admin"
            className="rounded-xl p-3 text-red-600 transition hover:bg-red-50"
          >
            <LogOut size={21} />
          </button>
        </header>

        <main className="mx-auto max-w-7xl p-5 sm:p-8">
          <Outlet />
        </main>
      </div>
    </div>
  );
}

export default AdminLayout;