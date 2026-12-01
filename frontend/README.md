# MathQuest Indonesia complete frontend

Includes complete student and admin interfaces for the existing FastAPI backend.

## Install
```powershell
Copy-Item .env.example .env
npm install
npm run dev
```

Backend must run at `http://127.0.0.1:8000` and allow `http://localhost:5173` in CORS.

## Student
Quiz code lookup, name entry, instructions, timed quiz, all eight question types, autosave, submit, results.

## Admin
Login, dashboard, quiz list, create/edit quiz, question editor, publish/close, quiz code, result summaries, attempt detail.

## Routes
- `/` student home
- `/admin/login` admin login
- `/admin` admin dashboard
