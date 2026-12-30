import React from "react";
import { motion, AnimatePresence } from "framer-motion";

interface NexusLogoRevealProps {
  elapsed: number;
}

export const NexusLogoReveal: React.FC<NexusLogoRevealProps> = ({ elapsed }) => {
  const showTitle = elapsed >= 6.0 && elapsed < 13.5;
  const showSubtitle = elapsed >= 9.0 && elapsed < 13.5;

  return (
    <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center px-6 text-center">
      <AnimatePresence>
        {showTitle && (
          <motion.div
            initial={{ opacity: 0, scale: 0.92, y: 12 }}
            animate={{ opacity: 1, scale: 1, y: 0 }}
            exit={{ opacity: 0, scale: 1.06 }}
            transition={{ duration: 0.9, ease: "easeOut" }}
            className="flex flex-col items-center"
          >
            {/* Abstract NEXUS Intelligence Emblem */}
            <div className="mb-4 flex h-12 w-12 items-center justify-center rounded-xl border border-cyan-400/40 bg-sky-500/10 shadow-[0_0_30px_rgba(56,189,248,0.35)] backdrop-blur-md">
              <div className="h-5 w-5 rotate-45 rounded-sm border-2 border-cyan-300 bg-sky-400/30" />
            </div>

            <div className="text-5xl font-extrabold tracking-[0.28em] text-white drop-shadow-[0_0_25px_rgba(56,189,248,0.5)] sm:text-6xl">
              NEXUS
            </div>
            <div className="mt-2 text-xs font-semibold tracking-[0.42em] text-sky-300 sm:text-sm">
              LEAD INTELLIGENCE
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      <AnimatePresence>
        {showSubtitle && (
          <motion.div
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.8 }}
            className="mt-6 space-y-2"
          >
            <div className="text-[11px] font-bold uppercase tracking-[0.3em] text-cyan-300">
              AUTONOMOUS ENTERPRISE INTELLIGENCE
            </div>
            <p className="text-sm font-light tracking-wide text-slate-300 sm:text-base">
              "From Data to Decisions. From Intelligence to Action."
            </p>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
};
