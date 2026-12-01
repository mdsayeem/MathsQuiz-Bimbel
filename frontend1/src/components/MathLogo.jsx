import { Calculator } from "lucide-react";

function MathLogo({ compact = false }) {
  return (
    <div className="flex items-center gap-3">
      <div
        className={[
          "flex items-center justify-center",
          "rounded-2xl bg-gradient-to-br",
          "from-violet-600 to-blue-500",
          "text-white shadow-lg shadow-violet-200",
          compact ? "h-11 w-11" : "h-14 w-14",
        ].join(" ")}
      >
        <Calculator
          size={compact ? 24 : 30}
          strokeWidth={2.5}
        />
      </div>

      <div>
        <p
          className={[
            "font-black tracking-tight",
            "text-slate-900",
            compact ? "text-xl" : "text-2xl",
          ].join(" ")}
        >
          MathQuest
        </p>

        <p className="text-xs font-bold tracking-widest text-violet-600 uppercase">
          
        </p>
      </div>
    </div>
  );
}

export default MathLogo;
