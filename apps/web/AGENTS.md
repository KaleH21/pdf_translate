# Web application instructions

- Organize routes under `src/app`, reusable UI under `src/components`, and feature logic near its callers. Keep presentation separate from document and translation business rules.
- Use strict TypeScript, typed API responses, and Zod with React Hook Form for forms. Prefer Server Components by default. Use Client Components for browser state, PDF rendering, and interactive controls.
- Use TanStack Query for API state and Zustand for shared client state. Keep transient state local. Use versioned API routes and clean up SSE subscriptions on navigation and completion.
- Keep fonts, icons, worker scripts, and PDF viewer assets local. Preview long PDFs with bounded rendering.
- Use Tailwind and shadcn/ui consistently, with keyboard navigation, accessible names, focus states, readable contrast, and responsive layouts. Reflect real processing data in loading, empty, error, and progress states.
- Use Vitest for isolated behavior and Playwright for critical flows. Run the checks listed in the root instructions once the scripts exist.
