import { motion, useInView, useAnimation } from 'framer-motion';
import { useRef, useEffect } from 'react';

interface AnimatedCardProps {
  children: React.ReactNode;
  className?: string;
  delay?: number;
  tiltEffect?: boolean;
}

export const AnimatedCard = ({ 
  children, 
  className = '',
  delay = 0,
  tiltEffect = true 
}: AnimatedCardProps) => {
  const ref = useRef<HTMLDivElement>(null);
  const isInView = useInView(ref, { once: true, margin: "-100px" });
  const controls = useAnimation();

  useEffect(() => {
    if (isInView) {
      controls.start('visible');
    }
  }, [isInView, controls, delay]);

  const cardVariants = {
    hidden: { 
      opacity: 0,
      y: 50,
      scale: 0.9,
    },
    visible: {
      opacity: 1,
      y: 0,
      scale: 1,
      transition: {
        type: "spring" as const,
        stiffness: 100,
        damping: 15,
        delay: delay / 1000,
      },
    },
  };

  const tiltVariants = tiltEffect ? {
    rest: { 
      rotateX: 0,
      rotateY: 0,
      z: 0,
    },
    hover: {
      rotateX: -5,
      rotateY: 5,
      z: 50,
      transition: {
        type: "spring" as const,
        stiffness: 300,
        damping: 20,
      },
    },
  } : {};

  return (
    <motion.div
      ref={ref}
      className={`glass-card p-6 rounded-xl interactive-lift ${className}`}
      variants={cardVariants}
      initial="hidden"
      animate={controls}
      {...(tiltEffect && {
        variants: { ...cardVariants, ...tiltVariants },
        initial: "hidden",
        animate: controls,
        whileHover: "hover",
        style: { transformStyle: "preserve-3d" }
      })}
    >
      <div className="card-content relative z-10">
        {children}
      </div>
      
      {/* Animated border gradient */}
      <motion.div
        className="absolute inset-0 rounded-xl opacity-0"
        style={{
          background: 'linear-gradient(45deg, hsl(239, 84%, 67%), hsl(189, 94%, 43%))',
          padding: '1px',
        }}
        whileHover={{ opacity: 1 }}
        transition={{ duration: 0.3 }}
      >
        <div className="w-full h-full bg-card rounded-xl" />
      </motion.div>
    </motion.div>
  );
};