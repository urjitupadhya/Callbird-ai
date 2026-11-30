'use client';

import { useEffect, useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';

export default function Preloader() {
  const [loading, setLoading] = useState(true);
  const [progress, setProgress] = useState(0);

  useEffect(() => {
    // Simulate loading progress
    const interval = setInterval(() => {
      setProgress((prev) => {
        if (prev >= 100) {
          clearInterval(interval);
          setTimeout(() => setLoading(false), 500);
          return 100;
        }
        return prev + Math.random() * 30;
      });
    }, 200);

    return () => clearInterval(interval);
  }, []);

  return (
    <AnimatePresence>
      {loading && (
        <motion.div
          initial={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          transition={{ duration: 0.6 }}
          className="fixed inset-0 z-[9999] bg-bg-dark-start flex items-center justify-center"
        >
          <div className="text-center">
            {/* Bird drawing animation */}
            <motion.svg
              width="120"
              height="120"
              viewBox="0 0 120 120"
              className="mx-auto mb-8"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
            >
              <motion.path
                d="M 30 60 Q 45 30, 60 40 T 90 60 Q 75 75, 60 70 T 30 60"
                stroke="#2DD4BF"
                strokeWidth="3"
                fill="none"
                initial={{ pathLength: 0 }}
                animate={{ pathLength: 1 }}
                transition={{ duration: 2, ease: 'easeInOut' }}
              />
              {/* Sound wave */}
              <motion.path
                d="M 20 60 Q 30 50, 40 60 T 60 60 T 80 60 T 100 60"
                stroke="#2DD4BF"
                strokeWidth="2"
                fill="none"
                opacity="0.4"
                initial={{ pathLength: 0, opacity: 0 }}
                animate={{ pathLength: 1, opacity: 0.4 }}
                transition={{ duration: 2, delay: 1, ease: 'easeInOut' }}
              />
            </motion.svg>

            {/* Progress counter */}
            <motion.div
              className="display-text text-6xl text-callbird-teal glow-teal"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              transition={{ delay: 0.5 }}
            >
              {Math.floor(progress)}%
            </motion.div>

            <motion.p
              className="text-text-muted mt-4"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              transition={{ delay: 0.7 }}
            >
              Loading experience...
            </motion.p>
          </div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}
