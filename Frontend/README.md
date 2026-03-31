# IntelliLearn - Frontend

React-based frontend for the IntelliLearn Smart Study Assistant.

## Tech Stack

- **React 18** with TypeScript
- **Vite** for fast development and building
- **Tailwind CSS** for styling
- **shadcn/ui** for UI components
- **Framer Motion** for animations
- **Zustand** for state management
- **TanStack React Query** for data fetching

## Prerequisites

- Node.js 18+ and npm

## Setup

```bash
# Install dependencies
npm install

# Copy environment template
cp .env.example .env

# Start dev server
npm run dev
```

The app runs at `http://localhost:8080` by default.

## Available Scripts

| Script | Description |
|--------|-------------|
| `npm run dev` | Start development server |
| `npm run build` | Build for production |
| `npm run preview` | Preview production build |
| `npm run lint` | Run ESLint |

## Project Structure

```
src/
├── components/
│   ├── background/     # Animated background effects
│   ├── chat/           # Chat interface, messages, citations
│   ├── enhanced/       # Animated hero sections, cards
│   ├── layout/         # Layout shell, navigation
│   ├── pdf/            # PDF viewer
│   ├── sidebar/        # Document & chat history sidebars
│   ├── ui/             # shadcn/ui base components
│   └── upload/         # File upload zone & file list
├── hooks/              # Custom React hooks
├── lib/                # Utility functions
├── pages/              # Page-level components
├── services/           # API client
└── store/              # Zustand state management
```

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `VITE_API_URL` | `http://localhost:8000` | Backend API URL |
