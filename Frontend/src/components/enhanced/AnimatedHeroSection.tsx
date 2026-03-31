import { motion, useAnimation, useInView } from 'framer-motion';
import { useRef, useEffect, useMemo } from 'react';

interface AnimatedHeroSectionProps {
  title: string;
  subtitle: string;
  onGetStarted?: () => void;
}

export const AnimatedHeroSection = ({ title, subtitle, onGetStarted }: AnimatedHeroSectionProps) => {
  const ref = useRef(null);
  const isInView = useInView(ref, { once: true });
  const controls = useAnimation();
  const titleRef = useRef<HTMLHeadingElement>(null);
  const subtitleRef = useRef<HTMLParagraphElement>(null);

  useEffect(() => {
    if (isInView) {
      controls.start('visible');
    }
  }, [isInView, controls]);

  const containerVariants = {
    hidden: { opacity: 0 },
    visible: {
      opacity: 1,
      transition: {
        delayChildren: 0.3,
        staggerChildren: 0.2,
      },
    },
  };

  const itemVariants = {
    hidden: { y: 20, opacity: 0 },
    visible: {
      y: 0,
      opacity: 1,
      transition: {
        type: "spring" as const,
        stiffness: 100,
        damping: 10,
      },
    },
  };

  const buttonVariants = {
    rest: { 
      scale: 1,
      boxShadow: "0 10px 30px -10px rgba(59, 130, 246, 0.4)",
    },
    hover: { 
      scale: 1.05,
      boxShadow: "0 20px 40px -10px rgba(59, 130, 246, 0.6)",
      transition: {
        type: "spring" as const,
        stiffness: 400,
        damping: 17,
      },
    },
    tap: { 
      scale: 0.95,
      transition: {
        type: "spring" as const,
        stiffness: 400,
        damping: 17,
      },
    },
  };

  const particles = useMemo(() => {
    if (typeof window === 'undefined') return [];
    return [...Array(20)].map(() => ({
      initialX: Math.random() * window.innerWidth,
      initialY: Math.random() * window.innerHeight,
      animateX: Math.random() * window.innerWidth,
      animateY: Math.random() * window.innerHeight,
      duration: Math.random() * 20 + 10,
    }));
  }, []);

  return (
    <motion.section
      ref={ref}
      className="relative min-h-screen flex items-center justify-center overflow-hidden"
      variants={containerVariants}
      initial="hidden"
      animate={controls}
    >
      {/* Animated background particles (optimized with useMemo) */}
      <div className="absolute inset-0">
        {particles.map((particle, i) => (
          <motion.div
            key={i}
            className="absolute w-2 h-2 bg-primary/20 rounded-full"
            style={{ willChange: 'transform' }}
            initial={{
              x: particle.initialX,
              y: particle.initialY,
            }}
            animate={{
              x: particle.animateX,
              y: particle.animateY,
            }}
            transition={{
              duration: particle.duration,
              repeat: Infinity,
              repeatType: "reverse",
            }}
          />
        ))}
      </div>

      <div className="container mx-auto px-4 text-center relative z-10">
        <motion.div variants={itemVariants} className="space-y-8">
          {/* Hero Title */}
          <motion.h1
            ref={titleRef}
            className="text-hero bg-gradient-hero bg-clip-text text-transparent"
            variants={itemVariants}
          >
            {title}
          </motion.h1>

          {/* Hero Subtitle */}
          <motion.p
            ref={subtitleRef}
            className="text-body-large text-muted-foreground max-w-3xl mx-auto"
            variants={itemVariants}
          >
            {subtitle}
          </motion.p>

          {/* Animated CTA Button */}
          <motion.div variants={itemVariants} className="pt-8">
            <motion.button
              className="btn-primary px-8 py-4 text-lg font-medium rounded-xl text-white relative overflow-hidden"
              variants={buttonVariants}
              initial="rest"
              whileHover="hover"
              whileTap="tap"
              onClick={onGetStarted}
            >
              <span className="relative z-10">Get Started</span>
              <motion.div
                className="absolute inset-0 bg-gradient-secondary opacity-0"
                whileHover={{ opacity: 1 }}
                transition={{ duration: 0.3 }}
              />
            </motion.button>
          </motion.div>

          {/* Restored floating elements with transform optimizations */}
          <motion.div
            className="absolute top-20 left-20 w-20 h-20 bg-gradient-accent rounded-full opacity-20 pointer-events-none"
            style={{ willChange: 'transform' }}
            animate={{
              y: [0, -20, 0],
              rotate: [0, 180, 360],
            }}
            transition={{
              duration: 6,
              repeat: Infinity,
              ease: "easeInOut",
            }}
          />
          
          <motion.div
            className="absolute bottom-20 right-20 w-16 h-16 bg-gradient-secondary rounded-lg opacity-20 pointer-events-none"
            style={{ willChange: 'transform' }}
            animate={{
              y: [0, 20, 0],
              rotate: [0, -180, -360],
            }}
            transition={{
              duration: 8,
              repeat: Infinity,
              ease: "easeInOut",
            }}
          />
        </motion.div>
      </div>
    </motion.section>
  );
};