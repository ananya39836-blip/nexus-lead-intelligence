import React from "react";
import { motion } from "framer-motion";

interface IntroTransitionProps {
  active: boolean;
}

export const IntroTransition: React.FC<IntroTransitionProps> = ({ active }) => {
  if (!active) return null;
  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: [0, 0.85, 1] }}
      transition={{ duration: 1.8, ease: "easeInOut" }}
      className="pointer-events-none absolute inset-0 bg-[radial-gradient(circle_at_center,rgba(56,189,248,0.35)_0%,#070b14_70%)]"
    />
  );
};
