import { Outlet } from "react-router-dom";

import BackgroundDecorations from "../components/BackgroundDecorations";
import MathLogo from "../components/MathLogo";

function StudentLayout() {
  return (
    <div className="relative min-h-screen overflow-hidden">
      <BackgroundDecorations />

      <header className="relative z-10 mx-auto flex max-w-6xl items-center justify-between px-5 py-5 sm:px-8">
        <MathLogo compact />

        <div className="hidden rounded-full border border-white/80 bg-white/70 px-4 py-2 text-sm font-bold text-slate-600 shadow-sm backdrop-blur-md sm:block">
          Matematika Kelas 1–6
        </div>
      </header>

      <main className="relative z-10">
        <Outlet />
      </main>

      <footer className="relative z-10 px-5 py-7 text-center text-sm font-medium text-slate-500">
        Belajar matematika dengan cara yang menyenangkan.
      </footer>
    </div>
  );
}

export default StudentLayout;