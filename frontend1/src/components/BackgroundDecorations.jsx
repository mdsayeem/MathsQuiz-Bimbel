function BackgroundDecorations() {
  return (
    <div
      aria-hidden="true"
      className="pointer-events-none fixed inset-0 overflow-hidden"
    >
      <div className="animate-float absolute top-20 left-[7%] flex h-16 w-16 items-center justify-center rounded-3xl bg-yellow-300 text-2xl font-black text-yellow-900 shadow-xl shadow-yellow-100">
        +
      </div>

      <div className="animate-float absolute top-32 right-[8%] flex h-14 w-14 items-center justify-center rounded-full bg-pink-300 text-2xl font-black text-pink-900 shadow-xl shadow-pink-100 [animation-delay:1s]">
        ×
      </div>

      <div className="animate-float absolute bottom-24 left-[10%] flex h-14 w-14 items-center justify-center rounded-2xl bg-cyan-300 text-2xl font-black text-cyan-900 shadow-xl shadow-cyan-100 [animation-delay:2s]">
        ÷
      </div>

      <div className="animate-float absolute right-[12%] bottom-16 flex h-16 w-16 items-center justify-center rounded-3xl bg-violet-300 text-2xl font-black text-violet-900 shadow-xl shadow-violet-100 [animation-delay:3s]">
        =
      </div>

      <div className="animate-soft-pulse absolute top-[45%] left-[3%] h-28 w-28 rounded-full bg-blue-200/40 blur-xl" />

      <div className="animate-soft-pulse absolute top-[35%] right-[4%] h-32 w-32 rounded-full bg-violet-200/40 blur-xl [animation-delay:1.5s]" />
    </div>
  );
}

export default BackgroundDecorations;