# Web console

Next.js console for the support agent: TypeScript, Tailwind CSS and shadcn/ui, with the App Router.

```bash
npm install
npm run dev
```

Open http://localhost:3000. The console calls the FastAPI backend at `http://localhost:8000` by default; set `NEXT_PUBLIC_API_URL` in `.env.local` to change it. Start the API first (see the [main README](../README.md)).

- `src/app/`: one folder per page (playground, sources, evals, voice, about)
- `src/components/`: app sidebar, chat, Markdown renderer; shadcn/ui components in `ui/`
- `src/lib/api.ts`: typed client for `POST /chat`
