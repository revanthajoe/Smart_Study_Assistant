import { motion } from 'framer-motion';
import { useEffect, useRef } from 'react';

export const AnimatedBackground = () => {
  const particlesRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    // Create floating particles animation
    const particles = particlesRef.current;
    if (!particles) return;

    const particleCount = 15;
    
    for (let i = 0; i < particleCount; i++) {
      const particle = document.createElement('div');
      particle.className = 'absolute rounded-full opacity-20 pointer-events-none';
      particle.style.width = `${Math.random() * 4 + 2}px`;
      particle.style.height = particle.style.width;
      particle.style.left = `${Math.random() * 100}%`;
      particle.style.top = `${Math.random() * 100}%`;
      particle.style.background = `hsl(var(--primary) / 0.3)`;
      particle.style.animation = `float ${15 + Math.random() * 10}s ease-in-out infinite`;
      particle.style.animationDelay = `${Math.random() * 10}s`;
      particles.appendChild(particle);
    }

    return () => {
      if (particles) {
        particles.innerHTML = '';
      }
    };
  }, []);

  return (
    <div className="fixed inset-0 -z-10 overflow-hidden">
      {/* Base gradient background with rich colors */}
      <div className="absolute inset-0 bg-gradient-to-br from-background via-background to-background/95" />
      
      {/* Vibrant gradient overlays */}
      <div className="absolute inset-0 bg-gradient-to-tr from-primary/10 via-transparent to-secondary/8 opacity-60 pointer-events-none" />
      <div className="absolute inset-0 bg-gradient-to-bl from-accent/8 via-transparent to-primary/6 opacity-50 pointer-events-none" />

      {/* Large animated gradient orbs with hardware acceleration */}
      <motion.div
        className="absolute -top-[20%] -left-[10%] w-[60%] h-[60%] rounded-full bg-gradient-to-br from-primary/20 via-primary/10 to-transparent blur-2xl transform-gpu pointer-events-none"
        animate={{
          x: [0, 100, -30, 0],
          y: [0, -50, 40, 0],
          scale: [1, 1.15, 0.95, 1],
        }}
        transition={{
          duration: 30,
          repeat: Infinity,
          ease: "easeInOut"
        }}
      />
      
      <motion.div
        className="absolute -bottom-[20%] -right-[10%] w-[60%] h-[60%] rounded-full bg-gradient-to-tl from-accent/15 via-accent/8 to-transparent blur-2xl transform-gpu pointer-events-none"
        animate={{
          x: [0, -80, 50, 0],
          y: [0, 70, -40, 0],
          scale: [1.1, 0.9, 1.1, 1.1],
        }}
        transition={{
          duration: 35,
          repeat: Infinity,
          ease: "easeInOut",
          delay: 3
        }}
      />

      <motion.div
        className="absolute top-1/3 right-1/4 w-[45%] h-[45%] rounded-full bg-gradient-to-br from-secondary/12 via-secondary/5 to-transparent blur-2xl transform-gpu pointer-events-none"
        animate={{
          x: [0, -50, 60, 0],
          y: [0, 70, -50, 0],
          scale: [1, 1.2, 0.95, 1],
        }}
        transition={{
          duration: 40,
          repeat: Infinity,
          ease: "easeInOut",
          delay: 7
        }}
      />

      {/* Floating geometric shapes with glow */}
      <motion.div
        className="absolute top-1/5 left-1/5 w-40 h-40 border border-primary/20 rounded-2xl transform-gpu pointer-events-none shadow-[0_0_50px_rgba(99,102,241,0.2)]"
        animate={{
          rotate: [0, 360],
          x: [0, 40, -30, 0],
          y: [0, -35, 20, 0],
        }}
        transition={{
          duration: 35,
          repeat: Infinity,
          ease: "linear"
        }}
      />

      <motion.div
        className="absolute top-2/3 right-1/4 w-32 h-32 border border-accent/20 rounded-full transform-gpu pointer-events-none shadow-[0_0_50px_rgba(192,132,252,0.2)]"
        animate={{
          rotate: [360, 0],
          x: [0, -35, 30, 0],
          y: [0, 40, -20, 0],
        }}
        transition={{
          duration: 30,
          repeat: Infinity,
          ease: "linear",
          delay: 4
        }}
      />

      {/* Floating particles container */}
      <div ref={particlesRef} className="absolute inset-0 pointer-events-none" />

      {/* Enhanced grid overlay */}
      <div 
        className="absolute inset-0 opacity-[0.03] pointer-events-none"
        style={{
          backgroundImage: `
            linear-gradient(to right, hsl(var(--primary)) 1px, transparent 1px),
            linear-gradient(to bottom, hsl(var(--primary)) 1px, transparent 1px)
          `,
          backgroundSize: '80px 80px'
        }}
      />
    </div>
  );
};